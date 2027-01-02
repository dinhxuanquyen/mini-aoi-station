"""Tìm các ảnh có thể chụp cùng một mạch, để không cho chúng nằm ở hai tập khác nhau.

Mọi ảnh cùng loại bảng vốn đã rất giống nhau, nên so cả ảnh thì cặp nào cũng "giống". Ở đây ảnh đã căn được trừ đi
ảnh trung bình của loại bảng đó, chỉ còn lại nét riêng (vết bẩn, giọt thiếc, chữ in), rồi mới so nét riêng với nhau.
"""

import cv2
import numpy as np

SIZE = (160, 96)
MIN_SIMILARITY = 0.85  # chọn bằng cách mở ảnh ra xem, xem docs/assembly-dataset.md


def board_print(body: np.ndarray) -> np.ndarray:
    """body: thân bảng cắt từ ảnh màu đã căn."""
    gray = cv2.resize(cv2.cvtColor(body, cv2.COLOR_BGR2GRAY), SIZE, interpolation=cv2.INTER_AREA).astype(np.float32)
    # Bỏ thay đổi ánh sáng trên diện rộng, giữ chi tiết nhỏ.
    return (cv2.GaussianBlur(gray, (0, 0), 0.8) - cv2.GaussianBlur(gray, (0, 0), 6)).ravel()


def similar_pairs(names: list[str], prints: np.ndarray, limit: float = MIN_SIMILARITY) -> list[tuple[str, str]]:
    """names và prints là của MỘT loại bảng."""
    own = prints - prints.mean(axis=1, keepdims=True)
    own = own - own.mean(axis=0)
    length = np.linalg.norm(own, axis=1, keepdims=True)
    own = own / np.maximum(length, 1e-9)
    rows, cols = np.nonzero(np.triu(own @ own.T, k=1) > limit)
    return [(names[i], names[j]) for i, j in zip(rows, cols, strict=True)]
