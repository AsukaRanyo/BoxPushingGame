"""Locust load scenarios for the PushBox QA FastAPI service.

Start the API first, then run from the Tools directory (CMD syntax):

    .venv\\Scripts\\python.exe -m locust -f locustfile.py --host http://127.0.0.1:8000

    .venv\\Scripts\\python.exe -m locust -f locustfile.py --host http://127.0.0.1:8000 ^
        --headless -u 10 -r 2 -t 20s --only-summary ^
        --csv=..\\Saved\\LoadTests\\locust --html=..\\Saved\\LoadTests\\locust.html

The default scenario validates demo1.csv and reads its JSON report; a smaller
batch task validates demo1.csv + level_1.csv via validate-batch.
"""
from __future__ import annotations

from pathlib import Path

from locust import HttpUser, between, task

DATA_DIR = Path(__file__).resolve().parents[1] / "HtmlEditor" / "DT_GameDataTable"
DEMO1 = (DATA_DIR / "demo1.csv").read_bytes()
LEVEL_1 = (DATA_DIR / "level_1.csv").read_bytes()


class QAUser(HttpUser):
    """A worker repeatedly submits a small valid level and reads its report."""

    wait_time = between(0.05, 0.15)

    def _check_validation_response(self, response) -> str | None:
        if response.status_code != 200:
            response.failure(f"HTTP {response.status_code}: {response.text[:120]}")
            return None
        try:
            payload = response.json()
        except ValueError:
            response.failure("response is not JSON")
            return None
        if not payload.get("passed") or not payload.get("solvable"):
            response.failure(f"unexpected QA result: passed={payload.get('passed')} solvable={payload.get('solvable')}")
            return None
        return payload.get("report_url")

    @task(5)
    def validate_demo_and_read_report(self):
        report_url = None
        with self.client.post(
            "/api/levels/validate",
            files={"file": ("demo1.csv", DEMO1, "text/csv")},
            name="POST validate (demo1)",
            catch_response=True,
        ) as response:
            report_url = self._check_validation_response(response)
        if report_url:
            with self.client.get(report_url, name="GET report (JSON)", catch_response=True) as report:
                if report.status_code != 200:
                    report.failure(f"HTTP {report.status_code}")
                else:
                    try:
                        payload = report.json()
                    except ValueError:
                        report.failure("report is not JSON")
                    else:
                        if not payload.get("passed"):
                            report.failure("report says not passed")

    @task(1)
    def validate_batch(self):
        files = [
            ("files", ("demo1.csv", DEMO1, "text/csv")),
            ("files", ("level_1.csv", LEVEL_1, "text/csv")),
        ]
        with self.client.post(
            "/api/levels/validate-batch",
            files=files,
            name="POST validate-batch (2 files)",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
                return
            try:
                payload = response.json()
            except ValueError:
                response.failure("batch response is not JSON")
                return
            if payload.get("total") != 2 or payload.get("passed") != 2 or payload.get("failed") != 0:
                response.failure(f"unexpected batch summary: {payload.get('total')}/{payload.get('passed')}/{payload.get('failed')}")
