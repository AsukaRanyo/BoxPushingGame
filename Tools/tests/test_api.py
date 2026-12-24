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
