"""Xuất nhãn sang COCO hoặc YOLO, rồi đọc ngược lại để chắc là không mất khung nào.

python scripts/export_labels.py --format coco                  # train, val, test của VisA
python scripts/export_labels.py --format coco --labels mine    # nhãn tự vẽ, chỉ ảnh đã duyệt
python scripts/export_labels.py --format yolo --labels mine

Nhãn VisA sang YOLO thì dùng scripts/prepare_yolo.py.
"""

import argparse
import sys

from _common import LABELING_DIR, ROOT, VISA_ROOT, visa
from aoi.data.coco import differences, to_coco, write_coco
from aoi.data.labeling import LabelStore, practice_images
from aoi.training.yolo_export import export_split, write_data_yaml, wrong_labels

EXPORT_ROOT = ROOT / "data" / "export"


def my_images():
    images = LabelStore(practice_images(visa()), LABELING_DIR).approved()
    if not images:
        sys.exit("Chưa có ảnh nào được duyệt ở trang Gán nhãn.")
    return images


def finish(wrong: list[str]) -> None:
    if wrong:
        sys.exit(f"Nhãn đọc lại KHÔNG khớp ở {len(wrong)} ảnh, ví dụ: {', '.join(wrong[:5])}. Đừng dùng bản xuất này.")


def export_coco(parts: dict, folder: str) -> None:
    for part, images in parts.items():
        target = EXPORT_ROOT / folder / "coco" / f"instances_{part}.json"
        write_coco(to_coco(images, VISA_ROOT, f"VisA pcb1-4, {folder}, {part}"), target)
        finish(differences(images, VISA_ROOT, target))
        boxes = sum(len(i.boxes) for i in images)
        print(f"{part}: {len(images)} ảnh, {boxes} khung, đọc lại khớp. {target.relative_to(ROOT).as_posix()}")
    print(f"Đường dẫn ảnh trong file tính từ {VISA_ROOT.relative_to(ROOT).as_posix()}")


def export_yolo(images) -> None:
    output = EXPORT_ROOT / "mine" / "yolo"
    boxes = export_split(images, output, "train")
    finish(wrong_labels(images, output, "train"))
    write_data_yaml(output)
    print(f"{len(images)} ảnh, {boxes} khung, đọc lại khớp. {output.relative_to(ROOT).as_posix()}")
    print("Bộ này chỉ có train. Muốn train thì phải thêm ảnh val, đừng lấy lại chính các ảnh này làm val.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--format", choices=["coco", "yolo"], required=True)
    parser.add_argument("--labels", choices=["visa", "mine"], default="visa")
    args = parser.parse_args()
    if args.format == "yolo":
        if args.labels == "visa":
            sys.exit("Nhãn VisA sang YOLO: chạy python scripts/prepare_yolo.py")
        export_yolo(my_images())
    elif args.labels == "mine":
        export_coco({"train": my_images()}, "mine")
    else:
        export_coco({part: visa().labeled(part) for part in ("train", "val", "test")}, "visa")


if __name__ == "__main__":
    main()
