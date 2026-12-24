"""Shared fixtures: launch a real uvicorn process for API and UI tests."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "HtmlEditor" / "DT_GameDataTable"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    """Start uvicorn as a subprocess and wait for /health; then yield base URL."""
    port = _free_port()
    report_dir = tmp_path_factory.mktemp("qa_api_reports")
    env = os.environ.copy()
    env["QA_REPORT_DIR"] = str(report_dir)
    env["PYTHONPATH"] = str(TOOLS_DIR) + os.pathsep + env.get("PYTHONPATH", "")
    output_file = tmp_path_factory.mktemp("qa_api_log") / "uvicorn.log"
    log_handle = output_file.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "qa_service.app:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "warning"],
        cwd=str(TOOLS_DIR),
        env=env,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(150):
            if proc.poll() is not None:
                break
            try:
                r = requests.get(base + "/health", timeout=0.5)
                if r.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(0.1)
        else:
            pass
        if proc.poll() is not None:
            log_handle.flush()
            raise RuntimeError("uvicorn exited early:\n" + output_file.read_text(encoding="utf-8", errors="replace"))
        try:
            health = requests.get(base + "/health", timeout=2)
        except requests.RequestException as exc:
            raise RuntimeError("uvicorn did not become ready") from exc
        if health.status_code != 200:
            raise RuntimeError(f"/health returned {health.status_code}")
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        log_handle.close()
