from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from aoi.evaluation import metrics
from aoi.simulation.incidents import Incident
from app.main import create_app


def run(client, count, incidents=()):
    conveyor = client.app.state.services.conveyor
    return [conveyor.step(list(incidents)) for _ in range(count)]


@pytest.fixture
def busy(station_settings):
    """Mỗi giờ 30 bảng, 15% bảng có lỗi, như cấu hình thật."""
    settings = replace(
        station_settings,
        board=replace(station_settings.board, defect_board_rate=0.15),
        line=replace(station_settings.line, minutes_per_board=2),
    )
    with TestClient(create_app(settings)) as client:
        yield client


def review_everything(client, board_id, action="confirmed", class_id=1):
    for tile in client.get(f"/api/boards/{board_id}").json()["images"]:
        image = client.get(f"/api/images/{tile['id']}").json()
        for box in image["boxes"]:
            body = {"action": action, "detection_id": box["id"], "class_id": class_id}
            client.post(f"/api/images/{image['id']}/reviews", json=body)
        if image["boxes"]:
            client.post(f"/api/images/{image['id']}/reviews", json={"action": "image_done"})


def test_hourly_counts_match_boards_one_by_one(busy):
    run(busy, 75)
    boards = busy.get("/api/boards", params={"limit": 500}).json()
    for station in (None, "ST-01"):
        rows = busy.get("/api/stats", params={"station": station} if station else {}).json()["hours"]
        for row in rows:
            same = [b for b in boards if b["captured_at"][:13] == row["hour"] and station in (None, b["station"])]
            assert row["boards"] == len(same)
            assert row["flagged"] == sum(b["box_count"] > 0 for b in same)
        assert sum(r["boards"] for r in rows) == sum(station in (None, b["station"]) for b in boards)


def test_silent_on_a_normal_day_and_alerts_on_an_incident(busy):
    run(busy, 30 * 4)
    assert busy.get("/api/stats").json()["alerts"] == []
    run(busy, 30, [Incident("x", "dark", level=0.9, stations=("ST-02",))])
    found = busy.get("/api/stats").json()["alerts"]
    assert found and {a["hour"] for a in found} == {"2027-01-04T10"}
    assert "ST-02" in {a["station"] for a in found} and "ST-01" not in {a["station"] for a in found}


def test_hour_window_and_board_filter_agree(busy):
    run(busy, 75)
    rows = busy.get("/api/stats", params={"hours": 1}).json()["hours"]
    assert [r["hour"] for r in rows] == ["2027-01-04T08"]
    boards = busy.get("/api/boards", params={"hour": "2027-01-04T08"}).json()
    assert len(boards) == rows[0]["boards"] == 15
    assert busy.get("/api/boards", params={"hour": "x"}).status_code == 422


def test_types_come_from_qc_when_machine_cannot_tell(client):
    [board] = run(client, 1)
    boxes = client.get(f"/api/boards/{board}").json()["box_count"]
    review_everything(client, board, class_id=3)
    types = {t["class_id"]: t for t in client.get("/api/stats").json()["types"]}
    assert types[0]["machine"] == boxes and types[3]["qc"] == boxes


def test_scores_wait_for_the_exercise_and_use_it(client, monkeypatch):
    def not_written(*_):
        raise NotImplementedError

    monkeypatch.setattr(metrics, "precision_recall", not_written)
    [board] = run(client, 1)
    assert client.get("/api/stats").json()["qc"]["precision"] is None
    review_everything(client, board)
    qc = client.get("/api/stats").json()["qc"]
    assert qc["precision"] is None and "metrics.py" in qc["note"]

    calls = []
    monkeypatch.setattr(metrics, "precision_recall", lambda *counts: calls.append(counts) or (0.25, 0.75))
    qc = client.get("/api/stats").json()["qc"]
    assert (qc["precision"], qc["recall"]) == (0.25, 0.75)
    assert calls == [(qc["confirmed"], 0, 0)]


def test_weekly_report(client, no_rules):
    empty = client.get("/api/stats/weekly", params={"start": "2026-01-05"}).text
    assert "| Bảng đã kiểm tra | 0 |" in empty and "chưa đo" in empty
    [board] = run(client, 1)
    review_everything(client, board)
    report = client.get("/api/stats/weekly", params={"start": "2027-01-04"}).text
    assert "| Bảng đã kiểm tra | 1 |" in report
    assert "| Bảng chưa có quyết định | 1 |" in report
    assert "1. đứt mạch (开路)" in report
    assert client.get("/api/stats/weekly", params={"start": "2027-01-05"}).text.count("| 0 |") >= 3
