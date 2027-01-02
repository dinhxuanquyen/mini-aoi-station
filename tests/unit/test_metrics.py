import pytest

from aoi.data.dataset import Box
from aoi.evaluation.metrics import count_matches, iou, precision_recall

A = Box(0, 0, 10, 10)


@pytest.mark.parametrize(
    ("b", "expected"),
    [
        (A, 1.0),
        (Box(5, 0, 15, 10), 1 / 3),
        (Box(2, 2, 7, 7), 0.25),  # nằm gọn bên trong
        (Box(20, 0, 30, 10), 0.0),  # rời nhau theo chiều ngang
        (Box(20, 20, 30, 30), 0.0),  # rời nhau theo cả hai chiều
        (Box(10, 0, 20, 10), 0.0),  # chỉ chạm cạnh
    ],
)
def test_iou(b, expected):
    assert iou(A, b) == pytest.approx(expected)
    assert iou(b, A) == pytest.approx(expected)


def test_perfect_result():
    labels = [A, Box(50, 50, 60, 60)]
    assert count_matches(labels, list(reversed(labels))) == (2, 0, 0)


def test_empty_lists():
    assert count_matches([], []) == (0, 0, 0)
    assert count_matches([A], []) == (0, 0, 1)
    assert count_matches([], [A]) == (0, 1, 0)


def test_two_boxes_on_one_label():
    assert count_matches([A], [A, Box(1, 0, 11, 10)]) == (1, 1, 0)


def test_one_box_on_two_labels():
    labels = [Box(0, 0, 10, 10), Box(10, 0, 20, 10)]
    assert count_matches(labels, [Box(0, 0, 20, 10)]) == (1, 0, 1)


def test_iou_equal_to_threshold_is_not_a_match():
    assert count_matches([A], [Box(2, 2, 7, 7)], iou_threshold=0.25) == (0, 1, 1)
    assert count_matches([A], [Box(2, 2, 7, 7)], iou_threshold=0.24) == (1, 0, 0)


def test_class_is_ignored():
    assert count_matches([Box(0, 0, 10, 10, 3)], [A]) == (1, 0, 0)


@pytest.mark.parametrize(
    ("counts", "expected"),
    [((8, 2, 2), (0.8, 0.8)), ((3, 1, 6), (0.75, 1 / 3)), ((0, 0, 5), (0.0, 0.0)), ((0, 4, 0), (0.0, 0.0))],
)
def test_precision_recall(counts, expected):
    assert precision_recall(*counts) == pytest.approx(expected)
