"""Analysis pipeline and JSON/HTML report writers."""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .models import Issue
from .parser import parse_csv_text, parse_level_file
from .rules import validate_level
from .solver import solve


def _analyze_parsed(parsed, source: str) -> dict[str, Any]:
    issues: list[Issue] = list(parsed.issues)
    level = parsed.level
    if level is not None:
        issues.extend(validate_level(level))

    error_count = sum(1 for i in issues if i.severity == "error")
    solve_result = None
    if level is not None and error_count == 0:
        solve_result = solve(level)
        if solve_result.solvable is False:
            issues.append(Issue("SOLVER001", "error", "关卡无解：在可达推动搜索中找不到所有箱子就位的状态"))
        elif solve_result.solvable is None:
            issues.append(Issue("SOLVER002", "warning", solve_result.note or "未能在状态上限内判定可解性"))
    else:
        solve_result = None

    error_count = sum(1 for i in issues if i.severity == "error")
    return {
        "source": source,
        "level_num": level.level_num if level else None,
        "width": level.width if level else None,
        "height": level.height if level else None,
        "players": len(level.players) if level else None,
        "boxes": len(level.boxes) if level else None,
        "goals": len(level.goals) if level else None,
        "passed": error_count == 0,
        "issues": [i.to_dict() for i in issues],
        "solvable": solve_result.solvable if solve_result else None,
        "pushes": solve_result.pushes if solve_result else None,
        "states_explored": solve_result.states_explored if solve_result else 0,
        "solve_note": solve_result.note if solve_result else "",
    }


def analyze_file(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    return _analyze_parsed(parse_level_file(path), path.name)


def analyze_csv_text(text: str, source: str = "upload.csv") -> dict[str, Any]:
    """Analyze CSV content without writing to disk; used by the HTTP service."""
    return _analyze_parsed(parse_csv_text(text), source)


def analyze_paths(paths: list[str | Path]) -> list[dict[str, Any]]:
    files: list[Path] = []
    for path in paths:
        p = Path(path)
        if p.is_dir():
            files.extend(sorted(p.glob("*.csv")))
        else:
            files.append(p)
    return [analyze_file(p) for p in files]


def write_json(results: list[dict[str, Any]], destination: str | Path) -> None:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps({
            "total": len(results),
            "passed": sum(1 for r in results if r["passed"]),
            "failed": sum(1 for r in results if not r["passed"]),
            "results": results,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_html(results: list[dict[str, Any]], destination: str | Path) -> None:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    passed = sum(1 for r in results if r["passed"])
    rows = []
    for r in results:
        issues = "<br>".join(
            f'<span class="{"error" if i["severity"] == "error" else "warn"}">{html.escape(i["code"])}</span> '
            f'{html.escape(i["message"])}'
            for i in r["issues"]
        ) or '<span class="ok">无问题</span>'
        s = "通过" if r["passed"] else "失败"
        rows.append(
            f"<tr><td>{html.escape(r['source'])}</td><td>{r['level_num']}</td>"
            f"<td>{r['width']}x{r['height']}</td><td>{r['boxes']}/{r['goals']}</td>"
            f"<td>{r['solvable']}</td><td>{r['pushes'] if r['pushes'] is not None else '-'}</td>"
            f"<td>{r['states_explored']}</td>"
            f'<td class="{"pass" if r["passed"] else "fail"}">{s}</td><td>{issues}</td></tr>'
        )
    document = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>PushBox QA Report</title>
<style>
body{{font-family:system-ui,"Microsoft YaHei",sans-serif;background:#f4f6fa;color:#222;margin:24px}}
h1{{color:#1f3864}} .summary{{margin:12px 0 20px}} .pass{{color:#137333}} .fail,.error{{color:#b3261e}}
.ok{{color:#137333}} .warn{{color:#8a5a00}} table{{border-collapse:collapse;width:100%;background:white}}
th,td{{border:1px solid #dbe2ee;padding:10px;vertical-align:top;text-align:left;font-size:14px}}
th{{background:#1f3864;color:white}} tr:nth-child(even){{background:#f8faff}}
</style></head><body>
<h1>推箱子关卡质量报告</h1>
<div class="summary">共 <b>{len(results)}</b> 个关卡；通过 <b>{passed}</b>，失败 <b>{len(results) - passed}</b></div>
<table><thead><tr><th>文件</th><th>关卡</th><th>尺寸</th><th>箱/目标</th><th>可解</th><th>最少推箱数</th><th>搜索状态数</th><th>结论</th><th>问题</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></body></html>"""
    destination.write_text(document, encoding="utf-8")
