"""Push-based BFS solver for Sokoban-style push-box levels."""
from __future__ import annotations

from collections import deque

from .models import Level, SolveResult

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _reachable(player: tuple[int, int], boxes: frozenset[tuple[int, int]],
               walls: set[tuple[int, int]], width: int, height: int) -> set[tuple[int, int]]:
    seen = {player}
    queue = deque([player])
    while queue:
        x, y = queue.popleft()
        for dx, dy in DIRECTIONS:
            nxt = (x + dx, y + dy)
            if nxt in seen or nxt in walls or nxt in boxes:
                continue
            if not (0 <= nxt[0] < width and 0 <= nxt[1] < height):
                continue
            seen.add(nxt)
            queue.append(nxt)
    return seen


def _corner_deadlock(pos: tuple[int, int], goals: set[tuple[int, int]],
                      walls: set[tuple[int, int]]) -> bool:
    if pos in goals:
        return False
    x, y = pos
    left_right = (x - 1, y) in walls or (x + 1, y) in walls
    up_down = (x, y - 1) in walls or (x, y + 1) in walls
    return left_right and up_down


def solve(level: Level, max_states: int = 200_000) -> SolveResult:
    """Return whether the level is solvable and the minimum number of pushes found.

    The search state is (player position, frozenset of box positions). Player moves
    are compressed into a reachability flood-fill; one BFS edge equals one box push.
    """
    players = level.players
    boxes = level.boxes
    goals = level.goals
    walls = level.walls
    if len(players) != 1 or len(boxes) != len(goals) or not boxes or not goals:
        return SolveResult(None, None, 0, "关卡结构不符合求解前置条件")

    player = next(iter(players))
    start_boxes = frozenset(boxes)
    queue = deque([(player, start_boxes, 0)])
    visited = {(player, start_boxes)}
    states = 0

    while queue:
        player, current_boxes, pushes = queue.popleft()
        states += 1
        if current_boxes == goals:
            return SolveResult(True, pushes, states)
        if states >= max_states:
            return SolveResult(None, None, states, f"达到状态上限 {max_states}，未判定可解性")

        reachable = _reachable(player, current_boxes, walls, level.width, level.height)
        for box_x, box_y in current_boxes:
            for dx, dy in DIRECTIONS:
                behind = (box_x - dx, box_y - dy)
                dest = (box_x + dx, box_y + dy)
                if behind not in reachable:
                    continue
                if dest in walls or dest in current_boxes:
                    continue
                if not (0 <= dest[0] < level.width and 0 <= dest[1] < level.height):
                    continue
                if _corner_deadlock(dest, goals, walls):
                    continue
                next_boxes = frozenset((current_boxes - {(box_x, box_y)}) | {dest})
                next_state = ((box_x, box_y), next_boxes)
                if next_state in visited:
                    continue
                visited.add(next_state)
                queue.append((next_state[0], next_boxes, pushes + 1))

    return SolveResult(False, None, states, "搜索空间耗尽，无解")
