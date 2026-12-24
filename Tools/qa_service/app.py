"""FastAPI service exposing PushBox QA to web clients.

Run from BoxPushingGame/Tools (or set PYTHONPATH to it):
    python -m uvicorn qa_service.app:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from qa_toolkit.report import analyze_csv_text, analyze_file, write_html, write_json

from .schemas import BatchReport, ErrorItem, LevelReport
from .store import ReportStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORT_DIR = PROJECT_ROOT / "Saved" / "QAReports" / "api"
DATA_DIR = PROJECT_ROOT / "HtmlEditor" / "DT_GameDataTable"
PROJECT_REPORT_DIR = Path(os.getenv("QA_PROJECT_REPORT_DIR", str(PROJECT_ROOT / "Saved" / "QAReports")))
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_UPLOAD_BYTES = int(os.getenv("QA_MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))
MAX_BATCH_FILES = int(os.getenv("QA_MAX_BATCH_FILES", "20"))

app = FastAPI(title="PushBox QA Service", version="0.5.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = ReportStore(os.getenv("QA_REPORT_DIR", str(DEFAULT_REPORT_DIR)))
PROJECT_REPORT_DIR.mkdir(parents=True, exist_ok=True)


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": message, "x": None, "y": None},
    )


def _to_level_report(report_id: str, result: dict) -> LevelReport:
    errors = [
        ErrorItem(**{k: i.get(k) for k in ("code", "message", "x", "y")})
        for i in result.get("issues", [])
        if i.get("severity") == "error"
    ]
    warnings = [
        ErrorItem(**{k: i.get(k) for k in ("code", "message", "x", "y")})
        for i in result.get("issues", [])
        if i.get("severity") == "warning"
    ]
    return LevelReport(
        id=report_id,
        source=result.get("source", "upload.csv"),
        level_num=result.get("level_num"),
        width=result.get("width"),
        height=result.get("height"),
        players=result.get("players"),
        boxes=result.get("boxes"),
        goals=result.get("goals"),
        passed=bool(result.get("passed")),
        solvable=result.get("solvable"),
        pushes=result.get("pushes"),
        states_explored=int(result.get("states_explored") or 0),
        errors=errors,
        warnings=warnings,
        solve_note=result.get("solve_note", ""),
        report_url=f"/api/levels/{report_id}/report",
    )


@app.exception_handler(RequestValidationError)
async def _request_validation_error(_request, _exc):
    return _error_response(422, "REQUEST_INVALID", "请求参数不合法")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "pushbox-qa", "version": app.version}


def _level_files() -> list[Path]:
    return sorted(DATA_DIR.glob("*.csv"))


@app.get("/api/project/status")
def project_status() -> dict:
    files = _level_files()
    report_json = PROJECT_REPORT_DIR / "qa_report.json"
    report_html = PROJECT_REPORT_DIR / "qa_report.html"
    mtimes = [p.stat().st_mtime for p in (report_json, report_html) if p.exists()]
    return {
        "project": PROJECT_ROOT.name,
        "csv_dir": DATA_DIR.relative_to(PROJECT_ROOT).as_posix(),
        "level_count": len(files),
        "level_names": [p.name for p in files],
        "report_html_url": "/reports/qa_report.html" if report_html.exists() else None,
        "report_json_url": "/reports/qa_report.json" if report_json.exists() else None,
        "last_report_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(max(mtimes))) if mtimes else None,
        "editor_url": "/editor/",
    }


@app.post("/api/project/validate-all", response_model=BatchReport)
def validate_project_all():
    files = _level_files()
    if not files:
        return _error_response(404, "LEVELS_NOT_FOUND", "HtmlEditor/DT_GameDataTable 中没有 CSV 关卡")
    raw_results = [analyze_file(path) for path in files]
    write_json(raw_results, PROJECT_REPORT_DIR / "qa_report.json")
    write_html(raw_results, PROJECT_REPORT_DIR / "qa_report.html")
    reports: list[LevelReport] = []
    raw_results_with_ids: list[dict] = []
    for result in raw_results:
        report_id = store.save(result)
        reports.append(_to_level_report(report_id, result))
        stored = store.get(report_id)
        if stored is not None:
            raw_results_with_ids.append(stored)
    batch_id = store.save_batch([report.model_dump() for report in reports], raw_results_with_ids)
    passed = sum(1 for report in reports if report.passed)
    return BatchReport(
        id=batch_id,
        total=len(reports),
        passed=passed,
        failed=len(reports) - passed,
        results=reports,
        report_url=f"/api/batches/{batch_id}/report",
    )


@app.post("/api/levels/validate", response_model=LevelReport)
async def validate_level(file: UploadFile = File(...)):
    report, error = await _analyze_upload(file)
    if error is not None:
        return _error_response(*error)
    return report


async def _analyze_upload(file: UploadFile):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return None, (413, "UPLOAD_TOO_LARGE", f"CSV 文件不能超过 {MAX_UPLOAD_BYTES} 字节")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = data.decode("gb18030")
        except UnicodeDecodeError:
            return None, (400, "UPLOAD_DECODE_ERROR", "CSV 文件必须是 UTF-8 或 GB18030 编码")
    source = Path(file.filename or "upload.csv").name
    result = analyze_csv_text(text, source=source)
    report_id = store.save(result)
    return _to_level_report(report_id, result), None


@app.post("/api/levels/validate-batch", response_model=BatchReport)
async def validate_levels_batch(files: list[UploadFile] = File(...)):
    if not files or len(files) > MAX_BATCH_FILES:
        return _error_response(400, "BATCH_SIZE_INVALID", f"一次上传 1–{MAX_BATCH_FILES} 个 CSV 文件")
    reports: list[LevelReport] = []
    raw_results: list[dict] = []
    for file in files:
        report, error = await _analyze_upload(file)
        if error is not None:
            return _error_response(*error)
        reports.append(report)
        raw_result = store.get(report.id)
        if raw_result is not None:
            raw_results.append(raw_result)
    reports_dicts = [report.model_dump() for report in reports]
    batch_id = store.save_batch(reports_dicts, raw_results)
    passed = sum(1 for report in reports if report.passed)
    return BatchReport(
        id=batch_id,
        total=len(reports),
        passed=passed,
        failed=len(reports) - passed,
        results=reports,
        report_url=f"/api/batches/{batch_id}/report",
    )


@app.get("/api/batches/{batch_id}/report")
def get_batch_report(
    batch_id: str,
    format: Literal["json", "html"] = Query("json"),
    download: bool = Query(False),
):
    payload = store.get_batch(batch_id)
    if payload is None:
        return _error_response(404, "REPORT_NOT_FOUND", f"批量报告不存在: {batch_id}")
    if format == "html":
        html_content = store.read_batch_html(batch_id)
        if html_content is None:
            return _error_response(404, "REPORT_NOT_FOUND", f"批量报告不存在: {batch_id}")
        headers = {}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="qa_batch_{batch_id}.html"'
        return HTMLResponse(html_content, headers=headers)
    if download:
        headers = {"Content-Disposition": f'attachment; filename="qa_batch_{batch_id}.json"'}
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers=headers,
        )
    return JSONResponse(payload)


@app.get("/api/levels/{level_id}/report")
def get_report(
    level_id: str,
    format: Literal["json", "html"] = Query("json"),
    download: bool = Query(False),
):
    report = store.get(level_id)
    if report is None:
        return _error_response(404, "REPORT_NOT_FOUND", f"报告不存在: {level_id}")
    if format == "html":
        html_content = store.read_html(level_id)
        if html_content is None:
            return _error_response(404, "REPORT_NOT_FOUND", f"报告不存在: {level_id}")
        headers = {}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="qa_report_{level_id}.html"'
        return HTMLResponse(html_content, headers=headers)
    payload = _to_level_report(level_id, report).model_dump()
    if download:
        headers = {"Content-Disposition": f'attachment; filename="qa_report_{level_id}.json"'}
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers=headers,
        )
    return JSONResponse(payload)


# Serve the project reports, the existing HtmlEditor, and the unified workbench UI.
app.mount("/reports", StaticFiles(directory=str(PROJECT_REPORT_DIR), html=True), name="project_reports")
app.mount("/editor", StaticFiles(directory=str(PROJECT_ROOT / "HtmlEditor"), html=True), name="editor")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="ui")
