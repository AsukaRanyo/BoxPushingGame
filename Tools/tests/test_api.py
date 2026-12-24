"""Black-box HTTP API tests: pytest + requests against a real uvicorn server."""
from __future__ import annotations

import requests

from conftest import DATA_DIR

HEADER = "行命名,LevelNum,X,Y,ActorType\n"
ACTOR = {"#": "Wall", "@": "Player", "$": "Box", ".": "Goal", " ": "Empty"}


def grid_to_csv(rows: list[str], level_num: int = 1) -> str:
    lines = [HEADER.strip()]
    seq = 1
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            lines.append(f"{seq},{level_num},{x},{y},{ACTOR[ch]}")
            seq += 1
    return "\r\n".join(lines) + "\r\n"


def post_csv(base: str, name: str, content: str | bytes):
    payload = content.encode("utf-8") if isinstance(content, str) else content
    return requests.post(
        base + "/api/levels/validate",
        files={"file": (name, payload, "text/csv")},
        timeout=15,
    )


def assert_issue_shape(items):
    for item in items:
        assert set(item.keys()) == {"code", "message", "x", "y"}, item
        assert isinstance(item["code"], str) and isinstance(item["message"], str)
        assert item["x"] is None or isinstance(item["x"], int)
        assert item["y"] is None or isinstance(item["y"], int)


def test_upload_valid_level_and_get_report_html_download(live_server):
    content = (DATA_DIR / "level_1.csv").read_bytes()
    response = post_csv(live_server, "level_1.csv", content)
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is True
    assert data["solvable"] is True
    assert data["pushes"] == 4
    assert data["states_explored"] == 5
    assert data["errors"] == []
    assert data["warnings"] == []
    assert data["report_url"] == f"/api/levels/{data['id']}/report"

    report = requests.get(live_server + data["report_url"], timeout=15)
    assert report.status_code == 200
    payload = report.json()
    assert payload["id"] == data["id"]
    assert payload["source"] == "level_1.csv"
    assert payload["passed"] is True
    assert payload["solvable"] is True
    assert payload["pushes"] == 4
    assert_issue_shape(payload["errors"])
    assert_issue_shape(payload["warnings"])

    html = requests.get(live_server + data["report_url"] + "?format=html", timeout=15)
    assert html.status_code == 200
    assert "text/html" in html.headers["content-type"]
    assert "推箱子关卡质量报告" in html.text
    assert "level_1.csv" in html.text

    download = requests.get(live_server + data["report_url"] + "?format=html&download=true", timeout=15)
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    assert download.text == html.text


def test_empty_file_returns_csv005(live_server):
    response = post_csv(live_server, "empty.csv", b"")
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    assert data["solvable"] is None
    codes = [issue["code"] for issue in data["errors"]]
    assert "CSV005" in codes
    assert_issue_shape(data["errors"])
    assert requests.get(live_server + data["report_url"], timeout=15).status_code == 200


def test_missing_required_column_returns_csv001(live_server):
    response = post_csv(live_server, "bad_columns.csv", "LevelNum,X,Y\n1,0,0\n")
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    assert "CSV001" in [issue["code"] for issue in data["errors"]]
    assert_issue_shape(data["errors"])


def test_unknown_actor_type_returns_csv004_with_coordinates(live_server):
    content = HEADER + "1,1,0,0,Player\n2,1,1,0,Rocket\n"
    response = post_csv(live_server, "unknown.csv", content)
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    unknown = [issue for issue in data["errors"] if issue["code"] == "CSV004"]
    assert unknown and unknown[0]["x"] == 1 and unknown[0]["y"] == 0
    assert_issue_shape(data["errors"])


def test_multiple_players_returns_rule001(live_server):
    response = post_csv(live_server, "two_players.csv", grid_to_csv(["#####", "#@$@#", "#..##", "#####"]))
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    assert "RULE001" in [issue["code"] for issue in data["errors"]]
    assert_issue_shape(data["errors"])


def test_box_goal_mismatch_returns_rule002(live_server):
    response = post_csv(live_server, "mismatch.csv", grid_to_csv(["#####", "#@$.#", "#..##", "#####"]))
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    assert "RULE002" in [issue["code"] for issue in data["errors"]]
    assert_issue_shape(data["errors"])


