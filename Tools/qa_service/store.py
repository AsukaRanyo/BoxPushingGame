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

    def save_batch(self, reports: list[dict], raw_results: list[dict]) -> str:
        batch_id = self.new_id()
        payload = {
            "id": batch_id,
            "total": len(reports),
            "passed": sum(1 for r in reports if r.get("passed")),
            "failed": sum(1 for r in reports if not r.get("passed")),
            "results": reports,
            "report_url": f"/api/batches/{batch_id}/report",
        }
        (self.root / f"batch_{batch_id}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        write_html(raw_results, self.root / f"batch_{batch_id}.html")
        return batch_id

    def get_batch(self, batch_id: str) -> dict[str, Any] | None:
        if not ID_PATTERN.match(batch_id):
            return None
        path = self.root / f"batch_{batch_id}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def read_batch_html(self, batch_id: str) -> str | None:
        if not ID_PATTERN.match(batch_id):
            return None
        path = self.root / f"batch_{batch_id}.html"
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            return None
