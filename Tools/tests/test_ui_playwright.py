"""Browser E2E: batch upload -> validate -> view summary -> download HTML/JSON.

Uses an installed Chrome/Edge through Playwright `channel` when available, else
Playwright's bundled Chromium (installed in CI via `playwright install chromium`).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import DATA_DIR

playwright_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    launch_errors = []
    with playwright_api.sync_playwright() as p:
        for kwargs in ({"channel": "chrome"}, {"channel": "msedge"}, {}):
            try:
                browser_instance = p.chromium.launch(headless=True, args=["--no-sandbox"], **kwargs)
            except Exception as exc:
                launch_errors.append(str(exc))
                continue
            try:
                yield browser_instance
            finally:
                browser_instance.close()
            return
        pytest.skip("no usable Chromium browser for Playwright: " + " | ".join(launch_errors))


def test_batch_upload_validate_view_and_download_reports(live_server, browser):
    page = browser.new_page(accept_downloads=True)
    try:
        page.goto(live_server + "/", wait_until="networkidle")
        page.set_input_files("#file-input", [str(DATA_DIR / "level_1.csv"), str(DATA_DIR / "demo1.csv")])
        playwright_api.expect(page.locator("#file-list .file-chip")).to_have_count(2)
        page.click("#validate-button")

        playwright_api.expect(page.locator("#result-card")).to_be_visible()
        playwright_api.expect(page.locator("#summary-badge")).to_have_text("全部通过")
        playwright_api.expect(page.locator("#summary-text")).to_contain_text("2 个通过，0 个未通过")
        rows = page.locator("#results-body tr")
        playwright_api.expect(rows).to_have_count(2)
        playwright_api.expect(rows.nth(0)).to_contain_text("level_1.csv")
        playwright_api.expect(rows.nth(0)).to_contain_text("通过")
        playwright_api.expect(rows.nth(0)).to_contain_text("可解")
        playwright_api.expect(rows.nth(0)).to_contain_text("4")
        playwright_api.expect(rows.nth(1)).to_contain_text("demo1.csv")
        playwright_api.expect(rows.nth(1)).to_contain_text("1")

        with page.expect_popup() as popup_info:
            page.click("#view-report-link")
        report_page = popup_info.value
        try:
            playwright_api.expect(report_page.locator("h1")).to_contain_text("推箱子关卡质量报告")
            playwright_api.expect(report_page.locator("body")).to_contain_text("level_1.csv")
            playwright_api.expect(report_page.locator("body")).to_contain_text("demo1.csv")
        finally:
            report_page.close()

        with page.expect_download() as download_info:
            page.click("#download-json-link")
        json_download = download_info.value
        assert json_download.suggested_filename.endswith(".json")
        payload = json.loads(Path(json_download.path()).read_text(encoding="utf-8"))
        assert payload["total"] == 2 and payload["passed"] == 2 and payload["failed"] == 0
        assert [r["source"] for r in payload["results"]] == ["level_1.csv", "demo1.csv"]

        with page.expect_download() as download_info:
            page.click("#download-html-link")
        html_download = download_info.value
        assert html_download.suggested_filename.endswith(".html")
        html_text = Path(html_download.path()).read_text(encoding="utf-8")
        assert "推箱子关卡质量报告" in html_text
        assert "level_1.csv" in html_text and "demo1.csv" in html_text
    finally:
        page.close()


def test_drag_drop_multiple_csv_files(live_server, browser):
    page = browser.new_page()
    try:
        page.goto(live_server + "/", wait_until="networkidle")
        files = [
            {"name": "level_1.csv", "text": (DATA_DIR / "level_1.csv").read_text(encoding="utf-8")},
            {"name": "demo1.csv", "text": (DATA_DIR / "demo1.csv").read_text(encoding="utf-8")},
        ]
        page.evaluate(
            """(files) => {
                const dt = new DataTransfer();
                for (const f of files) dt.items.add(new File([f.text], f.name, {type: 'text/csv'}));
                const zone = document.getElementById('drop-zone');
                zone.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: dt}));
            }""",
            files,
        )
        playwright_api.expect(page.locator("#file-list .file-chip")).to_have_count(2)
        page.click("#validate-button")
        playwright_api.expect(page.locator("#result-card")).to_be_visible()
        playwright_api.expect(page.locator("#results-body tr")).to_have_count(2)
        playwright_api.expect(page.locator("#summary-badge")).to_have_text("全部通过")
    finally:
        page.close()


def test_one_click_project_validation_and_open_editor(live_server, browser):
    page = browser.new_page()
    try:
        page.goto(live_server + "/", wait_until="networkidle")
        playwright_api.expect(page.locator("#project-status")).to_contain_text("关卡：5 个")
        playwright_api.expect(page.locator("#open-editor-link")).to_have_attribute("href", "/editor/")

        page.click("#validate-project-button")
        playwright_api.expect(page.locator("#result-card")).to_be_visible()
        playwright_api.expect(page.locator("#summary-badge")).to_have_text("全部通过")
        playwright_api.expect(page.locator("#results-body tr")).to_have_count(5)
        playwright_api.expect(page.locator("#project-report-link")).to_have_attribute("href", "/reports/qa_report.html")

        editor_page = browser.new_page()
        try:
            editor_page.goto(live_server + "/editor/", wait_until="networkidle")
            playwright_api.expect(editor_page.locator("h1")).to_contain_text("推箱子关卡编辑器")
            playwright_api.expect(editor_page.locator("button.primary")).to_have_text("校验当前关卡")
        finally:
            editor_page.close()
    finally:
        page.close()