def test_unsolvable_level_returns_solver001(live_server):
    # Box is trapped in the top-left corner and is not on a goal.
    response = post_csv(live_server, "unsolvable.csv", grid_to_csv(["#####", "#$@.#", "#####"]))
    assert response.status_code == 200
    data = response.json()
    assert data["passed"] is False
    assert data["solvable"] is False
    assert "SOLVER001" in [issue["code"] for issue in data["errors"]]
    assert_issue_shape(data["errors"])
    report = requests.get(live_server + data["report_url"], timeout=15).json()
    assert report["errors"][0]["code"] == "SOLVER001"


def test_missing_report_returns_404_unified_error(live_server):
    response = requests.get(live_server + "/api/levels/" + "0" * 32 + "/report", timeout=15)
    assert response.status_code == 404
    assert set(response.json().keys()) == {"code", "message", "x", "y"}
    assert response.json()["code"] == "REPORT_NOT_FOUND"


def test_missing_file_field_returns_422_unified_error(live_server):
    response = requests.post(live_server + "/api/levels/validate", data={"x": "1"}, timeout=15)
    assert response.status_code == 422
    assert set(response.json().keys()) == {"code", "message", "x", "y"}
    assert response.json()["code"] == "REQUEST_INVALID"


def test_batch_validate_returns_table_data_and_downloadable_reports(live_server):
    files = [
        ("files", ("level_1.csv", (DATA_DIR / "level_1.csv").read_bytes(), "text/csv")),
        ("files", ("demo1.csv", (DATA_DIR / "demo1.csv").read_bytes(), "text/csv")),
    ]
    response = requests.post(live_server + "/api/levels/validate-batch", files=files, timeout=15)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert data["passed"] == 2
    assert data["failed"] == 0
    assert [r["source"] for r in data["results"]] == ["level_1.csv", "demo1.csv"]
    assert data["results"][0]["pushes"] == 4
    assert data["results"][1]["pushes"] == 1
    assert data["report_url"] == f"/api/batches/{data['id']}/report"

    json_report = requests.get(live_server + data["report_url"], timeout=15)
    assert json_report.status_code == 200
    payload = json_report.json()
    assert payload["total"] == 2 and payload["passed"] == 2 and payload["failed"] == 0
    assert len(payload["results"]) == 2

    html_report = requests.get(live_server + data["report_url"] + "?format=html", timeout=15)
    assert html_report.status_code == 200
    assert "推箱子关卡质量报告" in html_report.text
    assert "level_1.csv" in html_report.text and "demo1.csv" in html_report.text

    for suffix, expected_type in (("?format=html&download=true", "text/html"),
                                  ("?format=json&download=true", "application/json")):
        download = requests.get(live_server + data["report_url"] + suffix, timeout=15)
        assert download.status_code == 200
        assert expected_type in download.headers["content-type"]
        assert "attachment" in download.headers["content-disposition"]


def test_batch_shows_failed_rows_and_error_codes(live_server):
    files = [
        ("files", ("good.csv", (DATA_DIR / "demo1.csv").read_bytes(), "text/csv")),
        ("files", ("empty.csv", b"", "text/csv")),
    ]
    response = requests.post(live_server + "/api/levels/validate-batch", files=files, timeout=15)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2 and data["passed"] == 1 and data["failed"] == 1
    bad = [r for r in data["results"] if r["source"] == "empty.csv"][0]
    assert bad["passed"] is False
    assert bad["errors"][0]["code"] == "CSV005"
    assert_issue_shape(bad["errors"])


def test_project_status_and_one_click_validate_all(live_server):
    status = requests.get(live_server + "/api/project/status", timeout=15)
    assert status.status_code == 200
    project = status.json()
    assert project["project"] == "BoxPushingGame"
    assert project["level_count"] == 5
    assert "level_1.csv" in project["level_names"]
    assert project["editor_url"] == "/editor/"

    response = requests.post(live_server + "/api/project/validate-all", timeout=30)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5 and data["passed"] == 5 and data["failed"] == 0
    assert sorted(r["source"] for r in data["results"]) == sorted(project["level_names"])
    assert all(r["passed"] and r["solvable"] for r in data["results"])
    assert data["report_url"].startswith("/api/batches/")

    refreshed = requests.get(live_server + "/api/project/status", timeout=15).json()
    assert refreshed["report_html_url"] == "/reports/qa_report.html"
    assert refreshed["report_json_url"] == "/reports/qa_report.json"

    html = requests.get(live_server + "/reports/qa_report.html", timeout=15)
    assert html.status_code == 200
    assert "推箱子关卡质量报告" in html.text
    editor = requests.get(live_server + "/editor/", timeout=15)
    assert editor.status_code == 200
    assert "推箱子关卡编辑器" in editor.text
