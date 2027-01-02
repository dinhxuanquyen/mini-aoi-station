"""Chấm kết quả: độ trùng của hai khung, ghép khung với nhãn, precision và recall."""

from aoi.data.dataset import Box


def iou(a: Box, b: Box) -> float:
    """Diện tích phần chung chia cho diện tích phần gộp, từ 0 (rời nhau) đến 1 (trùng khít)."""
    # Hai khung rời nhau cho hiệu âm. Phải đưa về 0 trước khi nhân, vì âm nhân âm ra dương.
    width = max(0, min(a.x2, b.x2) - max(a.x1, b.x1))
    height = max(0, min(a.y2, b.y2) - max(a.y1, b.y1))
    common = width * height
    union = (a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - common
    return common / union if union else 0.0


def count_matches(labels: list[Box], found: list[Box], iou_threshold: float = 0.33) -> tuple[int, int, int]:
    """Số khung đúng (tp), báo nhầm (fp), bỏ sót (fn) của MỘT ảnh.

    Khớp khi IoU lớn hơn iou_threshold. Mỗi nhãn chỉ ghép với một khung và ngược lại, cặp trùng nhau nhiều nhất
    được ghép trước. Không xét loại lỗi, vì B1 không biết loại.
    """
    pairs = [(iou(label, box), i, j) for i, label in enumerate(labels) for j, box in enumerate(found)]
    used_labels, used_boxes = set(), set()
    for overlap, i, j in sorted(pairs, reverse=True):
        if overlap > iou_threshold and i not in used_labels and j not in used_boxes:
            used_labels.add(i)
            used_boxes.add(j)
    tp = len(used_labels)
    return tp, len(found) - tp, len(labels) - tp


def precision_recall(tp: int, fp: int, fn: int) -> tuple[float, float]:
    """Precision: trong các khung máy báo, bao nhiêu phần đúng. Recall: trong các lỗi có thật, tìm ra bao nhiêu phần.

    Nhận tổng tp, fp, fn của mọi ảnh. Mẫu số bằng 0 thì số đó là 0.0.
    """
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return precision, recall
