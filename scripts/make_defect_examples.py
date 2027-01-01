"""Vẽ ảnh ví dụ cho danh mục lỗi: mỗi loại 4 lỗi, trên là ảnh mẫu, dưới là ảnh kiểm tra.

Lấy từ tập train, bỏ 20 ảnh dành cho bài tập gán nhãn để không lộ đáp án.
"""

import random

import cv2
import numpy as np

from _common import DATA_ROOT, ROOT
from aoi.data.dataset import CLASS_NAMES, load_labels, read_gray, write_image
from aoi.data.labeling import practice_samples
from aoi.data.split import board_group, load_train_val

SIZE, ZOOM, PER_CLASS = 80, 3, 4


def crop(gray, box):
    """Cắt vùng SIZE x SIZE quanh tâm khung rồi phóng to."""
    half = SIZE // 2
    padded = cv2.copyMakeBorder(gray, half, half, half, half, cv2.BORDER_REPLICATE)
    x, y = (box.x1 + box.x2) // 2, (box.y1 + box.y2) // 2
    tile = cv2.resize(padded[y : y + SIZE, x : x + SIZE], None, fx=ZOOM, fy=ZOOM, interpolation=cv2.INTER_NEAREST)
    return cv2.copyMakeBorder(tile, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=128)


def main() -> None:
    hidden = {s.name for s in practice_samples(DATA_ROOT)}
    samples = [s for s in load_train_val(DATA_ROOT)[0] if s.name not in hidden]
    random.Random(7).shuffle(samples)
    for class_id, name in CLASS_NAMES.items():
        columns, groups = [], []
        for s in samples:
            fits = [
                b for b in load_labels(s.label_path) if b.class_id == class_id and max(b.x2 - b.x1, b.y2 - b.y1) < SIZE
            ]
            # Mỗi nhóm bảng một ví dụ, để thấy cùng loại lỗi trên nhiều kiểu bảng.
            if fits and board_group(s) not in groups:
                groups.append(board_group(s))
                columns.append(np.vstack([crop(read_gray(p), fits[0]) for p in (s.template_path, s.test_path)]))
            if len(columns) == PER_CLASS:
                break
        write_image(ROOT / "docs" / "defects" / f"{name}.png", np.hstack(columns))
        print(f"{name}: {len(columns)} ví dụ")


if __name__ == "__main__":
    main()
