"""Rule checks that do not require solving the puzzle."""
from __future__ import annotations

from .models import Issue, Level


def validate_level(level: Level) -> list[Issue]:
    issues: list[Issue] = []
    players = len(level.players)
    boxes = len(level.boxes)
    goals = len(level.goals)

    if players != 1:
        issues.append(Issue("RULE001", "error", f"玩家数量必须恰好为 1，实际为 {players}"))
    if boxes == 0 or goals == 0:
        issues.append(Issue("RULE003", "error", f"至少需要 1 个箱子与 1 个目标点（箱子={boxes}，目标={goals}）"))
    elif boxes != goals:
        issues.append(Issue("RULE002", "error", f"箱子数量与目标数量不相等（箱子={boxes}，目标={goals}）"))
    if level.level_num <= 0:
        issues.append(Issue("RULE005", "warning", f"LevelNum 为 {level.level_num}，通常应从 1 开始"))
    return issues
