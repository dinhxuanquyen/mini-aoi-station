import pytest

from aoi.data.dataset import Box
from aoi.inspection.decision import BoxAction, Thresholds, Verdict, decide_after_qc, decide_board, decide_image
from aoi.inspection.finding import Finding

PASS, FAIL, REVIEW = Verdict.PASS, Verdict.FAIL, Verdict.REVIEW
OK, NG = BoxAction.FALSE_ALARM, BoxAction.CONFIRMED
LIMITS = Thresholds(review_from=0.3, fail_from=0.7)


def findings(*confidences):
    return [Finding(Box(0, 0, 10, 10, 1), c) for c in confidences]


@pytest.mark.parametrize(
    ("confidences", "expected"),
    [
        ([], PASS),
        ([0.1], PASS),
        ([0.5], REVIEW),
        ([0.9], FAIL),
        ([0.9, 0.5], FAIL),
        ([0.5, 0.9], FAIL),  # thứ tự khung không được làm đổi kết quả
        ([0.1, 0.5, 0.1], REVIEW),
        ([0.3], REVIEW),  # đúng bằng ngưỡng
        ([0.7], FAIL),
        ([0.299], PASS),
        ([0.699], REVIEW),
    ],
)
def test_image(confidences, expected):
    assert decide_image(findings(*confidences), LIMITS) == expected


def test_image_uses_given_thresholds():
    assert decide_image(findings(0.5), Thresholds(0.6, 0.8)) == PASS
    assert decide_image(findings(0.5), Thresholds(0.2, 0.4)) == FAIL


def test_box_without_confidence_never_passes():
    assert decide_image(findings(None), LIMITS) in (FAIL, REVIEW)
    assert decide_image(findings(0.1, None), LIMITS) in (FAIL, REVIEW)


@pytest.mark.parametrize(
    ("images", "expected_images", "expected"),
    [
        ([PASS, PASS, PASS], 3, PASS),
        ([PASS, FAIL, PASS], 3, FAIL),
        ([PASS, REVIEW, PASS], 3, REVIEW),
        ([REVIEW, FAIL, PASS], 3, FAIL),
        ([PASS, PASS], 3, REVIEW),  # thiếu ảnh
        ([], 3, REVIEW),
        ([], 0, REVIEW),  # không có gì để xem thì không được nói là tốt
    ],
)
def test_board(images, expected_images, expected):
    assert decide_board(images, expected_images) == expected


def test_board_with_defect_and_missing_image_never_passes():
    assert decide_board([PASS, FAIL], 3) in (FAIL, REVIEW)


@pytest.mark.parametrize(
    ("box_actions", "missed", "done", "expected"),
    [
        ([OK, OK], 0, True, PASS),
        ([], 0, True, PASS),
        ([OK, NG], 0, True, FAIL),
        ([NG, None], 0, False, FAIL),
        ([], 1, True, FAIL),
        ([OK], 1, True, FAIL),
        ([OK, OK], 0, False, REVIEW),
        ([OK, None], 0, False, REVIEW),
        ([OK, None], 0, True, REVIEW),  # bấm xong nhưng vẫn còn khung chưa xem
        ([], 0, False, REVIEW),
    ],
)
def test_after_qc(box_actions, missed, done, expected):
    assert decide_after_qc(box_actions, missed, done) == expected
