"""Kiểu kết quả chung của B1 và B2, để phần sau không cần biết máy dùng cách nào."""

from dataclasses import dataclass

from aoi.data.dataset import Box


@dataclass(frozen=True)
class Finding:
    """Một chỗ máy nghi là lỗi."""

    box: Box  # class_id = 0 khi máy không biết loại (B1)
    confidence: float | None = None  # từ 0 đến 1; None khi máy không tự chấm điểm (B1)
