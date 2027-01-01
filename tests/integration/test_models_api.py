import pytest

from aoi.data.dataset import Box
from aoi.evaluation import metrics
from aoi.inspection.finding import Finding
from app.db import retrain
from app.services import model_registry


class FakeYolo:
    """Model giả: luôn báo một khung ở góc, độ tin cậy 0.9."""

    needs_template = False

    def find(self, test, template):
        return [Finding(Box(0, 0, 20, 20, 2), 0.9), Finding(Box(50, 50, 80, 80, 3), 0.1)]


@pytest.fixture
def yolo(client, services, monkeypatch):
    services.settings.model_dir.mkdir()
    (services.settings.model_dir / "v1.pt").write_bytes(b"trong so gia")
    (services.settings.model_dir / "yolo26n.pt").write_bytes(b"ban goc tai ve")
    real = model_registry.build_inspector
    monkeypatch.setattr(model_registry, "build_inspector", lambda m, w=None: FakeYolo() if m == "b2" else real(m, w))
    return next(v["id"] for v in client.get("/api/models").json()["versions"] if v["name"] == "v1")


def step(client):
    response = client.post("/api/station/step")
    assert response.status_code == 200, response.text
    board = client.get(f"/api/boards/{response.json()['board_id']}").json()
    return board, client.get(f"/api/images/{board['images'][0]['id']}").json()


def activate(client, model_id, reason="đo thấy tốt hơn"):
    return client.post(f"/api/models/{model_id}/activate", json={"reason": reason})


def test_finds_trained_models_but_not_pretrained_ones(client, yolo):
    body = client.get("/api/models").json()
    assert [v["name"] for v in body["versions"]] == ["b1-so-mau", "v1"]
    assert body["versions"][1]["note"] == "Không có bản ghi của lần train này"


def test_model_needs_evidence_and_reason(client, yolo):
    assert activate(client, yolo).status_code == 409
    client.post(f"/api/models/{yolo}/evaluate")
    assert activate(client, yolo, "ok").status_code == 422
    assert activate(client, yolo).status_code == 204


def test_switching_and_rolling_back_keeps_old_results(client, yolo):
    _, before = step(client)
    client.post(f"/api/models/{yolo}/evaluate")
    activate(client, yolo)
    _, during = step(client)
    assert client.post("/api/models/rollback", json={"reason": "báo nhầm nhiều"}).status_code == 204
    _, after = step(client)
    assert [i["model"] for i in (before, during, after)] == ["b1-so-mau", "v1", "b1-so-mau"]
    assert client.get(f"/api/images/{during['id']}").json() == during
    assert len(during["boxes"]) == 1  # khung 0.1 nằm dưới ngưỡng nên không tính
    assert client.get("/api/models").json()["history"][0]["reason"] == "Quay về bản cũ: báo nhầm nhiều"


def test_rollback_without_history(client):
    assert client.post("/api/models/rollback", json={"reason": "thử xem sao"}).status_code == 409


def test_changed_weights_are_refused(client, services, yolo):
    (services.settings.model_dir / "v1.pt").write_bytes(b"file khac cung ten")
    response = client.post(f"/api/models/{yolo}/evaluate")
    assert response.status_code == 409 and "thay nội dung" in response.json()["detail"]


def test_evaluation_skips_production_group(client, yolo, monkeypatch):
    def not_written(*_):
        raise NotImplementedError

    monkeypatch.setattr(metrics, "count_matches", not_written)
    result = client.post("/api/models/1/evaluate").json()
    assert result["dataset"] == "val: group44000"
    assert (result["images"], result["labels"], result["untouched_labels"]) == (3, 3, 0)
    assert result["precision"] is None
    assert result["good_images_flagged"] == 0
    assert client.post(f"/api/models/{yolo}/evaluate").json()["good_images_flagged"] == 3


def test_wrong_images_need_complete_labels(client):
    board, _ = step(client)
    tile = next(i for i in board["images"] if i["box_count"])
    url = f"/api/images/{tile['id']}/reviews"
    boxes = client.get(f"/api/images/{tile['id']}").json()["boxes"]
    for box in boxes:
        client.post(url, json={"action": "false_alarm", "detection_id": box["id"]})
    shape = {"x1": 5, "y1": 5, "x2": 25, "y2": 25}
    missed = client.post(url, json={"action": "missed", "box": shape}).json()["missed"][0]
    assert client.get("/api/retrain/images").json() == []  # QC chưa xem xong

    client.post(url, json={"action": "image_done"})
    [row] = client.get("/api/retrain/images").json()
    assert (row["false_alarms"], row["missed"], row["ready"]) == (len(boxes), 1, False)

    client.delete(f"/api/reviews/{missed['id']}")
    client.post(url, json={"action": "missed", "box": shape, "class_id": 4})
    client.post(url, json={"action": "image_done"})
    assert client.get("/api/retrain/images").json()[0]["ready"]


def test_confirmed_boxes_become_training_labels(client, services):
    board, _ = step(client)
    tile = next(i for i in board["images"] if i["box_count"])
    url = f"/api/images/{tile['id']}/reviews"
    boxes = client.get(f"/api/images/{tile['id']}").json()["boxes"]
    for box in boxes:
        client.post(url, json={"action": "confirmed", "detection_id": box["id"]})
    client.post(url, json={"action": "missed", "box": {"x1": 5, "y1": 5, "x2": 25, "y2": 25}, "class_id": 4})
    client.post(url, json={"action": "image_done"})
    [row] = client.get("/api/retrain/images").json()
    assert (row["without_type"], row["ready"]) == (len(boxes), False)  # so mẫu không biết loại, QC chưa chọn

    for box in boxes:
        client.post(url, json={"action": "confirmed", "detection_id": box["id"], "class_id": 1})
    client.post(url, json={"action": "image_done"})
    assert client.get("/api/retrain/images").json()[0]["ready"]
    with services.database.connect() as db:
        labels = [tuple(b) for b in retrain.true_boxes(db, tile["id"])]
    assert sorted(b[4] for b in labels) == [1] * len(boxes) + [4]
    assert (5, 5, 25, 25, 4) in labels
