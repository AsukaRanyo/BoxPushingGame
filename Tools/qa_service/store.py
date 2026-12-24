"""Simple file-backed report store; reports survive a service restart."""
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from qa_toolkit.report import write_html

ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


class ReportStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def new_id(self) -> str:
        return uuid.uuid4().hex

    def save(self, result: dict[str, Any]) -> str:
        report_id = self.new_id()
        payload = {"id": report_id, **result}
        (self.root / f"{report_id}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        write_html([result], self.root / f"{report_id}.html")
        return report_id

    def get(self, report_id: str) -> dict[str, Any] | None:
        if not ID_PATTERN.match(report_id):
            return None
        path = self.root / f"{report_id}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def read_html(self, report_id: str) -> str | None:
        if not ID_PATTERN.match(report_id):
            return None
        path = self.root / f"{report_id}.html"
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            return None
