"""Xuất nhãn sang COCO hoặc YOLO, rồi đọc ngược lại để chắc là không mất khung nào.

python scripts/export_labels.py --format coco                  # train, val, test của DeepPCB
python scripts/export_labels.py --format coco --labels mine    # nhãn tự vẽ, chỉ ảnh đã duyệt
python scripts/export_labels.py --format yolo --labels mine

Nhãn DeepPCB sang YOLO thì dùng scripts/prepare_yolo.py. Xuất YOLO cần yolo_format.py (bài tự viết 1).
"""

import argparse
import sys

from _common import DATA_ROOT, ROOT
from aoi.data.coco import differences, to_coco, write_coco
from aoi.data.dataset import load_labels, load_split
from aoi.data.labeling import LabelStore, practice_samples
from aoi.data.split import load_train_val
from aoi.data.yolo_format import label_line_to_yolo
from aoi.training.yolo_export import export_split, write_data_yaml, wrong_labels

EXPORT_ROOT = ROOT / "data" / "export"


def my_samples():
    store = LabelStore(practice_samples(DATA_ROOT), ROOT / "data" / "labeling")
    samples = store.approved_samples(EXPORT_ROOT / "mine" / "deeppcb")
    if not samples:
        sys.exit("Chưa có ảnh nào được duyệt ở trang Gán nhãn.")
    return samples


def finish(wrong: list[str]) -> None:
    if wrong:
        sys.exit(f"Nhãn đọc lại KHÔNG khớp ở {len(wrong)} ảnh, ví dụ: {', '.join(wrong[:5])}. Đừng dùng bản xuất này.")


def export_coco(splits: dict, folder) -> None:
    for split, samples in splits.items():
        target = EXPORT_ROOT / folder / "coco" / f"instances_{split}.json"
        data = to_coco(samples, DATA_ROOT, f"Mini AOI Factory, {folder}, {split}")
        write_coco(data, target)
        finish(differences(samples, DATA_ROOT, target))
        original = sum(len(load_labels(s.label_path)) for s in samples)
        print(f"{split}: {len(samples)} ảnh, {original} khung, đọc lại khớp. {target.relative_to(ROOT).as_posix()}")
    print(f"Đường dẫn ảnh trong file tính từ {DATA_ROOT.relative_to(ROOT).as_posix()}")


def export_yolo(samples) -> None:
    try:
        label_line_to_yolo("0 0 640 640 1", 640, 640)
    except NotImplementedError:
        sys.exit("Chưa xuất YOLO được: hãy viết src/aoi/data/yolo_format.py, rồi chạy pytest tests/exercises.")
    output = EXPORT_ROOT / "mine" / "yolo"
    boxes = export_split(samples, output, "train", label_line_to_yolo)
    finish(wrong_labels(samples, output, "train"))
    write_data_yaml(output)
    print(f"{len(samples)} ảnh, {boxes} khung, đọc lại khớp. {output.relative_to(ROOT).as_posix()}")
    print("Bộ này chỉ có train. Muốn train thì phải thêm ảnh val, đừng lấy lại chính các ảnh này làm val.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--format", choices=["coco", "yolo"], required=True)
    parser.add_argument("--labels", choices=["deeppcb", "mine"], default="deeppcb")
    args = parser.parse_args()

    if args.format == "yolo":
        if args.labels == "deeppcb":
            sys.exit("Nhãn DeepPCB sang YOLO: chạy python scripts/prepare_yolo.py")
        export_yolo(my_samples())
    elif args.labels == "mine":
        export_coco({"train": my_samples()}, "mine")
    else:
        train, val = load_train_val(DATA_ROOT)
        export_coco({"train": train, "val": val, "test": load_split(DATA_ROOT, "test")}, "deeppcb")


if __name__ == "__main__":
    main()
