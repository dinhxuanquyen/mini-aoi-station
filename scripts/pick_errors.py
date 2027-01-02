"""Lọc 20 ảnh val mà một cách kiểm tra sai nhiều nhất, vẽ ra và lập phiếu để xếp nguyên nhân.

python scripts/pick_errors.py --name v1 --conf 0.25

Chỉ dùng tập val. Nhìn vào ảnh test rồi sửa model thì điểm test mất ý nghĩa.
Chạy lại không ghi đè phiếu đã có, vì phiếu có thể đã được điền.
"""

import argparse
import csv
import sys

import cv2

from _common import REPORTS, visa
from _drawing import GREEN, ORANGE, RED
from _methods import run_b2
from aoi.data.dataset import CLASS_NAMES, read_image, write_image
from aoi.evaluation.coverage import drop_ignored
from aoi.evaluation.error_review import EXTRA, MISSED, find_mistakes, worst_images
from aoi.inspection.yolo_detector import Detection

HEADER = ["ảnh", "loại mạch", "số", "kiểu sai", "nhãn", "máy đoán", "độ tin cậy", "x1", "y1", "x2", "y2"]
TO_FILL = ["nguyên nhân", "ghi chú"]


def draw(image, mistakes):
    """Số trên khung là cột "số" trong phiếu. Xanh: bỏ sót. Đỏ: báo nhầm. Cam: sai loại."""
    pixels = read_image(image.path)
    for number, m in enumerate(mistakes, start=1):
        color = {MISSED: GREEN, EXTRA: RED}.get(m.kind, ORANGE)
        cv2.rectangle(pixels, (m.box.x1, m.box.y1), (m.box.x2, m.box.y2), color, 4)
        at = (min(m.box.x2 + 6, pixels.shape[1] - 50), max(m.box.y1 + 24, 36))
        cv2.putText(pixels, str(number), at, cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 255), 3, cv2.LINE_AA)
    return pixels


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="tên model trong models/")
    parser.add_argument("--conf", type=float, default=0.25, help="ngưỡng tin cậy")
    parser.add_argument("--count", type=int, default=20)
    args = parser.parse_args()

    output = REPORTS / "errors" / args.name
    sheet = output / "phieu_nguyen_nhan.csv"
    if sheet.exists():
        sys.exit(f"Đã có {sheet}. Xóa hoặc đổi tên file nếu thật sự muốn lập phiếu mới.")

    images, mistakes = {}, {}
    for r in run_b2(args.name, visa().labeled("val")):
        sure = [Detection(f.box, f.confidence) for f in r.findings if f.confidence >= args.conf]
        kept = set(drop_ignored([d.box for d in sure], r.image))
        images[r.image.name] = r.image
        mistakes[r.image.name] = find_mistakes(list(r.image.boxes), [d for d in sure if d.box in kept])

    rows = []
    for order, name in enumerate(worst_images(mistakes, args.count), start=1):
        write_image(output / f"{order:02}_{name}.jpg", draw(images[name], mistakes[name]))
        for number, m in enumerate(mistakes[name], start=1):
            label = CLASS_NAMES[m.label_class] if m.label_class else ""
            guess = (CLASS_NAMES[m.guess.box.class_id], f"{m.guess.confidence:.2f}") if m.guess else ("", "")
            box = (m.box.x1, m.box.y1, m.box.x2, m.box.y2)
            rows.append([name, images[name].board, number, m.kind, label, *guess, *box, "", ""])

    # utf-8-sig để Excel trên Windows đọc đúng tiếng Việt.
    with open(sheet, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, lineterminator="\n").writerows([HEADER + TO_FILL, *rows])
    wrong = sum(bool(m) for m in mistakes.values())
    print(f"{wrong}/{len(images)} ảnh val có ít nhất một chỗ sai, ngưỡng {args.conf}, luật chạm.")
    print(f"Đã vẽ {min(wrong, args.count)} ảnh, {len(rows)} chỗ sai. Phiếu: {sheet}")


if __name__ == "__main__":
    main()
