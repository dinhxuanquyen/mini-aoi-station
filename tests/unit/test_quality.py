import cv2
import numpy as np
import pytest

from aoi.data.dataset import write_image
from aoi.data.quality import QualityLimits as Limits
from aoi.data.quality import check_image, check_images, find_overlap, measure_sharpness
from aoi.simulation.incidents import Incident, apply_to_image


def board(seed=0, tracks=6):
    """Nền trắng, vài đường đồng đen ở chỗ ngẫu nhiên."""
    rng = np.random.default_rng(seed)
    image = np.full((320, 320), 255, np.uint8)
    for x, y in rng.integers(0, 290, (tracks, 2)):
        image[:, x : x + 12] = 0
        image[y : y + 12, :] = 0
    return image


def blur(image, sigma=2.0):
    return cv2.GaussianBlur(image, (0, 0), sigma)


def problems(image):
    return check_image("a", image, Limits()).problems


@pytest.mark.parametrize("tracks", [1, 6, 14])
def test_sharp_bright_board_passes_whether_sparse_or_dense(tracks):
    assert problems(board(tracks=tracks)) == ()


@pytest.mark.parametrize("tracks", [1, 6, 14])
def test_blurred_board_is_found(tracks):
    assert problems(blur(board(tracks=tracks))) == ("blurry",)


def test_darker_image_is_not_called_blurry():
    assert problems((board() * 0.5).astype(np.uint8)) == ("dark",)


def test_light_fading_in_one_corner_is_found():
    dark = apply_to_image(board(), Incident("x", "dark", level=0.55), np.random.default_rng(0))
    assert problems(dark) == ("dark",)


@pytest.mark.parametrize("level", [0, 255])
def test_blank_image_is_reported(level):
    image = np.full((100, 100), level, np.uint8)
    assert measure_sharpness(image) is None
    assert problems(image) == ("blank",)


@pytest.fixture
def save(tmp_path):
    def write(name, image):
        write_image(tmp_path / name, image)
        return name, tmp_path / name

    return write


def test_copy_and_reencoded_copy_are_found(save, tmp_path):
    first = save("a.png", board())
    (tmp_path / "b.png").write_bytes(first[1].read_bytes())
    images = [
        first,
        ("b.png", tmp_path / "b.png"),
        save("c.jpg", (board() * 0.8).astype(np.uint8)),
        save("d.png", board(5)),
    ]
    pairs = {(p.first, p.second): p.exact for p in check_images(images).pairs}
    assert pairs == {("a.png", "b.png"): True, ("a.png", "c.jpg"): False, ("b.png", "c.jpg"): False}


def test_identical_blank_images_are_exact_copies(save):
    white = np.full((64, 64), 255, np.uint8)
    (pair,) = check_images([save("a.png", white), save("b.png", white)]).pairs
    assert pair.exact


@pytest.mark.parametrize("content", [b"", b"khong phai anh"])
def test_unreadable_file_does_not_stop_the_check(save, tmp_path, content):
    (tmp_path / "hong.jpg").write_bytes(content)
    report = check_images([("hong.jpg", tmp_path / "hong.jpg"), save("b.png", board())])
    assert [(i.name, i.problems) for i in report.images] == [("hong.jpg", ("broken",)), ("b.png", ())]


def test_half_copied_jpeg_is_broken(save):
    name, path = save("cut.jpg", board())
    path.write_bytes(path.read_bytes()[:-3000])
    assert check_images([(name, path)]).images[0].problems == ("broken",)


def test_overlap_only_lists_pairs_across_the_two_sets(save):
    train = [save("t1.png", board(1)), save("t2.png", board(1)), save("t3.png", board(2))]
    val = [save("v1.png", board(2)), save("v2.png", board(3))]
    assert [(p.first, p.second) for p in find_overlap(train, val)] == [("t3.png", "v1.png")]


def test_empty_list():
    assert check_images([]).images == []
    assert find_overlap([], []) == []


def test_almost_empty_image_with_one_speck_is_not_blurry():
    image = np.full((640, 640), 255, np.uint8)
    cv2.circle(image, (200, 300), 8, 0, -1)
    assert problems(image) == ()
    assert problems(blur(image)) == ("blurry",)
