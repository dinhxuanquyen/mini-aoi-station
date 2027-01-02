import pytest

from aoi.inspection.decision import BoxAction, Verdict


@pytest.fixture
def board(client):
    board_id = client.post("/api/station/step").json()["board_id"]
    return client.get(f"/api/boards/{board_id}").json()


@pytest.fixture
def image(client, board):
    """Ảnh mạch có lỗi trong tấm."""
    found = next(i for i in board["images"] if i["box_count"])
    return client.get(f"/api/images/{found['id']}").json()


def review(client, image, **body):
    return client.post(f"/api/images/{image['id']}/reviews", json=body)


def test_review_survives_reload_and_keeps_machine_result(client, image):
    box = image["boxes"][0]
    assert review(client, image, action="confirmed", detection_id=box["id"], class_id=1, note=" rõ ").status_code == 200
    again = client.get(f"/api/images/{image['id']}").json()
    saved = again["boxes"][0]
    assert (saved["review"]["action"], saved["review"]["class_id"], saved["review"]["note"]) == ("confirmed", 1, "rõ")
    assert {k: saved[k] for k in ("x1", "y1", "x2", "y2", "class_id")} == {
        k: box[k] for k in ("x1", "y1", "x2", "y2", "class_id")
    }


def test_changing_mind_keeps_history(client, services, image):
    box_id = image["boxes"][0]["id"]
    review(client, image, action="confirmed", detection_id=box_id)
    changed = review(client, image, action="false_alarm", detection_id=box_id).json()
    assert changed["boxes"][0]["review"]["action"] == "false_alarm"
    with services.database.connect() as db:
        rows = db.execute("SELECT action, voided_at IS NULL AS live FROM qc_reviews ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [("confirmed", 0), ("false_alarm", 1)]


def test_corrected_box_is_stored_next_to_machine_box(client, image):
    box = image["boxes"][0]
    new = {"x1": 221, "y1": 170, "x2": 260, "y2": 210}
    saved = review(client, image, action="confirmed", detection_id=box["id"], box=new).json()["boxes"][0]
    assert saved["x1"] == box["x1"] and saved["review"]["x1"] == 221


def test_missed_box_is_separate_and_removable(client, image):
    box = {"x1": 10, "y1": 10, "x2": 30, "y2": 30}
    after = review(client, image, action="missed", box=box, class_id=4).json()
    assert len(after["boxes"]) == len(image["boxes"])
    [missed] = after["missed"]
    assert missed["class_id"] == 4
    assert client.delete(f"/api/reviews/{missed['id']}").json()["missed"] == []
    assert client.delete(f"/api/reviews/{missed['id']}").status_code == 409


def test_done_requires_every_box(client, image):
    assert review(client, image, action="image_done").status_code == 409
    for box in image["boxes"]:
        review(client, image, action="false_alarm", detection_id=box["id"])
    assert review(client, image, action="image_done").json()["done"]


def test_removing_a_review_reopens_the_image(client, image):
    for box in image["boxes"]:
        last = review(client, image, action="false_alarm", detection_id=box["id"]).json()
    review(client, image, action="image_done")
    reopened = client.delete(f"/api/reviews/{last['boxes'][0]['review']['id']}").json()
    assert reopened["done"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"action": "confirmed"},
        {"action": "missed"},
        {"action": "missed", "box": {"x1": 30, "y1": 10, "x2": 10, "y2": 30}},
        {"action": "image_done", "detection_id": 1},
        {"action": "confirmed", "detection_id": 1, "class_id": 7},
    ],
)
def test_rejects_incomplete_review(client, image, body):
    assert review(client, image, **body).status_code == 422


def test_rejects_box_of_another_image_or_outside(client, board, image):
    other = next(i for i in board["images"] if i["id"] != image["id"])
    box_id = image["boxes"][0]["id"]
    assert review(client, other, action="confirmed", detection_id=box_id).status_code == 409
    outside = {"x1": 450, "y1": 150, "x2": 550, "y2": 190}
    assert review(client, image, action="missed", box=outside).status_code == 409


def test_board_result_follows_qc(client, fixed_rules, request):
    fixed_rules.answers.update(decide_image=Verdict.FAIL, decide_board=Verdict.FAIL)
    board = request.getfixturevalue("board")
    image = request.getfixturevalue("image")
    assert board["machine_verdict"] == board["final_verdict"] == "FAIL"

    fixed_rules.answers.update(decide_after_qc=Verdict.PASS, decide_board=Verdict.PASS)
    review(client, image, action="false_alarm", detection_id=image["boxes"][0]["id"])
    actions, missed, done = fixed_rules.calls["decide_after_qc"][0]
    assert actions[0] == BoxAction.FALSE_ALARM and (missed, done) == (0, False)
    assert client.get(f"/api/boards/{board['id']}").json()["final_verdict"] == "PASS"


def test_queue_moves_board_from_waiting_to_reviewed(client, broken_rules, board, image):
    def serials(show):
        return [b["serial"] for b in client.get("/api/boards", params={"show": show}).json()]

    assert serials("waiting") == [board["serial"]]
    for other in board["images"]:
        detail = client.get(f"/api/images/{other['id']}").json()
        for box in detail["boxes"]:
            review(client, detail, action="confirmed", detection_id=box["id"])
        if detail["boxes"]:
            review(client, detail, action="image_done")
    assert serials("waiting") == [] and serials("reviewed") == [board["serial"]]
