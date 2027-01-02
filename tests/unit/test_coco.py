import json
from dataclasses import replace

from aoi.data.coco import differences, read_coco, to_coco, write_coco
from aoi.data.dataset import Box
from aoi.data.labeling import LabelStore


def test_labels_survive_the_round_trip(tiny_visa, tmp_path):
    images = tiny_visa.labeled("train")
    path = tmp_path / "coco" / "a.json"
    write_coco(to_coco(images, tiny_visa.root, "thử"), path)
    boxes = read_coco(path)
    assert len(boxes) == 7 and sum(map(len, boxes.values())) == 2  # ảnh tốt vẫn có mặt, với danh sách rỗng
    assert differences(images, tiny_visa.root, path) == []


def test_boxes_are_stored_as_corner_width_height(tiny_visa):
    data = to_coco(tiny_visa.labeled("test"), tiny_visa.root, "thử")
    [only] = data["annotations"]
    assert only["bbox"] == [220, 170, 40, 40] and only["area"] == 1600 and only["category_id"] == 1
    assert [c["id"] for c in data["categories"]] == [1, 2, 3, 4, 5, 6]
    assert data["images"][0]["file_name"].startswith("pcb1/Data/Images/Anomaly/")


def test_lost_boxes_and_lost_images_are_reported(tiny_visa, tmp_path):
    images = tiny_visa.labeled("test")
    path = tmp_path / "a.json"
    write_coco({**to_coco(images, tiny_visa.root, "thử"), "annotations": []}, path)
    assert differences(images, tiny_visa.root, path) == [images[0].name]
    write_coco(to_coco(images[:1], tiny_visa.root, "thử"), path)
    assert differences(images, tiny_visa.root, path) == [i.name for i in images[1:]]


def test_only_approved_hand_labels_are_exported(tiny_visa, tmp_path):
    images = tiny_visa.labeled("train")
    store = LabelStore(images, tmp_path / "nhan")
    box = Box(10, 20, 40, 60, 3)
    store.save(images[0].name, [box], approved=True)
    store.save(images[1].name, [box], approved=False)
    assert store.approved() == [replace(images[0], boxes=(box,))]
    path = tmp_path / "a.json"
    write_coco(to_coco(store.approved(), tiny_visa.root, "thử"), path)
    assert list(read_coco(path).values()) == [[box]]
    assert len(json.loads(path.read_text(encoding="utf-8"))["images"]) == 1
