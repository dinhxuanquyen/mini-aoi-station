"""Đổi nhãn train và val sang YOLO, rồi đọc ngược lại để chắc là đổi đúng.

Cần hàm label_line_to_yolo trong src/aoi/data/yolo_format.py (bài tự viết 1).

--with-template xuất thêm bộ cho thử nghiệm ở Bước 3, trong đó mỗi ảnh chứa cả ảnh mẫu (data/yolo_template/).
--clean 200 xuất bộ có thêm 200 ảnh mẫu không lỗi vào train (data/yolo_clean/).
"""

import argparse
import random
import sys

import cv2
import numpy as np

from _common import DATA_ROOT, STEP2_DIR, YOLO_CLEAN_ROOT, YOLO_ROOT, YOLO_TEMPLATE_ROOT
from aoi.data.dataset import CLASS_NAMES, load_labels, read_gray, write_image
from aoi.data.split import load_train_val
from aoi.data.yolo_format import label_line_to_yolo
from aoi.inspection.fusion import fuse
from aoi.training.yolo_export import add_clean_images, export_split, read_yolo_labels, write_data_yaml, wrong_labels

SEED = 2024


def preview(sample, split):
    """Xanh lá, nét dày: nhãn gốc. Đỏ, nét mảnh: nhãn YOLO đọc ngược. Đúng thì đỏ nằm giữa xanh."""
    gray = read_gray(sample.test_path)
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    exported = read_yolo_labels(YOLO_ROOT / "labels" / split / f"{sample.name}.txt", gray.shape[1], gray.shape[0])
    for boxes, color, thickness in ((load_labels(sample.label_path), (0, 190, 0), 5), (exported, (0, 0, 255), 1)):
        for b in boxes:
            cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), color, thickness)
    for b in exported:
        cv2.putText(image, CLASS_NAMES[b.class_id], (b.x1, b.y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 0, 0), 2)
    return image


def fused_image(sample):
    return fuse(read_gray(sample.test_path), read_gray(sample.template_path))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--with-template", action="store_true", help="ghép ảnh mẫu vào ảnh đầu vào")
    parser.add_argument("--clean", type=int, default=0, metavar="N", help="thêm N ảnh mẫu không lỗi vào train")
    args = parser.parse_args()
    if args.with_template and args.clean:
        parser.error("mỗi lần chỉ thử một thay đổi: chọn --with-template hoặc --clean")
    output, make_image = (YOLO_TEMPLATE_ROOT, fused_image) if args.with_template else (YOLO_ROOT, None)
    if args.clean:
        output = YOLO_CLEAN_ROOT
    try:
        label_line_to_yolo("0 0 640 640 1", 640, 640)
    except NotImplementedError:
        sys.exit("Chưa đổi được: hãy viết src/aoi/data/yolo_format.py, rồi chạy pytest tests/exercises.")

    train, val = load_train_val(DATA_ROOT)
    for split, samples in (("train", train), ("val", val)):
        boxes = export_split(samples, output, split, label_line_to_yolo, make_image)
        wrong = wrong_labels(samples, output, split)
        print(f"{split}: {len(samples)} ảnh, {boxes} khung, {len(wrong)} ảnh có nhãn đổi sai")
        if wrong:
            sys.exit(f"Nhãn YOLO không khớp nhãn gốc, ví dụ: {', '.join(wrong[:5])}. Chưa train được.")
    if args.clean:
        # Chỉ lấy mẫu của các nhóm train. Mẫu của val và test mà vào đây thì điểm đo bị lộ đáp án.
        chosen = random.Random(SEED).sample(train, args.clean)
        print(f"train: thêm {add_clean_images(chosen, output, 'train')} ảnh mẫu không lỗi")
    print(f"Cấu hình cho YOLO: {write_data_yaml(output)}")

    if output != YOLO_ROOT:
        return
    target = STEP2_DIR / "nhan_yolo_ve_lai.png"
    write_image(target, np.hstack([preview(train[0], "train"), preview(val[0], "val")]))
    print(f"Mở ảnh này kiểm tra bằng mắt: {target}")


if __name__ == "__main__":
    main()
