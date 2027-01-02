"""Vẽ ảnh ví dụ cho danh mục lỗi: mỗi loại 4 lỗi, trên là bảng tốt cùng loại, dưới là bảng lỗi.

Lấy từ tập train, bỏ 20 ảnh dành cho bài tập gán nhãn để không lộ đáp án.
"""

import random

import cv2
import numpy as np

from _common import ROOT, VISA_BOARDS, VISA_ROOT, visa
from aoi.data.dataset import CLASS_NAMES, Box, LabeledImage, read_image, write_image
from aoi.data.labeling import practice_images
from aoi.inspection.alignment import AlignmentError, BoardAligner, load_board_specs

TILE, PER_CLASS = 240, 4


def crop(image: np.ndarray, box: Box, side: int) -> np.ndarray:
    """Cắt vùng vuông quanh tâm khung rồi đưa về cỡ TILE."""
    half = side // 2
    padded = cv2.copyMakeBorder(image, half, half, half, half, cv2.BORDER_REPLICATE)
    x, y = (box.x1 + box.x2) // 2, (box.y1 + box.y2) // 2
    tile = cv2.resize(padded[y : y + side, x : x + side], (TILE, TILE), interpolation=cv2.INTER_AREA)
    return cv2.copyMakeBorder(tile, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(128, 128, 128))


def pick(images: list[LabeledImage], class_id: int) -> list[tuple[LabeledImage, Box]]:
    """Khác loại bảng trước, để thấy cùng loại lỗi trên nhiều kiểu bảng. Không đủ thì lấy thêm ảnh cùng loại bảng."""
    fits = [(i, b) for i in images for b in i.boxes if b.class_id == class_id]
    boards: dict[str, int] = {}
    ranked = []
    for image, box in fits:
        boards[image.board] = boards.get(image.board, 0) + 1
        ranked.append((boards[image.board], len(ranked), image, box))
    return [(image, box) for *_, image, box in sorted(ranked, key=lambda r: r[:2])]


def main() -> None:
    data = visa()
    hidden = {i.name for i in practice_images(data)}
    images = [i for i in data.labeled("train") if i.boxes and i.name not in hidden]
    random.Random(7).shuffle(images)
    good = {board: read_image(VISA_ROOT / spec.reference) for board, spec in load_board_specs(VISA_BOARDS).items()}
    aligners = {board: BoardAligner(image) for board, image in good.items()}
    for class_id, name in CLASS_NAMES.items():
        columns = []
        for image, box in pick(images, class_id):
            photo = read_image(image.path)
            try:
                beside = aligners[image.board].place_reference(good[image.board], photo)
            except AlignmentError:
                continue
            side = max(200, round(1.5 * max(box.x2 - box.x1, box.y2 - box.y1)))
            columns.append(np.vstack([crop(beside, box, side), crop(photo, box, side)]))
            if len(columns) == PER_CLASS:
                break
        write_image(ROOT / "docs" / "defects" / f"{name}.jpg", np.hstack(columns))
        print(f"{name}: {len(columns)} ví dụ")


if __name__ == "__main__":
    main()
