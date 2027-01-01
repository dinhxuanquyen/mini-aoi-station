import pytest

from aoi.data import yolo_format
from aoi.data.dataset import load_split


@pytest.fixture
def lot(station_settings, tiny_deeppcb):
    """Lô mới: một ảnh chép từ val, một file hỏng."""
    folder = station_settings.incoming_dir / "lo-01"
    folder.mkdir(parents=True)
    source = next(s for s in load_split(tiny_deeppcb, "trainval") if s.name == "44000000")
    (folder / "a.jpg").write_bytes(source.test_path.read_bytes())
    (folder / "b.jpg").write_bytes(b"khong phai anh")
    return folder


def test_overview_counts_every_part(client, lot):
    body = client.get("/api/datasets").json()
    assert [(p["name"], p["images"], p["boxes"]) for p in body["parts"]] == [
        ("train", 3, 3),
        ("val", 7, 7),
        ("test", 2, 2),
    ]
    assert body["parts"][1]["groups"] == ["group44000", "group77000"]
    assert body["lots"] == ["lo-01"]


def test_yolo_state_follows_the_exercise(client, monkeypatch):
    def empty(*_):
        raise NotImplementedError

    monkeypatch.setattr(yolo_format, "label_line_to_yolo", empty)
    assert client.get("/api/datasets").json()["yolo_ready"] is False


def test_lot_reports_broken_file_and_leak_from_val(client, lot):
    body = client.get("/api/datasets/lo-01/quality").json()
    assert body["count"] == 2
    assert [(i["name"], i["problems"]) for i in body["flagged"]] == [("b.jpg", ["broken"])]
    assert ("a.jpg", "44000000", "val", True) in [
        (p["first"], p["second"], p["with"], p["exact"]) for p in body["overlap"]
    ]


def test_new_file_in_lot_is_seen(client, lot):
    client.get("/api/datasets/lo-01/quality")
    (lot / "c.jpg").write_bytes(b"")
    assert client.get("/api/datasets/lo-01/quality").json()["count"] == 3


@pytest.mark.parametrize(
    "path", ["khong-co/quality", "..%2Fmodels/quality", "lo-01/images/..%2F..%2Fstation%2Fstation.db"]
)
def test_cannot_read_outside_known_images(client, lot, path):
    assert client.get(f"/api/datasets/{path}").status_code == 404


def test_picture_and_coco_download(client, lot):
    assert client.get("/api/datasets/lo-01/images/a.jpg").headers["content-type"] == "image/jpeg"
    response = client.get("/api/datasets/val/coco")
    assert len(response.json()["annotations"]) == 7
    assert "instances_val.json" in response.headers["content-disposition"]
