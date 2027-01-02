import pytest

from app.api import labeling

BOX = {"x1": 10, "y1": 20, "x2": 40, "y2": 60, "class_id": 2}
NAME = "pcb1_bad_000"
URL = f"/api/labeling/images/{NAME}"


@pytest.fixture(autouse=True)
def forget_old_stores():
    labeling.open_store.cache_clear()


def test_new_image_does_not_reveal_original_labels(client):
    listed = client.get("/api/labeling/images").json()
    assert {"name": NAME, "status": "new", "box_count": 0} in listed and len(listed) == 2
    body = client.get(URL).json()
    assert (body["boxes"], body["width"], body["height"]) == ([], 480, 360)


def test_saved_labels_survive_reload(client):
    saved = client.put(URL, json={"boxes": [BOX], "approved": True})
    assert saved.status_code == 200
    body = client.get(URL).json()
    assert body["boxes"] == [BOX] and body["status"] == "approved"


def test_editing_after_approval_goes_back_to_draft(client):
    client.put(URL, json={"boxes": [BOX], "approved": True})
    assert client.put(URL, json={"boxes": []}).json()["status"] == "draft"


@pytest.mark.parametrize("change", [{"class_id": 0}, {"class_id": 7}, {"x2": 481}, {"x1": -1}, {"x2": 11}, {"x1": 50}])
def test_bad_box_is_rejected_and_old_labels_kept(client, change):
    client.put(URL, json={"boxes": [BOX]})
    assert client.put(URL, json={"boxes": [BOX | change]}).status_code == 422
    assert client.get(URL).json()["boxes"] == [BOX]


def test_unknown_image(client):
    assert client.get("/api/labeling/images/khong-co").status_code == 404
    assert client.get("/api/labeling/images/..%2F..%2F.env/photo.jpg").status_code == 404
    assert client.get(f"{URL}/photo.jpg").headers["content-type"] == "image/jpeg"


def test_classes_have_three_languages(client):
    classes = client.get("/api/labeling/classes").json()
    assert [c["id"] for c in classes] == [1, 2, 3, 4, 5, 6]
    assert classes[0]["vi"] == "thiếu linh kiện" and classes[0]["zh"] == "漏件"


def test_good_board_is_turned_to_match_the_photo(client):
    assert client.get(f"{URL}/reference.jpg").headers["content-type"] == "image/jpeg"
