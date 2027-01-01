import json
from dataclasses import replace

from aoi.data.coco import differences, read_coco, to_coco, write_coco
from aoi.data.dataset import Box, load_split
from aoi.data.labeling import LabelStore


def test_deeppcb_survives_the_round_trip(tiny_deeppcb, tmp_path):
    samples = load_split(tiny_deeppcb, "trainval")
    path = tmp_path / "coco" / "a.json"
    write_coco(to_coco(samples, tiny_deeppcb, "thử"), path)
    boxes = read_coco(path)
    assert len(boxes) == 10
    assert set(map(tuple, boxes.values())) == {(Box(88, 98, 112, 112, 1),)}
    assert differences(samples, tiny_deeppcb, path) == []


def test_boxes_are_stored_as_corner_width_height(tiny_deeppcb):
    data = to_coco(load_split(tiny_deeppcb, "test"), tiny_deeppcb, "thử")
    first = data["annotations"][0]
    assert first["bbox"] == [88, 98, 24, 14] and first["area"] == 24 * 14
    assert [c["id"] for c in data["categories"]] == [1, 2, 3, 4, 5, 6]
    assert [a["id"] for a in data["annotations"]] == [1, 2]
    assert data["images"][0]["file_name"] == "PCBData/group12000/12000/12000000_test.jpg"


def test_lost_boxes_and_lost_images_are_reported(tiny_deeppcb, tmp_path):
    samples = load_split(tiny_deeppcb, "test")
    path = tmp_path / "a.json"
    data = to_coco(samples, tiny_deeppcb, "thử")
    write_coco({**data, "annotations": data["annotations"][1:]}, path)
    assert differences(samples, tiny_deeppcb, path) == [samples[0].name]
    write_coco(to_coco(samples[:1], tiny_deeppcb, "thử"), path)
    assert differences(samples, tiny_deeppcb, path) == [samples[1].name]


def test_image_without_defects_stays_in_the_file(tiny_deeppcb, tmp_path):
    (tmp_path / "trong.txt").write_text("", encoding="utf-8")
    sample = replace(load_split(tiny_deeppcb, "test")[0], label_path=tmp_path / "trong.txt")
    path = tmp_path / "a.json"
    write_coco(to_coco([sample], tiny_deeppcb, "thử"), path)
    assert list(read_coco(path).values()) == [[]]
    assert differences([sample], tiny_deeppcb, path) == []
    assert json.loads(path.read_text(encoding="utf-8"))["annotations"] == []


def test_only_approved_hand_labels_are_exported(tiny_deeppcb, tmp_path):
    samples = load_split(tiny_deeppcb, "trainval")
    store = LabelStore(samples, tmp_path / "nhan")
    box = Box(10, 20, 40, 60, 3)
    store.save(samples[0].name, [box], approved=True)
    store.save(samples[1].name, [box], approved=False)
    (tmp_path / "ra").mkdir()
    (tmp_path / "ra" / "cu.txt").write_text("nhãn của lần xuất trước", encoding="utf-8")

    approved = store.approved_samples(tmp_path / "ra")
    assert [s.name for s in approved] == [samples[0].name]
    assert [p.name for p in (tmp_path / "ra").iterdir()] == [f"{samples[0].name}.txt"]
    path = tmp_path / "a.json"
    write_coco(to_coco(approved, tiny_deeppcb, "thử"), path)
    assert list(read_coco(path).values()) == [[box]]
