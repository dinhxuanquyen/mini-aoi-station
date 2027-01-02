import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from aoi.inspection.alignment import AlignmentError, BoardAligner, load_board_specs, shrink_area
from aoi.inspection.golden_compare import (
    GoldenConfig,
    GoldenInspector,
    GoldenModel,
    choose_limit,
    excess,
    learn_range,
    suspicion,
)

AREA = (100, 100, 700, 500)
DEFECT = (400, 300, 440, 340)


def board_photo() -> np.ndarray:
    """Một mạch giả có nhiều chi tiết không lặp lại, để căn được."""
    rng = np.random.default_rng(1)
    image = np.full((600, 800, 3), 40, np.uint8)
    cv2.rectangle(image, (100, 100), (700, 500), (150, 80, 20), -1)
    for _ in range(150):
        x, y = int(rng.integers(110, 660)), int(rng.integers(110, 460))
        w, h = (int(v) for v in rng.integers(8, 36, 2))
        cv2.rectangle(image, (x, y), (x + w, y + h), tuple(int(c) for c in rng.integers(0, 255, 3)), -1)
    return image


def moved(image: np.ndarray, angle: float, dx: float, dy: float) -> np.ndarray:
    matrix = cv2.getRotationMatrix2D((400, 300), angle, 1)
    matrix[:, 2] += (dx, dy)
    return cv2.warpAffine(image, matrix, (800, 600), borderValue=(40, 40, 40))


def with_defect(image: np.ndarray) -> np.ndarray:
    image = image.copy()
    x1, y1, x2, y2 = DEFECT
    image[y1:y2, x1:x2] = (255, 255, 255)
    return image


@pytest.fixture(scope="module")
def inspector():
    reference = board_photo()
    aligner = BoardAligner(reference)
    good = [aligner.align(moved(reference, a, a, -a)).image for a in (-3, -1, 0, 2, 180, 182, 1, 181)]
    area = shrink_area(AREA)
    model = GoldenModel(*learn_range(good[:6], area), area, limit=0.0)
    limit = max(float(suspicion(g, model, GoldenConfig()).max()) for g in good[6:]) + 10
    return GoldenInspector(reference, GoldenModel(model.low, model.high, area, limit))


@pytest.mark.parametrize("angle", [0, 2.5, 180])
def test_good_board_has_no_boxes_at_any_angle(inspector, angle):
    assert inspector.find(moved(board_photo(), angle, 4, 6)) == []


def test_box_is_placed_on_the_original_photo(inspector):
    """Ảnh quay 180 độ: khung phải nằm đúng chỗ trên ảnh chụp, không phải trên ảnh đã căn."""
    found = inspector.find(moved(with_defect(board_photo()), 180, 0, 0))
    assert len(found) == 1
    x1, y1, x2, y2 = 800 - DEFECT[2], 600 - DEFECT[3], 800 - DEFECT[0], 600 - DEFECT[1]
    box, slack = found[0].box, GoldenConfig().padding + 8
    assert box.x1 == pytest.approx(x1, abs=slack) and box.x2 == pytest.approx(x2, abs=slack)
    assert box.y1 == pytest.approx(y1, abs=slack) and box.y2 == pytest.approx(y2, abs=slack)


def test_colour_seen_on_a_good_board_is_accepted(inspector):
    """Bảng tốt từng có chip màu khác thì lần sau gặp lại không báo."""
    model = inspector.model
    variant = inspector.aligner.align(with_defect(board_photo())).image
    low, high = learn_range([variant], model.area)
    wider = GoldenModel(np.minimum(low, model.low), np.maximum(high, model.high), model.area, model.limit)
    assert GoldenInspector(board_photo(), wider).find(with_defect(board_photo())) == []


@pytest.mark.parametrize("photo", [np.zeros((600, 800, 3), np.uint8), np.full((600, 800, 3), 255, np.uint8)])
def test_blank_photo_is_an_error_not_a_pass(inspector, photo):
    with pytest.raises(AlignmentError):
        inspector.find(photo)


def test_other_board_is_an_error_not_a_pass(inspector):
    noise = np.random.default_rng(7).integers(0, 255, (600, 800, 3), dtype=np.uint8)
    with pytest.raises(AlignmentError):
        inspector.find(noise)


def test_limit_lets_the_wanted_share_of_good_photos_through():
    scores = [float(v) for v in range(100)]
    limit = choose_limit(scores, 0.05)
    assert sum(s > limit for s in scores) == 5
    with pytest.raises(ValueError):
        choose_limit([], 0.05)


def test_model_survives_saving(inspector, tmp_path):
    inspector.model.save(tmp_path / "golden" / "pcb1.npz")
    loaded = GoldenModel.load(tmp_path / "golden" / "pcb1.npz")
    assert loaded.area == inspector.model.area and loaded.limit == inspector.model.limit
    assert np.array_equal(loaded.low, inspector.model.low)


def test_board_specs_cover_the_body():
    specs = load_board_specs(Path(__file__).parents[2] / "configs" / "assembly_boards.json")
    assert set(specs) == {"pcb1", "pcb2", "pcb3", "pcb4"}
    for spec in specs.values():
        assert spec.area[0] <= spec.body[0] and spec.area[1] <= spec.body[1]
        assert spec.area[2] >= spec.body[2] and spec.area[3] >= spec.body[3]


def test_specs_are_read_as_tuples(tmp_path):
    path = tmp_path / "boards.json"
    path.write_text(json.dumps({"x": {"reference": "a.jpg", "body": [1, 2, 3, 4], "area": [0, 0, 9, 9]}}))
    assert load_board_specs(path)["x"].area == (0, 0, 9, 9)


def test_excess_grows_with_the_distance_from_good_boards():
    assert [excess(peak, 10) for peak in (5, 10, 20, 40)] == [0, 0, 0.5, 0.75]
