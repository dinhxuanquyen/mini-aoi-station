import numpy as np
import pytest

from aoi.inspection.template_compare import CompareConfig, find_defects, find_shift
from aoi.simulation.good_board import make_good_board


@pytest.fixture
def template():
    image = np.full((200, 200), 255, np.uint8)
    image[:, 90:110] = 0  # một đường mạch dọc, màu đen
    image[30:50, 20:60] = 0  # một ô hàn, để dò được độ lệch theo cả hai chiều
    return image


def test_same_image_has_no_defect(template):
    assert find_defects(template, template) == []


def test_finds_broken_track(template):
    test = template.copy()
    test[100:110, 90:110] = 255  # đứt mạch
    [box] = find_defects(test, template)
    assert box.x1 <= 90 and box.x2 >= 110
    assert box.y1 <= 100 and box.y2 >= 110


def test_ignores_one_pixel_edge_noise(template):
    test = template.copy()
    test[50:80, 110] = 0  # mép dày thêm 1 pixel
    assert find_defects(test, template) == []


def test_box_stays_inside_image(template):
    test = template.copy()
    test[0:10, 0:10] = 0
    [box] = find_defects(test, template)
    assert box.x1 == 0 and box.y1 == 0


def test_rejects_different_sizes(template):
    with pytest.raises(ValueError):
        find_defects(template[:100], template)


def moved(image, dx, dy):
    """Dịch ảnh dx pixel sang phải, dy pixel xuống dưới. Dùng np.roll nên chỉ hợp với ảnh mép trơn."""
    return np.roll(image, (dy, dx), axis=(0, 1))


@pytest.mark.parametrize(("dx", "dy"), [(0, 0), (3, 0), (-2, 4), (1, -3)])
def test_find_shift(template, dx, dy):
    assert find_shift(moved(template, dx, dy), template, 4) == (dx, dy)


def test_shifted_board_needs_alignment(template):
    test = moved(template, 4, 0)
    assert find_defects(test, template) == []
    assert find_defects(test, template, CompareConfig(max_shift=0)) != []


def test_finds_defect_on_shifted_board(template):
    test = template.copy()
    test[100:110, 90:110] = 255
    [box] = find_defects(moved(test, 3, 2), template)
    assert box.x1 <= 93 and box.x2 >= 113
    assert box.y1 <= 102 and box.y2 >= 112


def test_simulated_good_board_differs_from_template_but_passes(template):
    good = make_good_board(template, np.random.default_rng(1))
    assert np.count_nonzero(good != template) > 0
    assert find_defects(good, template) == []
