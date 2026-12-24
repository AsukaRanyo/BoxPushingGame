"""FastAPI service exposing PushBox QA to web clients.

Run from BoxPushingGame/Tools (or set PYTHONPATH to it):
    python -m uvicorn qa_service.app:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from qa_toolkit.report import analyze_csv_text

from .schemas import ErrorItem, LevelReport
from .store import ReportStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORT_DIR = PROJECT_ROOT / "Saved" / "QAReports" / "api"
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_UPLOAD_BYTES = int(os.getenv("QA_MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))

app = FastAPI(title="PushBox QA Service", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = ReportStore(os.getenv("QA_REPORT_DIR", str(DEFAULT_REPORT_DIR)))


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
    return {"status": "ok", "service": "pushbox-qa"}


@app.post("/api/levels/validate", response_model=LevelReport)
async def validate_level(file: UploadFile = File(...)):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return _error_response(413, "UPLOAD_TOO_LARGE", f"CSV 文件不能超过 {MAX_UPLOAD_BYTES} 字节")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = data.decode("gb18030")
        except UnicodeDecodeError:
            return _error_response(400, "UPLOAD_DECODE_ERROR", "CSV 文件必须是 UTF-8 或 GB18030 编码")
    source = Path(file.filename or "upload.csv").name
    result = analyze_csv_text(text, source=source)
    report_id = store.save(result)
    return _to_level_report(report_id, result)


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


# Serve the tiny upload/report UI at / (after API routes so /api is not swallowed).
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="ui")
