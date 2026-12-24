"""Pydantic response/error schemas for the PushBox QA HTTP API."""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel


class ErrorItem(BaseModel):
    """Unified error item shape: {code, message, x, y}."""
    code: str
    message: str
    x: Optional[int] = None
    y: Optional[int] = None


class ErrorResponse(BaseModel):
    code: str
    message: str
    x: Optional[int] = None
    y: Optional[int] = None


class LevelReport(BaseModel):
    id: str
    source: str
    level_num: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    players: Optional[int] = None
    boxes: Optional[int] = None
    goals: Optional[int] = None
    passed: bool
    solvable: Optional[bool] = None
    pushes: Optional[int] = None
    states_explored: int = 0
    errors: list[ErrorItem] = []
    warnings: list[ErrorItem] = []
    solve_note: str = ""
    report_url: str


class BatchReport(BaseModel):
    id: str
    total: int
    passed: int
    failed: int
    results: list[LevelReport] = []
    report_url: str
