"""Đọc phần bảng mạch của bộ ảnh VisA: ảnh màu đã gắn linh kiện, vùng lỗi tô từng pixel.

Cấu trúc trên đĩa (data/VisA/):
    pcb1/image_anno.csv                 mỗi dòng: ảnh, tên lỗi, ảnh vùng lỗi (trống nếu là ảnh tốt)
    pcb1/Data/Images/Normal/0000.JPG    ảnh tốt
    pcb1/Data/Images/Anomaly/000.JPG    ảnh lỗi
    pcb1/Data/Masks/Anomaly/000.png     0 là nền, số khác là mã lỗi
    split_csv/2cls_highshot.csv         cách chia train, test của tác giả
"""

import csv
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import Box
from aoi.data.defect_names import ASSEMBLY_NAMES

BOARDS = ("pcb1", "pcb2", "pcb3", "pcb4")
OFFICIAL_SPLIT = "2cls_highshot.csv"

# Mã trong ảnh vùng lỗi KHÔNG giống nhau giữa các loại bảng: số 1 là "bent" ở pcb1 nhưng là "burnt" ở pcb4.
_COMMON = {1: "bent", 2: "solder", 3: "scratch", 4: "missing"}
MASK_CODES = {
    "pcb1": _COMMON,
    "pcb2": _COMMON,
    "pcb3": _COMMON,
    "pcb4": {1: "damage", 2: "scratch", 3: "missing", 4: "damage", 5: "extra", 6: "wrong place", 7: "dirt"},
}
# Có trong VisA nhưng không train, không chấm: "wrong place" quá ít ảnh, "dirt" ranh giới không rõ.
IGNORED = frozenset({"wrong place", "dirt"})
CLASS_IDS = {name.en: class_id for class_id, name in ASSEMBLY_NAMES.items()}

JOIN_SIZE = 15  # các mảnh của một vùng lỗi cách nhau dưới khoảng này (pixel) được gộp vào một khung
MIN_AREA = 30  # mảnh nhỏ hơn chừng này pixel là vết vụn khi tô vùng lỗi


@dataclass(frozen=True)
class Photo:
    """Một ảnh chụp một mạch nhỏ. Đường dẫn tính từ thư mục VisA."""

    name: str  # ví dụ pcb1_good_0000, pcb1_bad_000
    board: str
    image: str
    mask: str | None  # None là ảnh tốt
    official_split: str  # train hoặc test, theo tác giả

    @property
    def is_good(self) -> bool:
        return self.mask is None


def load_photos(root: Path) -> list[Photo]:
    with open(Path(root) / "split_csv" / OFFICIAL_SPLIT, newline="", encoding="utf-8") as f:
        rows = [row for row in csv.DictReader(f) if row["object"] in BOARDS]
    photos = []
    for row in rows:
        mask = row["mask"] or None
        kind = "bad" if mask else "good"
        name = f"{row['object']}_{kind}_{Path(row['image']).stem}"
        photos.append(Photo(name, row["object"], row["image"], mask, row["split"]))
    return sorted(photos, key=lambda p: p.name)


def read_color(path: Path) -> np.ndarray:
    """Đọc ảnh màu, thứ tự kênh xanh dương, xanh lá, đỏ. Dùng imdecode vì đường dẫn Windows có thể có dấu."""
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Không đọc được ảnh: {path}")
    return image


def read_mask(path: Path) -> np.ndarray:
    mask = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        raise ValueError(f"Không đọc được vùng lỗi: {path}")
    return mask


def mask_to_boxes(mask: np.ndarray, board: str) -> tuple[list[Box], list[Box]]:
    """Đổi vùng lỗi thành khung. Trả về (khung có loại từ 1 đến 6, khung của loại bị bỏ qua với mã 0)."""
    codes = MASK_CODES[board]
    unknown = {int(v) for v in np.unique(mask)} - {0, *codes}
    if unknown:
        raise ValueError(f"Mã lỗi lạ trong vùng lỗi của {board}: {sorted(unknown)}")

    labels, ignored = [], []
    for name in dict.fromkeys(codes.values()):  # hai mã có thể cùng một loại, ví dụ burnt và damage
        area = np.isin(mask, [code for code, n in codes.items() if n == name]).astype(np.uint8)
        if not area.any():
            continue
        joined = cv2.morphologyEx(area, cv2.MORPH_CLOSE, np.ones((JOIN_SIZE, JOIN_SIZE), np.uint8))
        count, parts = cv2.connectedComponents(joined, connectivity=8)
        for index in range(1, count):
            ys, xs = np.nonzero((parts == index) & (area > 0))
            if len(xs) < MIN_AREA:
                continue
            corners = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            if name in IGNORED:
                ignored.append(Box(*corners))
            else:
                labels.append(Box(*corners, class_id=CLASS_IDS[name]))
    return labels, ignored


def load_boxes(root: Path, photo: Photo) -> tuple[list[Box], list[Box]]:
    """(khung lỗi, khung bỏ qua) của một ảnh. Ảnh tốt trả về hai danh sách rỗng."""
    if photo.mask is None:
        return [], []
    return mask_to_boxes(read_mask(Path(root) / photo.mask), photo.board)


def label_line(box: Box) -> str:
    """Cùng kiểu dòng nhãn với DeepPCB, nên yolo_format.py dùng được cho cả hai bộ ảnh."""
    return f"{box.x1} {box.y1} {box.x2} {box.y2} {box.class_id}"
