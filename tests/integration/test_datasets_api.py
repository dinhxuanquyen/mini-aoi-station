import pytest


@pytest.fixture
def lot(station_settings, tiny_visa):
    """Lô mới: một ảnh chép từ val, một file hỏng."""
    folder = station_settings.incoming_dir / "lo-01"
    folder.mkdir(parents=True)
    source = tiny_visa.labeled("compare")[1]
    (folder / "a.jpg").write_bytes(source.path.read_bytes())
    (folder / "b.jpg").write_bytes(b"khong phai anh")
    return folder


def test_overview_counts_every_part(client, lot):
    body = client.get("/api/datasets").json()
    assert [(p["name"], p["images"], p["good"], p["boxes"]) for p in body["parts"]] == [
        ("train", 7, 5, 2),
        ("val", 11, 8, 3),
        ("test", 3, 2, 1),
    ]
    assert body["parts"][1]["boards"] == {"pcb1": 11}
    assert body["lots"] == ["lo-01"]


def test_lot_reports_broken_file_and_leak_from_val(client, lot):
    body = client.get("/api/datasets/lo-01/quality").json()
    assert body["count"] == 2
    assert [(i["name"], i["problems"]) for i in body["flagged"]] == [("b.jpg", ["broken"])]
    assert ("a.jpg", "pcb1_good_0005", "val", True) in [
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
    assert len(response.json()["annotations"]) == 3
    assert "instances_val.json" in response.headers["content-disposition"]
