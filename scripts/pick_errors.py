"""Lọc 20 ảnh val mà B2 sai nhiều nhất, vẽ ra và lập phiếu để Quyền xếp nguyên nhân.

Chỉ dùng tập val. Nhìn vào ảnh test rồi sửa model thì điểm test mất ý nghĩa.
Chạy lại không ghi đè phiếu đã có, vì phiếu có thể đã được điền.
"""

import argparse
import csv
import sys

import cv2
import numpy as np
import torch

from _common import DATA_ROOT, MODEL_DIR, STEP3_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, read_gray, write_image
from aoi.data.split import board_group, load_train_val
from aoi.evaluation.error_review import EXTRA, MISSED, find_mistakes, worst_images
from aoi.inspection.yolo_detector import open_detector

GREEN, RED, ORANGE = (0, 160, 0), (0, 0, 255), (0, 130, 255)
HEADER = ["ảnh", "nhóm bảng", "số", "kiểu sai", "nhãn", "máy đoán", "độ tin cậy", "x1", "y1", "x2", "y2"]
TO_FILL = ["nguyên nhân (Quyền điền)", "ghi chú (Quyền điền)"]


def draw(sample, mistakes):
    """Trái: ảnh mẫu. Phải: ảnh kiểm tra. Số trên khung là cột "số" trong phiếu."""
    sides = []
    for path in (sample.template_path, sample.test_path):
        image = cv2.cvtColor(read_gray(path), cv2.COLOR_GRAY2BGR)
        for number, m in enumerate(mistakes, start=1):
            color = {MISSED: GREEN, EXTRA: RED}.get(m.kind, ORANGE)
            cv2.rectangle(image, (m.box.x1, m.box.y1), (m.box.x2, m.box.y2), color, 2)
            at = (min(m.box.x2 + 3, 615), max(m.box.y1 + 12, 18))
            cv2.putText(image, str(number), at, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 0, 0), 2, cv2.LINE_AA)
        sides += [image, np.full((image.shape[0], 8, 3), 120, np.uint8)]
    return np.hstack(sides[:-1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="v1", help="tên model trong models/")
    parser.add_argument("--conf", type=float, default=0.25, help="ngưỡng tin cậy")
    parser.add_argument("--count", type=int, default=20)
    args = parser.parse_args()

    output = STEP3_DIR / args.name
    sheet = output / "phieu_nguyen_nhan.csv"
    if sheet.exists():
        sys.exit(f"Đã có {sheet}. Xóa hoặc đổi tên file nếu thật sự muốn lập phiếu mới.")

    detect = open_detector(MODEL_DIR / f"{args.name}.pt", "0" if torch.cuda.is_available() else "cpu", args.conf)
    samples = {s.name: s for s in load_train_val(DATA_ROOT)[1]}
    mistakes = {
        name: find_mistakes(load_labels(s.label_path), detect(read_gray(s.test_path), read_gray(s.template_path)))
        for name, s in samples.items()
    }
    rows = []
    for order, name in enumerate(worst_images(mistakes, args.count), start=1):
        write_image(output / f"{order:02}_{name}.png", draw(samples[name], mistakes[name]))
        for number, m in enumerate(mistakes[name], start=1):
            label = CLASS_NAMES[m.label_class] if m.label_class else ""
            guess = (CLASS_NAMES[m.guess.box.class_id], f"{m.guess.confidence:.2f}") if m.guess else ("", "")
            box = (m.box.x1, m.box.y1, m.box.x2, m.box.y2)
            rows.append([name, board_group(samples[name]), number, m.kind, label, *guess, *box, "", ""])

    # utf-8-sig để Excel trên Windows đọc đúng tiếng Việt.
    with open(sheet, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, lineterminator="\n").writerows([HEADER + TO_FILL, *rows])
    wrong = sum(bool(m) for m in mistakes.values())
    print(f"{wrong}/{len(samples)} ảnh val có ít nhất một chỗ sai, ngưỡng {args.conf}, luật chạm.")
    print(f"Đã vẽ {min(wrong, args.count)} ảnh, {len(rows)} chỗ sai. Phiếu: {sheet}")


if __name__ == "__main__":
    main()
