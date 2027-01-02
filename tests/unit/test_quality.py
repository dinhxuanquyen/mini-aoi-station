import cv2
import numpy as np
import pytest

from aoi.data.dataset import read_image, write_image
from aoi.data.quality import (
    ImageFile,
    QualityLimits,
    check_image,
    check_images,
    find_overlap,
    images_in,
    measure_sharpness,
)
from aoi.simulation.incidents import Incident, apply_to_image

LIMITS = QualityLimits(min_brightness={"pcb1": 75, "pcb4": 20})


@pytest.fixture
def photo(tiny_visa):
    return read_image(next(i for i in tiny_visa.labeled("train") if i.is_good).path)


def problems(image, board="pcb1"):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return check_image("a", gray, LIMITS, board).problems


def test_sharp_bright_photo_passes(photo):
    assert problems(photo + np.uint8(40)) == ()


def test_blurred_photo_is_found(photo):
    assert problems(cv2.GaussianBlur(photo + np.uint8(40), (0, 0), 2)) == ("blurry",)


def test_light_fading_in_one_corner_is_found_but_not_called_blurry(photo):
    light = np.clip(photo.astype(int) + 40, 0, 255).astype(np.uint8)
    dark = apply_to_image(light, Incident("x", "dark", level=0.8), np.random.default_rng(0))
    assert problems(light) == () and problems(dark) == ("dark",)


def test_brightness_limit_depends_on_the_board_type(photo):
    assert problems(photo, "pcb1") == ("dark",) and problems(photo, "pcb4") == ()
    assert problems(photo, None) == ()  # không biết loại mạch thì dùng mức thấp nhất


@pytest.mark.parametrize("level", [0, 255])
def test_blank_image_is_reported(level):
    image = np.full((100, 100, 3), level, np.uint8)
    assert measure_sharpness(image[:, :, 0]) is None
    assert problems(image) == ("blank",)


@pytest.fixture
def save(tmp_path):
    def write(name, image):
        write_image(tmp_path / name, image)
        return ImageFile(name, tmp_path / name)

    return write


def other_board(seed):
    image = np.random.default_rng(seed).integers(0, 255, (90, 120, 3), dtype=np.uint8)
    return cv2.resize(image, (480, 360), interpolation=cv2.INTER_NEAREST)


def test_copy_and_reencoded_copy_are_found(save, tmp_path, photo):
    first = save("a.png", photo)
    (tmp_path / "b.png").write_bytes(first.path.read_bytes())
    images = [
        first,
        ImageFile("b.png", tmp_path / "b.png"),
        save("c.jpg", (photo * 0.8).astype(np.uint8)),
        save("d.png", other_board(5)),
    ]
    pairs = {(p.first, p.second): p.exact for p in check_images(images).pairs}
    assert pairs == {("a.png", "b.png"): True, ("a.png", "c.jpg"): False, ("b.png", "c.jpg"): False}


def test_identical_blank_images_are_exact_copies(save):
    white = np.full((64, 64, 3), 255, np.uint8)
    (pair,) = check_images([save("a.png", white), save("b.png", white)]).pairs
    assert pair.exact


@pytest.mark.parametrize("content", [b"", b"khong phai anh"])
def test_unreadable_file_does_not_stop_the_check(save, tmp_path, photo, content):
    (tmp_path / "hong.jpg").write_bytes(content)
    report = check_images([ImageFile("hong.jpg", tmp_path / "hong.jpg"), save("b.png", photo)])
    assert [i.name for i in report.images] == ["hong.jpg", "b.png"]
    assert report.images[0].problems == ("broken",) and "broken" not in report.images[1].problems


def test_half_copied_jpeg_is_broken(save, photo):
    image = save("cut.jpg", photo)
    image.path.write_bytes(image.path.read_bytes()[:-3000])
    assert check_images([image]).images[0].problems == ("broken",)


def test_overlap_only_lists_pairs_across_the_two_sets(save):
    train = [save("t1.png", other_board(1)), save("t2.png", other_board(1)), save("t3.png", other_board(2))]
    val = [save("v1.png", other_board(2)), save("v2.png", other_board(3))]
    assert [(p.first, p.second) for p in find_overlap(train, val)] == [("t3.png", "v1.png")]


def test_empty_list():
    assert check_images([]).images == []
    assert find_overlap([], []) == []


def test_board_type_comes_from_the_folder_name(save, photo, tmp_path):
    save("pcb1/a.jpg", photo)
    save("b.jpg", photo)
    assert [(i.name, i.board) for i in images_in(tmp_path)] == [("b.jpg", None), ("pcb1/a.jpg", "pcb1")]
