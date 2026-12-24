"""Core data models for the PushBox QA Toolkit."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

VALID_ACTORS = ("Wall", "Empty", "Player", "Box", "Goal")


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str  # "error" | "warning"
    message: str
    x: Optional[int] = None
    y: Optional[int] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Level:
    level_num: int
    width: int
    height: int
    cells: list[list[str]]  # cells[y][x]

    def at(self, x: int, y: int) -> str:
        return self.cells[y][x]

    def coordinates(self, actor: str) -> set[tuple[int, int]]:
        return {
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if self.cells[y][x] == actor
        }

    @property
    def walls(self) -> set[tuple[int, int]]:
        return self.coordinates("Wall")

    @property
    def boxes(self) -> set[tuple[int, int]]:
        return self.coordinates("Box")

    @property
    def goals(self) -> set[tuple[int, int]]:
        return self.coordinates("Goal")

    @property
    def players(self) -> set[tuple[int, int]]:
        return self.coordinates("Player")


@dataclass
class ParseResult:
    level: Optional[Level]
    issues: list[Issue]
    row_count: int = 0


@dataclass
class SolveResult:
    solvable: Optional[bool]
    pushes: Optional[int]
    states_explored: int
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)
