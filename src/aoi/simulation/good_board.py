"""Tạo bảng ĐẠT giả lập, vì mọi ảnh kiểm tra của DeepPCB đều có lỗi.

Không dùng thẳng ảnh mẫu: so một ảnh với chính nó thì không thể báo nhầm.
Mức lệch và nhiễu ở đây do ta tự đặt, không đo từ máy thật.
"""

import cv2
import numpy as np


def make_good_board(
    template: np.ndarray, rng: np.random.Generator, max_shift: int = 2, noise: float = 40.0
) -> np.ndarray:
    """Dịch ảnh mẫu vài pixel và làm mép đường mạch lởm chởm, không thêm lỗi nào.

    Chỗ mạch hoặc khe hở mảnh được giữ y như mẫu. Nếu không, nhiễu có thể cắt đứt một đoạn mạch rộng 2 pixel,
    và bảng "tốt" lại có lỗi thật: máy bắt đúng thì bị tính là báo nhầm.
    """
    dx, dy = rng.integers(-max_shift, max_shift + 1, size=2)
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    height, width = template.shape
    image = cv2.warpAffine(template, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)
    # Làm mờ rồi cộng nhiễu: chỉ vùng mép ở gần mức 127 mới bị đổi màu khi nhị phân lại.
    blurred = cv2.GaussianBlur(image, (5, 5), 0).astype(np.float32)
    noisy = blurred + rng.normal(0, noise, image.shape)
    rough = np.where(cv2.GaussianBlur(noisy, (3, 3), 0) > 127, 255, 0).astype(np.uint8)
    clean = np.where(image > 127, 255, 0).astype(np.uint8)
    for width in (7, 11, 15, 21, 31):
        good = np.where(narrow_places(clean, width), clean, rough)
        if count_parts(good) == count_parts(clean):
            return good
    return clean


def count_parts(binary: np.ndarray) -> tuple[int, int]:
    """Số mảnh đen rời nhau và số mảnh trắng rời nhau. Đứt mạch hay chập mạch đều làm hai số này đổi."""
    black, _ = cv2.connectedComponents(255 - binary, connectivity=8)
    white, _ = cv2.connectedComponents(binary, connectivity=4)
    return black, white


def narrow_places(binary: np.ndarray, width: int) -> np.ndarray:
    """Những chỗ đường mạch hoặc khe hở hẹp hơn width pixel, kể cả vùng sát cạnh chúng."""
    block = np.ones((width, width), np.uint8)
    thin = cv2.morphologyEx(binary, cv2.MORPH_TOPHAT, block) | cv2.morphologyEx(binary, cv2.MORPH_BLACKHAT, block)
    return cv2.dilate(thin, np.ones((5, 5), np.uint8)) > 0
