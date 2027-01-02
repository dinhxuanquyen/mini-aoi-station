"""Kiểu kết quả chung của B1 và B2, để phần sau không cần biết máy dùng cách nào."""

from dataclasses import dataclass

from aoi.data.dataset import Box


@dataclass(frozen=True)
class Finding:
    """Một chỗ máy nghi là lỗi."""

    box: Box  # class_id = 0 khi máy không biết loại (B1)
    # Từ 0 đến 1. B2: model tự chấm. B1: màu vượt xa khoảng của bảng tốt tới đâu. None: máy không chấm được.
    confidence: float | None = None
