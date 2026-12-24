# -*- coding: utf-8 -*-
"""Unreal Editor Python entry point for BoxPushingGame level QA.

Run in the Unreal Python console or through a Python Editor Script node:
    import level_qa; level_qa.run()
Reports go to Saved/QAReports/.
"""
from __future__ import annotations

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_TOOLS_DIR = _PROJECT_ROOT / "Tools"
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from run_qa import run  # noqa: E402


def run_qa_report():
    """Backward-friendly alias for editor users."""
    return run(project_root=_PROJECT_ROOT)


if __name__ == "__main__":
    run_qa_report()
