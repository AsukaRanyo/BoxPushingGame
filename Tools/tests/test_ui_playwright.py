"""Browser E2E: upload -> validate -> view report -> download report.

Uses a locally installed Chrome/Edge through Playwright's `channel` option, so no
browser download is required. Run with pytest; skips clearly if Playwright/browser
is unavailable.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from conftest import DATA_DIR

playwright_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    last_error = None
    with playwright_api.sync_playwright() as p:
        for channel in ("chrome", "msedge"):
            try:
                browser_instance = p.chromium.launch(channel=channel, headless=True, args=["--no-sandbox"])
                yield browser_instance
                browser_instance.close()
                return
            except Exception as exc:  # browser channel not installed
                last_error = exc
        pytest.skip(f"no Chrome/Edge found for Playwright: {last_error}")


def test_upload_validate_view_and_download_report(live_server, browser):
    page = browser.new_page()
    try:
        page.goto(live_server + "/", wait_until="networkidle")
        page.set_input_files("#file-input", str(DATA_DIR / "level_1.csv"))
        page.click("#validate-button")

        playwright_api.expect(page.locator("#result-card")).to_be_visible()
        playwright_api.expect(page.locator("#status-text")).to_have_text("通过")
        playwright_api.expect(page.locator("#solvable-text")).to_have_text("可解")
        playwright_api.expect(page.locator("#pushes-text")).to_have_text("4")
        playwright_api.expect(page.locator("#issues-list")).to_contain_text("未发现问题")

        with page.expect_popup() as popup_info:
            page.click("#view-report-link")
        report_page = popup_info.value
        try:
            playwright_api.expect(report_page.locator("h1")).to_contain_text("推箱子关卡质量报告")
            playwright_api.expect(report_page.locator("body")).to_contain_text("level_1.csv")
        finally:
            report_page.close()

        with page.expect_download() as download_info:
            page.click("#download-report-link")
        download = download_info.value
        assert download.suggested_filename.endswith(".html")
        saved_to = Path(download.path())
        assert saved_to.exists()
        text = saved_to.read_text(encoding="utf-8")
        assert "推箱子关卡质量报告" in text
        assert "level_1.csv" in text
    finally:
        page.close()
