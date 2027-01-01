"""Ghép ảnh kiểm tra và ảnh mẫu thành một ảnh 3 kênh để YOLO xem được cả hai (thử nghiệm Bước 3).

Lúc train và lúc chạy trạm phải dùng chung hàm này. Hai nơi ghép khác nhau thì model sẽ kém mà không báo lỗi.
"""

import cv2
import numpy as np

from aoi.inspection.template_compare import CompareConfig, align_template, binarize


def fuse(test: np.ndarray, template: np.ndarray, cfg: CompareConfig | None = None) -> np.ndarray:
    """Kênh 0: ảnh kiểm tra. Kênh 1: ảnh mẫu đã căn trùng. Kênh 2: chỗ hai ảnh khác nhau, chưa lọc nhiễu."""
    if test.shape != template.shape:
        raise ValueError(f"Ảnh và mẫu khác kích thước: {test.shape} và {template.shape}")
    cfg = cfg or CompareConfig()
    test_bin, template_bin = binarize(test, cfg.threshold), binarize(template, cfg.threshold)
    aligned = align_template(test_bin, template_bin, cfg.max_shift)
    return cv2.merge([test_bin, aligned, cv2.absdiff(test_bin, aligned)])
