"""Shared fixtures: start a local uvicorn server in a thread for HTTP/UI tests.

Using requests against a real HTTP listener still exercises the FastAPI app
end-to-end, while pytest-cov can measure qa_service handler coverage in-process.
"""
from __future__ import annotations

import importlib
import os
import socket
import sys
import threading
import time
from pathlib import Path

import pytest
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "HtmlEditor" / "DT_GameDataTable"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    report_dir = tmp_path_factory.mktemp("qa_api_reports")
    os.environ["QA_REPORT_DIR"] = str(report_dir)
    os.environ["QA_PROJECT_REPORT_DIR"] = str(report_dir / "project")
    import uvicorn

    qa_app = importlib.import_module("qa_service.app")
    port = _free_port()
    config = uvicorn.Config(qa_app.app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="qa-test-uvicorn", daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if not thread.is_alive():
                raise RuntimeError("uvicorn test server thread exited early")
            try:
                health = requests.get(base + "/health", timeout=0.5)
                if health.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError("uvicorn test server did not become ready")
        yield base
    finally:
        server.should_exit = True
        thread.join(timeout=10)
