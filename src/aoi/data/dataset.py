"""Đọc bộ dữ liệu DeepPCB: danh sách ảnh, ảnh mẫu, ảnh kiểm tra, nhãn."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

# Mã loại lỗi gốc của DeepPCB. Số 0 là nền, không dùng.
CLASS_NAMES = {
    1: "open",
    2: "short",
    3: "mousebite",
    4: "spur",
    5: "copper",
    6: "pin-hole",
}


@dataclass(frozen=True)
class Box:
    """Khung lỗi theo pixel: góc trên trái (x1, y1), góc dưới phải (x2, y2)."""

    x1: int
    y1: int
    x2: int
    y2: int
    class_id: int = 0  # 0 = chưa biết loại (B1 chỉ tìm vị trí)


@dataclass(frozen=True)
class Sample:
    """Một bảng mạch: ảnh cần kiểm tra, ảnh mẫu chuẩn và file nhãn."""

    name: str
    test_path: Path
    template_path: Path
    label_path: Path


def load_split(data_root: Path, split: str) -> list[Sample]:
    """Đọc trainval.txt hoặc test.txt.

    File danh sách ghi "xxx.jpg", nhưng trên đĩa là "xxx_test.jpg" và
    "xxx_temp.jpg", nên phải tự ghép lại tên.
    """
    pcb = Path(data_root) / "PCBData"
    samples = []
    for line in (pcb / f"{split}.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        image_rel, label_rel = line.split()
        image = pcb / image_rel
        samples.append(
            Sample(
                name=image.stem,
                test_path=image.with_name(f"{image.stem}_test.jpg"),
                template_path=image.with_name(f"{image.stem}_temp.jpg"),
                label_path=pcb / label_rel,
            )
        )
    return samples


def parse_label_line(line: str) -> Box:
    """Đọc một dòng nhãn. README gốc ghi dấu phẩy, file thật dùng dấu cách."""
    parts = re.split(r"[,\s]+", line.strip())
    if len(parts) != 5:
        raise ValueError(f"Dòng nhãn phải có 5 số: {line!r}")
    x1, y1, x2, y2, class_id = map(int, parts)
    if class_id not in CLASS_NAMES:
        raise ValueError(f"Mã loại lỗi lạ: {line!r}")
    if x1 >= x2 or y1 >= y2:
        raise ValueError(f"Khung lỗi bị ngược hoặc rỗng: {line!r}")
    return Box(x1, y1, x2, y2, class_id)


def load_labels(path: Path) -> list[Box]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [parse_label_line(line) for line in lines if line.strip()]


def read_gray(path: Path) -> np.ndarray:
    """Đọc ảnh xám. Dùng imdecode vì cv2.imread lỗi với đường dẫn có dấu trên Windows."""
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Không đọc được ảnh: {path}")
    return image


def write_image(path: Path, image: np.ndarray) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(path.suffix, image)
    if not ok:
        raise ValueError(f"Không ghi được ảnh: {path}")
    data.tofile(str(path))
