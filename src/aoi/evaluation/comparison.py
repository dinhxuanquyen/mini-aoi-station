"""Chấm B1 và B2 trên nhiều ảnh, dùng hàm Quyền viết trong metrics.py."""

from dataclasses import dataclass

from aoi.data.dataset import CLASS_NAMES, Box
from aoi.evaluation import metrics

ImageResult = tuple[list[Box], list[Box]]  # (nhãn, khung máy tìm ra) của một ảnh


@dataclass(frozen=True)
class Score:
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float


def score(results: list[ImageResult]) -> Score:
    """Cộng tp, fp, fn của mọi ảnh rồi mới tính precision, recall. Chỉ chấm vị trí."""
    counts = [metrics.count_matches(labels, found) for labels, found in results]
    tp, fp, fn = (sum(c[i] for c in counts) for i in range(3))
    return Score(tp, fp, fn, *metrics.precision_recall(tp, fp, fn))


def score_by_class(results: list[ImageResult], same_class: bool) -> dict[int, Score]:
    """Chấm riêng từng loại lỗi.

    same_class=True (B2): khung máy phải đoán đúng loại.
    same_class=False (B1): máy không biết loại, nên chỉ recall có nghĩa, đừng dùng precision.
    """
    return {
        class_id: score(
            [
                (
                    [b for b in labels if b.class_id == class_id],
                    [b for b in found if not same_class or b.class_id == class_id],
                )
                for labels, found in results
            ]
        )
        for class_id in CLASS_NAMES
    }


def exercises_ready() -> bool:
    """False nếu metrics.py vẫn còn là đề bài chưa viết."""
    try:
        metrics.precision_recall(*metrics.count_matches([], []))
        metrics.iou(Box(0, 0, 1, 1), Box(0, 0, 1, 1))
    except NotImplementedError:
        return False
    return True
