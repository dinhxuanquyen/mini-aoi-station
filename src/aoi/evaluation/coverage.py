"""Đếm thô: khung nào chạm khung nào (giao nhau ít nhất 1 pixel).

Đây KHÔNG phải precision/recall: không xét IoU và không ghép từng cặp 1-1.
Dùng để dò cấu hình B1 và xem nhanh ảnh nào có vấn đề.
"""

from aoi.data.dataset import Box


def touches(a: Box, b: Box) -> bool:
    return a.x1 < b.x2 and b.x1 < a.x2 and a.y1 < b.y2 and b.y1 < a.y2


def untouched(boxes: list[Box], others: list[Box]) -> list[Box]:
    """Các khung trong boxes không chạm khung nào trong others."""
    return [b for b in boxes if not any(touches(b, o) for o in others)]
