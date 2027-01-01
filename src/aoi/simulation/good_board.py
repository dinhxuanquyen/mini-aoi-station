"""Tạo bảng ĐẠT giả lập, vì mọi ảnh kiểm tra của DeepPCB đều có lỗi.

Không dùng thẳng ảnh mẫu: so một ảnh với chính nó thì không thể báo nhầm.
Mức lệch và nhiễu ở đây do ta tự đặt, không đo từ máy thật.
"""

import cv2
import numpy as np


def make_good_board(
    template: np.ndarray, rng: np.random.Generator, max_shift: int = 2, noise: float = 40.0
) -> np.ndarray:
    """Dịch ảnh mẫu vài pixel và làm mép đường mạch lởm chởm, không thêm lỗi nào."""
    dx, dy = rng.integers(-max_shift, max_shift + 1, size=2)
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    height, width = template.shape
    image = cv2.warpAffine(template, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)
    # Làm mờ rồi cộng nhiễu: chỉ vùng mép ở gần mức 127 mới bị đổi màu khi nhị phân lại.
    blurred = cv2.GaussianBlur(image, (5, 5), 0).astype(np.float32)
    noisy = blurred + rng.normal(0, noise, image.shape)
    return np.where(cv2.GaussianBlur(noisy, (3, 3), 0) > 127, 255, 0).astype(np.uint8)
