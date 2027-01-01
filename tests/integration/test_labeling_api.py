import numpy as np
import pytest

pytest.importorskip("fastapi")
from fastapi import FastAPI
from fastapi.testclient import TestClient

from aoi.data.dataset import Sample, write_image
from aoi.data.labeling import LabelStore
from app.api.labeling import get_store, router

BOX = {"x1": 10, "y1": 20, "x2": 40, "y2": 60, "class_id": 2}


@pytest.fixture
def client(tmp_path):
    image, label = tmp_path / "a_test.jpg", tmp_path / "a.txt"
    write_image(image, np.zeros((100, 200), np.uint8))
    label.write_text("1 2 30 40 5\n", encoding="utf-8")
    app = FastAPI()
    app.include_router(router)
    store = LabelStore([Sample("a", image, image, label)], tmp_path / "nhan")
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app)


def test_new_image_does_not_reveal_original_labels(client):
    assert client.get("/api/labeling/images").json() == [{"name": "a", "status": "new", "box_count": 0}]
    body = client.get("/api/labeling/images/a").json()
    assert (body["boxes"], body["width"], body["height"]) == ([], 200, 100)


def test_saved_labels_survive_reload(client):
    saved = client.put("/api/labeling/images/a", json={"boxes": [BOX], "approved": True})
    assert saved.status_code == 200
    body = client.get("/api/labeling/images/a").json()
    assert body["boxes"] == [BOX] and body["status"] == "approved"


def test_editing_after_approval_goes_back_to_draft(client):
    client.put("/api/labeling/images/a", json={"boxes": [BOX], "approved": True})
    assert client.put("/api/labeling/images/a", json={"boxes": []}).json()["status"] == "draft"


@pytest.mark.parametrize("change", [{"class_id": 0}, {"class_id": 7}, {"x2": 201}, {"x1": -1}, {"x2": 11}, {"x1": 50}])
def test_bad_box_is_rejected_and_old_labels_kept(client, change):
    client.put("/api/labeling/images/a", json={"boxes": [BOX]})
    assert client.put("/api/labeling/images/a", json={"boxes": [BOX | change]}).status_code == 422
    assert client.get("/api/labeling/images/a").json()["boxes"] == [BOX]


def test_unknown_image(client):
    assert client.get("/api/labeling/images/khong-co").status_code == 404
    assert client.get("/api/labeling/images/..%2F..%2F.env/test.jpg").status_code == 404
    assert client.get("/api/labeling/images/a/test.jpg").headers["content-type"] == "image/jpeg"


def test_classes_have_three_languages(client):
    classes = client.get("/api/labeling/classes").json()
    assert [c["id"] for c in classes] == [1, 2, 3, 4, 5, 6]
    assert classes[0]["vi"] == "đứt mạch" and classes[0]["zh"] == "开路"
