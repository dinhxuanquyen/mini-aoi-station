import numpy as np
import pytest

from aoi.data.dataset import Box, Sample, write_image
from aoi.training.yolo_export import add_clean_images, export_split, read_yolo_labels, write_data_yaml, wrong_labels

FULL_IMAGE = "2 0.500000 0.500000 1.000000 1.000000"


@pytest.fixture
def sample(tmp_path):
    image, label = tmp_path / "goc" / "a_test.jpg", tmp_path / "goc" / "a.txt"
    write_image(image, np.zeros((480, 640), np.uint8))
    label.write_text("0 0 640 480 3\n\n", encoding="utf-8")
    return Sample("a", image, image, label)


def test_export_puts_image_and_label_side_by_side(sample, tmp_path):
    calls = []

    def convert(line, width, height):
        calls.append((line, width, height))
        return FULL_IMAGE

    assert export_split([sample], tmp_path / "yolo", "train", convert) == 1
    assert calls == [("0 0 640 480 3", 640, 480)]
    assert (tmp_path / "yolo/images/train/a.jpg").exists()
    assert (tmp_path / "yolo/labels/train/a.txt").read_text(encoding="utf-8") == FULL_IMAGE + "\n"


def test_export_removes_old_files(sample, tmp_path):
    export_split([sample], tmp_path, "val", lambda *_: FULL_IMAGE)
    export_split([], tmp_path, "val", lambda *_: FULL_IMAGE)
    assert list((tmp_path / "images/val").iterdir()) == []


@pytest.mark.parametrize(
    ("converted", "wrong"),
    [
        (FULL_IMAGE, []),
        ("3 0.500000 0.500000 1.000000 1.000000", ["a"]),  # quên trừ 1 ở mã loại
        ("2 0.500000 0.500000 0.750000 1.333333", ["a"]),  # chia nhầm chiều rộng với chiều cao
    ],
)
def test_wrong_labels_are_reported(sample, tmp_path, converted, wrong):
    export_split([sample], tmp_path, "train", lambda *_: converted)
    assert wrong_labels([sample], tmp_path, "train") == wrong


def test_read_yolo_labels(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("0 0.500000 0.750000 0.500000 0.500000\n", encoding="utf-8")
    assert read_yolo_labels(path, 640, 640) == [Box(160, 320, 480, 640, 1)]


def test_data_yaml_keeps_class_order(tmp_path):
    text = write_data_yaml(tmp_path).read_text(encoding="utf-8")
    assert "  0: open\n" in text and "  5: pin-hole\n" in text


def test_export_can_replace_the_image(sample, tmp_path):
    export_split([sample], tmp_path, "train", lambda *_: FULL_IMAGE, lambda _: np.full((480, 640, 3), 7, np.uint8))
    assert [p.name for p in (tmp_path / "images/train").iterdir()] == ["a.png"]


def test_clean_images_have_empty_labels(sample, tmp_path):
    export_split([sample], tmp_path, "train", lambda *_: FULL_IMAGE)
    assert add_clean_images([sample], tmp_path, "train") == 1
    assert (tmp_path / "images/train/a_clean.jpg").exists()
    assert (tmp_path / "labels/train/a_clean.txt").read_text(encoding="utf-8") == ""
    assert (tmp_path / "labels/train/a.txt").read_text(encoding="utf-8") == FULL_IMAGE + "\n"
