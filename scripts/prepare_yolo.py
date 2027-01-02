"""Đổi nhãn train và val sang YOLO, rồi đọc ngược lại để chắc là đổi đúng. Chạy download_visa.py trước."""

import argparse
import sys

from _common import YOLO_ROOT, visa
from aoi.training.yolo_export import export_split, pick_training, write_data_yaml, wrong_labels

SEED = 2024


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--good", type=int, default=45, metavar="N", help="số ảnh tốt mỗi loại mạch trong tập train")
    args = parser.parse_args()
    for split in ("train", "val"):
        images = pick_training(visa().labeled(split), args.good, SEED)
        boxes = export_split(images, YOLO_ROOT, split)
        if wrong := wrong_labels(images, YOLO_ROOT, split):
            sys.exit(f"Nhãn YOLO không khớp nhãn gốc, ví dụ: {', '.join(wrong[:5])}. Chưa train được.")
        good = sum(i.is_good for i in images)
        print(f"{split}: {len(images) - good} ảnh lỗi, {good} ảnh tốt, {boxes} khung, nhãn đổi đúng hết")
    print(f"Cấu hình cho YOLO: {write_data_yaml(YOLO_ROOT)}")


if __name__ == "__main__":
    main()
