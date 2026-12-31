"""Module B1: tìm lỗi bằng cách so ảnh kiểm tra với ảnh mẫu chuẩn.

Các bước: nhị phân hóa -> lấy điểm khác nhau -> xóa nhiễu mỏng ở mép
-> nối các mảnh gần nhau -> lấy khung bao.

B1 chỉ trả lời "khác mẫu ở đâu", không trả lời "đó là loại lỗi gì".
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from aoi.dataset import Box


@dataclass(frozen=True)
class CompareConfig:
    threshold: int = 127   # mức xám tách đồng và nền
    open_size: int = 3     # nhiễu mỏng hơn số này (pixel) bị xóa
    merge_size: int = 9    # các mảnh cách nhau dưới khoảng này được nối lại
    min_area: int = 20     # số pixel khác mẫu tối thiểu để tính là lỗi
    padding: int = 8       # nới khung mỗi phía, vì nhãn gốc vẽ rộng hơn lỗi


def difference_mask(test: np.ndarray, template: np.ndarray, cfg: CompareConfig) -> np.ndarray:
    """Trả về ảnh 0/255: 255 là điểm khác mẫu, sau khi đã xóa nhiễu mỏng."""
    if test.shape != template.shape:
        raise ValueError(f"Ảnh và mẫu khác kích thước: {test.shape} và {template.shape}")
    _, test_bin = cv2.threshold(test, cfg.threshold, 255, cv2.THRESH_BINARY)
    _, temp_bin = cv2.threshold(template, cfg.threshold, 255, cv2.THRESH_BINARY)
    diff = cv2.absdiff(test_bin, temp_bin)
    kernel = np.ones((cfg.open_size, cfg.open_size), np.uint8)
    return cv2.morphologyEx(diff, cv2.MORPH_OPEN, kernel)


def find_defects(test: np.ndarray, template: np.ndarray, cfg: CompareConfig | None = None) -> list[Box]:
    """Tìm các vùng khác mẫu. Hai ảnh phải đã được căn chỉnh trùng nhau."""
    cfg = cfg or CompareConfig()
    diff = difference_mask(test, template, cfg)
    height, width = diff.shape

    kernel = np.ones((cfg.merge_size, cfg.merge_size), np.uint8)
    merged = cv2.morphologyEx(diff, cv2.MORPH_CLOSE, kernel)
    count, labels = cv2.connectedComponents(merged, connectivity=8)

    boxes = []
    for index in range(1, count):  # 0 là nền
        ys, xs = np.nonzero((labels == index) & (diff > 0))
        if len(xs) < cfg.min_area:
            continue
        boxes.append(
            Box(
                x1=max(0, int(xs.min()) - cfg.padding),
                y1=max(0, int(ys.min()) - cfg.padding),
                x2=min(width, int(xs.max()) + 1 + cfg.padding),
                y2=min(height, int(ys.max()) + 1 + cfg.padding),
            )
        )
    return boxes
