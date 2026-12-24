"""CSV parser for Unreal DataTable-compatible push-box level files."""
from __future__ import annotations

import csv
import io
from pathlib import Path

from .models import Issue, Level, ParseResult, VALID_ACTORS

REQUIRED_COLUMNS = {"LevelNum", "X", "Y", "ActorType"}


def parse_level_file(path: str | Path) -> ParseResult:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="gb18030")
    return parse_csv_text(text)


def parse_csv_text(text: str) -> ParseResult:
    if not text or not text.strip():
        return ParseResult(None, [Issue("CSV005", "error", "没有有效数据行")], 0)
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = set(reader.fieldnames or [])
    missing_cols = sorted(REQUIRED_COLUMNS - fieldnames)
    if not fieldnames or missing_cols:
        return ParseResult(
            None,
            [Issue("CSV001", "error", "缺少必需列: " + (", ".join(missing_cols) or "表头为空"))],
            0,
        )

    rows = list(reader)
    issues: list[Issue] = []
    placed: dict[tuple[int, int], str] = {}
    level_nums: set[int] = set()
    max_x = -1
    max_y = -1
    duplicate_count = 0

    for line_no, row in enumerate(rows, start=2):
        try:
            x = int(str(row["X"]).strip())
            y = int(str(row["Y"]).strip())
            level_num = int(str(row["LevelNum"]).strip())
        except (TypeError, ValueError):
            issues.append(Issue("CSV002", "error", f"第 {line_no} 行坐标或关卡号不是整数"))
            continue
        if x < 0 or y < 0:
            issues.append(Issue("CSV003", "error", f"第 {line_no} 行坐标不能为负", x, y))
            continue
        level_nums.add(level_num)
        max_x = max(max_x, x)
        max_y = max(max_y, y)

        actor = (row.get("ActorType") or "").strip()
        if actor not in VALID_ACTORS:
            issues.append(Issue("CSV004", "error", f"第 {line_no} 行未知 ActorType: {actor!r}", x, y))
            continue
        pos = (x, y)
        if pos in placed:
            duplicate_count += 1
            issues.append(Issue("GRID001", "error", f"第 {line_no} 行坐标重复: {pos}", x, y))
            continue
        placed[pos] = actor

    if not placed:
        return ParseResult(None, issues + [Issue("CSV005", "error", "没有有效数据行")], len(rows))

    width, height = max_x + 1, max_y + 1
    cells = [["Empty" for _ in range(width)] for _ in range(height)]
    missing = 0
    for x in range(width):
        for y in range(height):
            actor = placed.get((x, y))
            if actor is None:
                missing += 1
            else:
                cells[y][x] = actor
    if missing:
        issues.append(Issue("GRID002", "error", f"网格不完整：{width}x{height} 网格缺少 {missing} 个坐标"))

    if len(level_nums) > 1:
        issues.append(
            Issue("RULE004", "error", "同一文件 LevelNum 不一致: " + ", ".join(map(str, sorted(level_nums))))
        )
    level_num = sorted(level_nums)[0] if level_nums else 0
    level = Level(level_num=level_num, width=width, height=height, cells=cells)
    return ParseResult(level, issues, len(rows))
