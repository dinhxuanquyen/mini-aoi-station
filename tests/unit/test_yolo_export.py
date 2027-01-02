import numpy as np
import pytest

from aoi.data.dataset import Box, LabeledImage, write_image
from aoi.training.yolo_export import export_split, pick_training, read_yolo_labels, write_data_yaml, wrong_labels


@pytest.fixture
def image(tmp_path):
    path = tmp_path / "goc" / "000.JPG"
    write_image(path, np.zeros((480, 640, 3), np.uint8))
    return LabeledImage("a", path, "pcb1", (Box(0, 0, 640, 480, 3), Box(160, 120, 320, 240, 1)))


def test_export_puts_image_and_label_side_by_side(image, tmp_path):
    assert export_split([image], tmp_path / "yolo", "train") == 2
    assert (tmp_path / "yolo/images/train/a.jpg").exists()
    assert (tmp_path / "yolo/labels/train/a.txt").read_text(encoding="utf-8").splitlines() == [
        "2 0.500000 0.500000 1.000000 1.000000",
        "0 0.375000 0.375000 0.250000 0.250000",
    ]
    assert wrong_labels([image], tmp_path / "yolo", "train") == []


def test_export_removes_old_files(image, tmp_path):
    export_split([image], tmp_path, "val")
    export_split([], tmp_path, "val")
    assert list((tmp_path / "images/val").iterdir()) == []


def test_good_photo_and_hidden_class_give_empty_labels(image, tmp_path):
    good = LabeledImage("tot", image.path, "pcb1")
    assert export_split([image, good], tmp_path, "train", hidden_class=3) == 1
    assert (tmp_path / "labels/train/tot.txt").read_text(encoding="utf-8") == ""


@pytest.mark.parametrize(
    "damaged",
    [
        "3 0.500000 0.500000 1.000000 1.000000",  # sai loại
        "2 0.500000 0.500000 0.750000 1.333333",  # chia nhầm chiều rộng với chiều cao
        "",
    ],
)
def test_wrong_labels_are_reported(image, tmp_path, damaged):
    export_split([image], tmp_path, "train")
    (tmp_path / "labels/train/a.txt").write_text(damaged, encoding="utf-8")
    assert wrong_labels([image], tmp_path, "train") == ["a"]


def test_read_yolo_labels(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("0 0.500000 0.750000 0.500000 0.500000\n", encoding="utf-8")
    assert read_yolo_labels(path, 640, 640) == [Box(160, 320, 480, 640, 1)]


def test_data_yaml_keeps_class_order(tmp_path):
    text = write_data_yaml(tmp_path).read_text(encoding="utf-8")
    assert "  0: missing\n" in text and "  5: damage\n" in text


def test_training_keeps_every_defect_photo_and_some_good_ones(image):
    good = [LabeledImage(f"{board}_{i}", image.path, board) for board in ("pcb1", "pcb2") for i in range(10)]
    chosen = pick_training([image, *good], good_per_board=3, seed=1)
    assert chosen[0] == image and len(chosen) == 7
    assert [sum(i.board == b for i in chosen[1:]) for b in ("pcb1", "pcb2")] == [3, 3]
    assert pick_training([image, *good], 3, 1) == chosen
