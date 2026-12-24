# -*- coding: utf-8 -*-
"""Run PushBox QA against the game's DataTable CSV folder.

Usage (from BoxPushingGame root):
    python Tools/run_qa.py
    python Tools/run_qa.py --levels HtmlEditor/DT_GameDataTable --reports Saved/QAReports
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from qa_toolkit.report import analyze_paths, write_html, write_json  # noqa: E402


def run(project_root: str | Path | None = None,
        levels_dir: str | Path | None = None,
        reports_dir: str | Path | None = None) -> list[dict]:
    root = Path(project_root).resolve() if project_root else _TOOLS_DIR.parent
    levels = Path(levels_dir) if levels_dir else root / "HtmlEditor" / "DT_GameDataTable"
    reports = Path(reports_dir) if reports_dir else root / "Saved" / "QAReports"
    results = analyze_paths([levels])
    write_json(results, reports / "qa_report.json")
    write_html(results, reports / "qa_report.html")
    passed = sum(1 for r in results if r["passed"])
    print(f"[PushBox QA] {passed}/{len(results)} levels passed; report: {reports}")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"  [{status}] {r['source']}: {r['width']}x{r['height']} | "
              f"可解={r['solvable']} | 最少推箱={r['pushes']} | 状态={r['states_explored']}")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BoxPushingGame level CSV files")
    parser.add_argument("--levels", default=None, help="CSV directory, default HtmlEditor/DT_GameDataTable")
    parser.add_argument("--reports", default=None, help="report directory, default Saved/QAReports")
    args = parser.parse_args(argv)
    results = run(levels_dir=args.levels, reports_dir=args.reports)
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
