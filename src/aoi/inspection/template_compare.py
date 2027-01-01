"""Module B1: tìm lỗi bằng cách so ảnh kiểm tra với ảnh mẫu chuẩn.

Các bước: nhị phân hóa -> căn mẫu trùng ảnh -> lấy điểm khác nhau, bỏ qua mép
-> xóa nhiễu mỏng -> nối các mảnh gần nhau -> lấy khung bao.

B1 chỉ trả lời "khác mẫu ở đâu", không trả lời "đó là loại lỗi gì".
"""

from dataclasses import dataclass

import cv2
import numpy as np

from aoi.data.dataset import Box


@dataclass(frozen=True)
class CompareConfig:
    """Giá trị mặc định được chọn bằng scripts/tune_b1.py trên ảnh train."""

    threshold: int = 127  # mức xám tách đường mạch và nền
    max_shift: int = 4  # dò độ lệch giữa ảnh và mẫu trong khoảng ± số pixel này, 0 là không căn
    edge_tolerance: int = 1  # mép đường mạch dày mỏng hơn mẫu chừng này pixel thì bỏ qua
    open_size: int = 3  # vùng khác mẫu mỏng hơn số này (pixel) bị coi là nhiễu, nên là số lẻ
    merge_size: int = 9  # các mảnh cách nhau dưới khoảng này được nối lại, nên là số lẻ
    min_area: int = 5  # số pixel khác mẫu tối thiểu để tính là lỗi (open_size = 3 đã tự loại vùng dưới 9 pixel)
    padding: int = 11  # nới khung mỗi phía, vì nhãn gốc vẽ rộng hơn lỗi


def square(size: int) -> np.ndarray:
    return np.ones((size, size), np.uint8)


def binarize(image: np.ndarray, threshold: int) -> np.ndarray:
    return cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)[1]


def find_shift(test: np.ndarray, template: np.ndarray, max_shift: int) -> tuple[int, int]:
    """Thử mọi độ lệch trong ±max_shift, trả về (dx, dy) cần dịch mẫu để ít điểm khác ảnh nhất."""
    m = max_shift
    height, width = test.shape
    center = test[m : height - m, m : width - m]
    best = None
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            window = template[m - dy : height - m - dy, m - dx : width - m - dx]
            different = cv2.countNonZero(cv2.absdiff(center, window))
            score = (different, abs(dx) + abs(dy))  # bằng điểm thì chọn độ lệch nhỏ hơn
            if best is None or score < best[0]:
                best = (score, dx, dy)
    return best[1], best[2]


def align_template(test: np.ndarray, template: np.ndarray, max_shift: int) -> np.ndarray:
    dx, dy = find_shift(test, template, max_shift)
    height, width = template.shape
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(template, matrix, (width, height), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)


def difference_mask(test: np.ndarray, template: np.ndarray, cfg: CompareConfig) -> np.ndarray:
    """Trả về ảnh 0/255: 255 là điểm khác mẫu, sau khi đã bỏ sai khác ở mép và nhiễu mỏng."""
    if test.shape != template.shape:
        raise ValueError(f"Ảnh và mẫu khác kích thước: {test.shape} và {template.shape}")
    test_bin = binarize(test, cfg.threshold)
    temp_bin = binarize(template, cfg.threshold)
    if cfg.max_shift > 0:
        temp_bin = align_template(test_bin, temp_bin, cfg.max_shift)

    # Một điểm chỉ bị coi là khác khi quanh nó, trong tầm edge_tolerance, ảnh kia không có màu đó.
    near = square(2 * cfg.edge_tolerance + 1)
    only_in_test = cv2.bitwise_and(test_bin, cv2.bitwise_not(cv2.dilate(temp_bin, near)))
    only_in_template = cv2.bitwise_and(temp_bin, cv2.bitwise_not(cv2.dilate(test_bin, near)))
    diff = cv2.bitwise_or(only_in_test, only_in_template)
    return cv2.morphologyEx(diff, cv2.MORPH_OPEN, square(cfg.open_size))


def find_defects(test: np.ndarray, template: np.ndarray, cfg: CompareConfig | None = None) -> list[Box]:
    """Tìm các vùng khác mẫu. Ảnh và mẫu phải cùng kích thước, lệch nhau không quá max_shift."""
    cfg = cfg or CompareConfig()
    diff = difference_mask(test, template, cfg)
    height, width = diff.shape
    merged = cv2.morphologyEx(diff, cv2.MORPH_CLOSE, square(cfg.merge_size))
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
