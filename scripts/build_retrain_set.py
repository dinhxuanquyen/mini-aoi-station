"""Ghép ảnh máy làm sai, đã được QC sửa nhãn, vào 800 ảnh train để train lại.

python scripts/build_retrain_set.py --name vong1
python scripts/train_yolo.py --name v2 --data data/retrain/vong1/data.yaml

Giả lập nhà máy có loại lỗi mới: train một model chưa từng học loại 6, rồi để QC gặp loại đó.

python scripts/build_retrain_set.py --name thieu-loai-6 --hide-class 6 --no-qc
"""

import argparse
import sys

from _common import ROOT

sys.path.insert(0, str(ROOT / "backend"))

from aoi.data.dataset import CLASS_NAMES, Box, load_split
from aoi.data.split import board_group, load_train_val
from aoi.data.yolo_format import label_line_to_yolo
from aoi.training.retrain import LabeledImage, LeakError, build_round
from app.core.config import load_settings
from app.db import retrain
from app.db.connection import Database


def qc_images(settings) -> tuple[list[LabeledImage], int]:
    """Ảnh sai đã đủ nhãn, và số ảnh phải bỏ lại vì QC chưa chọn loại lỗi."""
    with Database(settings.db_path).connect() as db:
        rows = retrain.wrong_images(db)
        images = [
            LabeledImage(
                name=f"{r['serial']}_{r['row']}-{r['col']}",
                path=settings.station_dir / r["file"],
                source_name=r["source_name"],
                boxes=tuple(Box(*box) for box in retrain.true_boxes(db, r["id"])),
            )
            for r in rows
            if r["ready"]
        ]
    return images, len(rows) - len(images)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="tên bộ dữ liệu, ví dụ vong1")
    parser.add_argument("--hide-class", type=int, choices=list(CLASS_NAMES), help="bỏ nhãn của một loại lỗi")
    parser.add_argument("--no-qc", action="store_true", help="chỉ dùng 800 ảnh train gốc")
    args = parser.parse_args()
    try:
        label_line_to_yolo("0 0 640 640 1", 640, 640)
    except NotImplementedError:
        sys.exit("Chưa đổi được nhãn: hãy viết src/aoi/data/yolo_format.py trước.")

    settings = load_settings()
    train, val = load_train_val(settings.data_root)
    added, skipped = ([], 0) if args.no_qc else qc_images(settings)
    if not added and not args.no_qc:
        sys.exit("Chưa có ảnh sai nào đủ nhãn. Vào trang QC, xem xong vài ảnh và chọn loại lỗi cho từng khung.")
    try:
        summary = build_round(
            ROOT / "data" / "retrain" / args.name,
            train,
            added,
            [s for s in val if board_group(s) not in settings.line.production_groups],
            load_split(settings.data_root, "test"),
            label_line_to_yolo,
            args.hide_class,
        )
    except (FileExistsError, LeakError) as error:
        sys.exit(str(error))

    print(f"Ảnh train gốc: {summary.base_images}")
    print(
        f"Ảnh QC thêm vào: {summary.added_images} (bỏ {summary.duplicate_images} ảnh trùng, {skipped} ảnh thiếu loại)"
    )
    print(f"Ảnh val để chọn epoch: {summary.val_images}, không có nhóm hàng sản xuất")
    print(f"Tổng khung trong tập train: {summary.boxes}")
    print("Đã kiểm tra: không có ảnh test và không có ảnh dùng để so model trong tập train.")
    print(
        f"\nTrain tiếp bằng:\n  python scripts/train_yolo.py --name <tên> --data {summary.data_yaml.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
