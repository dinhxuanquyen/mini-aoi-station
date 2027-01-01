from aoi.data.dataset import Box
from aoi.evaluation.error_review import EXTRA, MISSED, WRONG_CLASS, Mistake, find_mistakes, worst_images
from aoi.inspection.yolo_detector import Detection

OPEN = Box(0, 0, 10, 10, 1)


def test_correct_detection_is_not_a_mistake():
    assert find_mistakes([OPEN], [Detection(Box(1, 1, 11, 11, 1), 0.9)]) == []


def test_missed_and_extra():
    far = Detection(Box(50, 50, 60, 60, 2), 0.4)
    assert find_mistakes([OPEN], [far]) == [Mistake(MISSED, OPEN, 1), Mistake(EXTRA, far.box, None, far)]


def test_wrong_class_reports_most_confident_guess():
    weak, strong = Detection(Box(0, 0, 9, 9, 3), 0.3), Detection(Box(0, 0, 9, 9, 4), 0.8)
    assert find_mistakes([OPEN], [weak, strong]) == [Mistake(WRONG_CLASS, OPEN, 1, strong)]


def test_any_touching_box_with_right_class_is_enough():
    guesses = [Detection(Box(0, 0, 9, 9, 3), 0.9), Detection(Box(0, 0, 9, 9, 1), 0.3)]
    assert find_mistakes([OPEN], guesses) == []


def test_worst_images_skips_clean_ones():
    m = Mistake(MISSED, OPEN, 1)
    assert worst_images({"b": [m], "a": [m], "c": [m, m], "sach": []}, 20) == ["c", "a", "b"]
    assert worst_images({"b": [m], "a": [m], "c": [m, m]}, 2) == ["c", "a"]
