import pytest

from aoi.data.dataset import Box
from aoi.evaluation import comparison, metrics

OPEN, SHORT = Box(0, 0, 9, 9, 1), Box(20, 20, 29, 29, 2)


@pytest.fixture
def calls(monkeypatch):
    """Thay hàm của Quyền bằng hàm giả trả số cố định, để test riêng phần cộng dồn và lọc loại."""
    seen = []

    def fake_count(labels, found):
        seen.append((labels, found))
        return 1, 2, 3

    monkeypatch.setattr(metrics, "count_matches", fake_count)
    monkeypatch.setattr(metrics, "precision_recall", lambda tp, fp, fn: (0.25, 0.75))
    return seen


def test_score_adds_up_all_images(calls):
    assert comparison.score([([OPEN], []), ([], [OPEN])]) == comparison.Score(2, 4, 6, 0.25, 0.75)


def test_score_by_class_filters_boxes(calls):
    comparison.score_by_class([([OPEN, SHORT], [OPEN, SHORT])], same_class=True)
    assert calls[0] == ([OPEN], [OPEN]) and calls[1] == ([SHORT], [SHORT])


def test_score_by_class_without_known_class(calls):
    unknown = Box(0, 0, 9, 9)
    comparison.score_by_class([([OPEN, SHORT], [unknown])], same_class=False)
    assert calls[0] == ([OPEN], [unknown]) and calls[1] == ([SHORT], [unknown])
