import time

import pytest

from aoi.inspection.decision import Verdict
from aoi.simulation.incidents import Incident


def enable(client, *incidents):
    assert client.put("/api/station/incidents", json={"enabled": list(incidents)}).status_code == 204


def step(client):
    response = client.post("/api/station/step")
    assert response.status_code == 200, response.text
    return client.get(f"/api/boards/{response.json()['board_id']}").json()


@pytest.fixture
def certain_incidents(services):
    """Cho các sự cố có sẵn xảy ra ở mọi ảnh, để test không phụ thuộc may rủi."""
    for named in services.settings.incidents:
        object.__setattr__(named.incident, "chance", 1.0)
        object.__setattr__(named.incident, "stations", ())


def test_station_runs_when_decision_rules_crash(client, broken_rules):
    board = step(client)
    assert board["received_images"] == board["expected_images"] == 4
    assert board["box_count"] >= 1  # máy vẫn tìm ra lỗi
    assert board["machine_verdict"] is None and board["final_verdict"] is None
    assert "decide_image" in board["verdict_note"]
    state = client.get("/api/station").json()
    assert all(state["rules"].values())
    assert state["undecided_boards"] == 1


def test_real_rules_follow_the_worst_image(client):
    board = step(client)
    assert sorted(i["verdict"] for i in board["images"]) == ["FAIL", "PASS", "PASS", "PASS"]
    assert board["final_verdict"] == "FAIL" and board["verdict_note"] is None
    assert not any(client.get("/api/station").json()["rules"].values())


def test_rule_with_bug_is_never_a_pass(client, fixed_rules, monkeypatch):
    fixed_rules.answers["decide_image"] = "PASS"  # trả về chữ thay vì Verdict
    board = step(client)
    assert board["final_verdict"] is None
    assert "Verdict" in board["verdict_note"]


def test_serials_are_unique_and_survive_restart(client, services, station_settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    first = [step(client)["serial"] for _ in range(3)]
    with TestClient(create_app(station_settings)) as restarted:
        serials = first + [step(restarted)["serial"]]
    assert len(set(serials)) == 4
    assert [s[-6:] for s in serials] == ["000001", "000002", "000003", "000004"]


def test_start_and_pause(client):
    client.post("/api/station/start")
    deadline = time.time() + 10
    while len(client.get("/api/boards").json()) < 2 and time.time() < deadline:
        time.sleep(0.05)
    assert client.post("/api/station/step").status_code == 409
    client.post("/api/station/pause")
    time.sleep(0.5)  # bảng đang làm dở được làm nốt
    count = len(client.get("/api/boards").json())
    assert count >= 2
    time.sleep(0.3)
    assert len(client.get("/api/boards").json()) == count


def test_old_boards_keep_their_thresholds(client):
    old = step(client)
    assert client.put("/api/station/thresholds", json={"review_from": 0.4, "fail_from": 0.9}).status_code == 204
    new = step(client)
    limits = [client.get(f"/api/images/{b['images'][0]['id']}").json()["fail_from"] for b in (old, new)]
    assert limits == [0.6, 0.9]


def test_rejects_thresholds_in_wrong_order(client):
    assert client.put("/api/station/thresholds", json={"review_from": 0.9, "fail_from": 0.4}).status_code == 422


@pytest.mark.parametrize(("incident", "problem"), [("corrupt-tile", "bad_image"), ("no-board-type", "no_board_type")])
def test_unreadable_images_go_to_review(client, certain_incidents, fixed_rules, incident, problem):
    fixed_rules.answers["decide_image"] = Verdict.PASS
    enable(client, incident)
    board = step(client)
    assert {i["problem"] for i in board["images"]} == {problem}
    assert {i["verdict"] for i in board["images"]} == {"REVIEW"}
    assert fixed_rules.calls["decide_image"] == []


def test_photo_that_cannot_be_aligned_goes_to_review(client, services, fixed_rules):
    fixed_rules.answers["decide_image"] = Verdict.PASS
    dark = Incident("x", "dark", level=1.0)
    blank = [dark] * 8  # tối dần nhiều lần đến khi không còn thấy gì
    board_id = services.conveyor.step(blank + [Incident("y", "shift", level=2000)])
    images = client.get(f"/api/boards/{board_id}").json()["images"]
    assert {(i["problem"], i["verdict"]) for i in images} == {("not_aligned", "REVIEW")}


def test_missing_images_are_reported_to_the_board_rule(client, certain_incidents, fixed_rules):
    enable(client, "missing-tile")
    board = step(client)
    assert (board["received_images"], board["expected_images"]) == (0, 4)
    assert fixed_rules.calls["decide_board"][0] == ([], 4)


def test_fill_decisions_only_touches_empty_ones(client, broken_rules, request):
    undecided = step(client)
    rules = request.getfixturevalue("fixed_rules")
    rules.answers.update(decide_image=Verdict.PASS, decide_board=Verdict.PASS)
    decided = step(client)
    rules.answers.update(decide_image=Verdict.FAIL, decide_board=Verdict.FAIL)
    assert client.post("/api/decisions/fill").json() == {"filled_boards": 1}
    assert client.get(f"/api/boards/{undecided['id']}").json()["final_verdict"] == "FAIL"
    assert client.get(f"/api/boards/{decided['id']}").json()["final_verdict"] == "PASS"


def test_pictures_are_served_but_simulation_truth_is_not(client):
    image = step(client)["images"][0]
    assert client.get(f"/api/images/{image['id']}/picture").headers["content-type"] == "image/jpeg"
    assert client.get(f"/api/images/{image['id']}/reference").headers["content-type"] == "image/jpeg"
    assert "sim_has_defect" not in client.get(f"/api/images/{image['id']}").json()


def test_missing_dataset_is_explained(station_settings, tmp_path):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(replace(station_settings, data_root=tmp_path / "trong"))) as client:
        response = client.post("/api/station/step")
    assert response.status_code == 503
    assert "download_visa.py" in response.json()["detail"]


def test_missing_golden_files_are_explained(client, services):
    (services.settings.golden_dir / "pcb1.npz").unlink()
    response = client.post("/api/station/step")
    assert response.status_code == 409 and "tune_golden.py" in response.json()["detail"]
