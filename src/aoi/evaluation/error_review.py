"""Tìm chỗ B2 sai trên từng ảnh để xem lại bằng mắt (Bước 3).

Dùng luật "chạm" của coverage.py nên đây là lọc thô, không phải precision/recall.
Khung lệch nhiều nhưng vẫn chạm nhãn sẽ không bị coi là sai.
"""

from dataclasses import dataclass

from aoi.data.dataset import Box
from aoi.evaluation.coverage import touches, untouched
from aoi.inspection.yolo_detector import Detection

MISSED, EXTRA, WRONG_CLASS = "bỏ sót", "báo nhầm", "sai loại"


@dataclass(frozen=True)
class Mistake:
    kind: str
    box: Box  # khung nhãn nếu bỏ sót hoặc sai loại, khung máy nếu báo nhầm
    label_class: int | None = None
    guess: Detection | None = None


def find_mistakes(labels: list[Box], detections: list[Detection]) -> list[Mistake]:
    found = [d.box for d in detections]
    mistakes = [Mistake(MISSED, box, box.class_id) for box in untouched(labels, found)]
    for label in labels:
        near = [d for d in detections if touches(label, d.box)]
        if near and all(d.box.class_id != label.class_id for d in near):
            mistakes.append(Mistake(WRONG_CLASS, label, label.class_id, max(near, key=lambda d: d.confidence)))
    extra = untouched(found, labels)
    mistakes += [Mistake(EXTRA, d.box, None, d) for d in detections if d.box in extra]
    return mistakes


def worst_images(mistakes: dict[str, list[Mistake]], count: int) -> list[str]:
    """Tên các ảnh có nhiều chỗ sai nhất. Bằng nhau thì theo tên, để lần nào chạy cũng ra cùng danh sách."""
    wrong = [name for name, items in mistakes.items() if items]
    return sorted(wrong, key=lambda name: (-len(mistakes[name]), name))[:count]
