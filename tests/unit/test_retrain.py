import json
import shutil

import pytest

from aoi.data.dataset import Box, load_split
from aoi.data.split import board_group, load_train_val
from aoi.training.retrain import LabeledImage, LeakError, build_round


def convert(line, width, height):
    return f"{line} trên {width}x{height}"  # hàm giả, không phải lời giải của bài tự viết 1


DEFECT = Box(1, 2, 30, 40, 5)


@pytest.fixture
def parts(tiny_deeppcb):
    train, val = load_train_val(tiny_deeppcb)
    production = [s for s in val if board_group(s) == "group77000"]
    return train, production, [s for s in val if s not in production], load_split(tiny_deeppcb, "test")


def from_qc(sample, name="MB-1_0-0", boxes=(DEFECT,)):
    return LabeledImage(name, sample.test_path, sample.name, tuple(boxes))


def test_adds_qc_images_with_corrected_labels(parts, tmp_path):
    train, production, val, test = parts
    summary = build_round(tmp_path / "r", train, [from_qc(production[0])], val, test, convert)
    assert (summary.base_images, summary.added_images, summary.val_images) == (3, 1, 3)
    assert (tmp_path / "r/labels/train/MB-1_0-0.txt").read_text() == "1 2 30 40 5 trên 200x200\n"
    assert len(list((tmp_path / "r/images/train").iterdir())) == 4
    assert json.loads((tmp_path / "r/manifest.json").read_text())["added"][0]["source"] == production[0].name


def test_good_image_becomes_empty_label(parts, tmp_path):
    train, production, val, test = parts
    build_round(tmp_path / "r", train, [from_qc(production[0], boxes=())], val, test, convert)
    assert (tmp_path / "r/labels/train/MB-1_0-0.txt").read_text() == ""


@pytest.mark.parametrize("held_out", [2, 3])  # nhóm để so model, và tập test
def test_refuses_held_out_image_by_name(parts, tmp_path, held_out):
    train, _, val, test = parts
    with pytest.raises(LeakError):
        build_round(tmp_path / "r", train, [from_qc(parts[held_out][0])], val, test, convert)
    assert not (tmp_path / "r").exists()


def test_refuses_held_out_image_even_when_renamed(parts, tmp_path):
    train, _, val, test = parts
    copy = tmp_path / "ten-khac.jpg"
    shutil.copyfile(test[1].test_path, copy)
    with pytest.raises(LeakError):
        build_round(tmp_path / "r", train, [LabeledImage("x", copy, "ten-khac", ())], val, test, convert)


def test_same_picture_on_two_boards_keeps_latest_review(parts, tmp_path):
    train, production, val, test = parts
    added = [from_qc(production[0], "cu", ()), from_qc(production[0], "moi")]
    summary = build_round(tmp_path / "r", train, added, val, test, convert)
    assert (summary.added_images, summary.duplicate_images) == (1, 1)
    assert (tmp_path / "r/labels/train/moi.txt").exists() and not (tmp_path / "r/labels/train/cu.txt").exists()


def test_hidden_class_is_removed_everywhere(parts, tmp_path):
    train, _, val, test = parts
    assert build_round(tmp_path / "r", train, [], val, test, convert, hidden_class=1).boxes == 0
    assert {f.read_text() for f in (tmp_path / "r/labels").rglob("*.txt")} == {""}


def test_never_overwrites_an_old_round(parts, tmp_path):
    train, _, val, test = parts
    build_round(tmp_path / "r", train, [], val, test, convert)
    with pytest.raises(FileExistsError):
        build_round(tmp_path / "r", train, [], val, test, convert)
