"""Command line entry point: python -m qa_toolkit validate data/levels --html reports/qa_report.html"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .report import analyze_paths, write_html, write_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qa_toolkit", description="推箱子关卡质量保障平台")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="校验一个或多个 CSV 关卡文件/目录")
    validate.add_argument("paths", nargs="+", help="CSV 文件或目录")
    validate.add_argument("--json", dest="json_path", help="输出 JSON 报告路径")
    validate.add_argument("--html", dest="html_path", help="输出 HTML 报告路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate":
        results = analyze_paths([Path(p) for p in args.paths])
        for r in results:
            status = "PASS" if r["passed"] else "FAIL"
            solvable = {True: "可解", False: "无解", None: "未判定"}[r["solvable"]]
            print(f"[{status}] {r['source']}: {r['width']}x{r['height']} | 可解={solvable} | "
                  f"最少推箱={r['pushes'] if r['pushes'] is not None else '-'} | "
                  f"搜索状态={r['states_explored']} | 问题={len(r['issues'])}")
            for issue in r["issues"]:
                print(f"  - {issue['severity']} {issue['code']}: {issue['message']}")
        if args.json_path:
            write_json(results, args.json_path)
            print(f"JSON 报告: {args.json_path}")
        if args.html_path:
            write_html(results, args.html_path)
            print(f"HTML 报告: {args.html_path}")
        return 0 if all(r["passed"] for r in results) else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
