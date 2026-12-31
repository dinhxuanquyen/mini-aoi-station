import numpy as np
import pytest

from aoi.inspection.template_compare import find_defects


@pytest.fixture
def template():
    image = np.full((200, 200), 255, np.uint8)
    image[:, 90:110] = 0  # một đường mạch dọc, màu đen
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
