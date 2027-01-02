import numpy as np
import pytest

from aoi.data.dataset import Box, LabeledImage, image_size, parse_label_line, read_image, write_image


def test_parse_reads_five_numbers():
    assert parse_label_line(" 10 20 30 40 3 \n") == Box(10, 20, 30, 40, 3)


@pytest.mark.parametrize("line", ["10 20 30 40", "10 20 30 40 0", "10 20 30 40 7", "30 20 10 40 1"])
def test_parse_rejects_bad_line(line):
    with pytest.raises(ValueError):
        parse_label_line(line)


def test_photo_with_only_ignored_defects_is_not_good(tmp_path):
    assert LabeledImage("a", tmp_path, "pcb1").is_good
    assert not LabeledImage("a", tmp_path, "pcb1", ignored=(Box(1, 1, 9, 9),)).is_good


def test_images_are_read_in_colour_from_a_folder_with_accents(tmp_path):
    path = tmp_path / "ảnh mạch" / "a.png"
    write_image(path, np.full((20, 30, 3), (200, 10, 50), np.uint8))
    assert read_image(path)[0, 0].tolist() == [200, 10, 50]
    assert image_size(path) == (30, 20)
    (tmp_path / "hong.jpg").write_bytes(b"khong phai anh")
    with pytest.raises(ValueError, match="Không đọc được"):
        read_image(tmp_path / "hong.jpg")
