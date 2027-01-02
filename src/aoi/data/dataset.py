"""Khung lỗi, tên loại lỗi, đọc và ghi ảnh. Phần riêng của bộ ảnh VisA nằm ở visa.py."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from aoi.data.defect_names import DEFECT_NAMES

# Tên tiếng Anh theo mã loại lỗi.
CLASS_NAMES = {class_id: name.en for class_id, name in DEFECT_NAMES.items()}


@dataclass(frozen=True)
class Box:
    """Khung lỗi theo pixel: góc trên trái (x1, y1), góc dưới phải (x2, y2)."""

    x1: int
    y1: int
    x2: int
    y2: int
    class_id: int = 0  # 0 = chưa biết loại (B1 chỉ tìm vị trí)


@dataclass(frozen=True)
class LabeledImage:
    """Một ảnh kèm nhãn đúng, từ bộ ảnh gốc, từ QC hoặc từ trang gán nhãn."""

    name: str
    path: Path
    board: str  # loại mạch, ví dụ pcb1
    boxes: tuple[Box, ...] = ()  # rỗng nghĩa là ảnh tốt, dạy model đừng báo nhầm
    ignored: tuple[Box, ...] = ()  # có lỗi nhưng thuộc loại không chấm: máy báo ở đây không tính là báo nhầm
    source_name: str = ""  # ảnh gốc, khi ảnh này là bản chụp giả lập của nó

    @property
    def is_good(self) -> bool:
        return not self.boxes and not self.ignored


def parse_label_line(line: str) -> Box:
    """Đọc dòng "x1 y1 x2 y2 loại"."""
    parts = line.split()
    if len(parts) != 5:
        raise ValueError(f"Dòng nhãn phải có 5 số: {line!r}")
    x1, y1, x2, y2, class_id = map(int, parts)
    if class_id not in CLASS_NAMES:
        raise ValueError(f"Mã loại lỗi lạ: {line!r}")
    if x1 >= x2 or y1 >= y2:
        raise ValueError(f"Khung lỗi bị ngược hoặc rỗng: {line!r}")
    return Box(x1, y1, x2, y2, class_id)


def label_line(box: Box) -> str:
    return f"{box.x1} {box.y1} {box.x2} {box.y2} {box.class_id}"


def read_image(path: Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray:
    """Đọc ảnh màu, thứ tự kênh xanh dương, xanh lá, đỏ.

    Dùng imdecode vì cv2.imread lỗi với đường dẫn có dấu trên Windows.
    """
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), flags)
    if image is None:
        raise ValueError(f"Không đọc được ảnh: {path}")
    return image


def image_size(path: Path) -> tuple[int, int]:
    """(rộng, cao), chỉ đọc phần đầu file nên nhanh hơn mở cả ảnh."""
    with Image.open(path) as image:
        return image.size


def write_image(path: Path, image: np.ndarray) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(path.suffix, image)
    if not ok:
        raise ValueError(f"Không ghi được ảnh: {path}")
    data.tofile(str(path))
