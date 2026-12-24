# -*- coding: utf-8 -*-
"""One-click launcher for the BoxPushingGame unified level workbench.

Double-click ``一键启动工作台.cmd`` (or run this file with the project venv).
The launcher:
  1. reuses a workbench already listening on ports 8000-8010;
  2. otherwise picks a free local port and starts the FastAPI/uvicorn service;
  3. waits for /health, then opens the default browser on the workbench portal.
Press Ctrl+C or close the console window to stop the service.
"""
from __future__ import annotations

import json
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

SERVICE_NAME = "pushbox-qa"


def _health(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=0.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload.get("service") == SERVICE_NAME
    except Exception:
        return False


def _port_free(port: int) -> bool:
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _choose_port() -> tuple[int, bool]:
    for port in range(8000, 8011):
        if _health(port):
            return port, True
        if _port_free(port):
            return port, False
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1], False


def _open_when_ready(port: int, open_browser: bool) -> None:
    url = f"http://127.0.0.1:{port}/"
    deadline = time.time() + 30
    while time.time() < deadline:
        if _health(port):
            if open_browser:
                try:
                    webbrowser.open(url)
                except Exception:
                    print("浏览器未能自动打开，请手动访问：" + url)
            return
        time.sleep(0.2)
    print("服务尚未就绪，请稍后手动访问：" + url)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    open_browser = "--no-browser" not in args
    port, already_running = _choose_port()
    url = f"http://127.0.0.1:{port}/"
    editor_url = f"http://127.0.0.1:{port}/editor/"
    print("=" * 64)
    print(" BoxPushingGame 一站式关卡工作台")
    print(" 工作台: " + url)
    print(" 编辑器: " + editor_url)
    print(" 关闭本窗口或按 Ctrl+C 可停止服务")
    print("=" * 64)

    if already_running:
        print("检测到工作台已经在运行，直接打开现有页面。")
        if open_browser:
            webbrowser.open(url)
        return 0

    try:
        import uvicorn
    except ImportError:
        print("缺少运行依赖。请先在项目根的 CMD 中执行：")
        print(f'  "{sys.executable}" -m pip install -r "{TOOLS / "requirements.txt"}"')
        return 1

    threading.Thread(target=_open_when_ready, args=(port, open_browser), daemon=True).start()
    try:
        uvicorn.run("qa_service.app:app", host="127.0.0.1", port=port, log_level="warning", access_log=False)
    except KeyboardInterrupt:
        print("\n工作台已停止。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
