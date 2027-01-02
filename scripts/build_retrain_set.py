"""Ghép ảnh máy làm sai, đã được QC sửa nhãn, vào tập train để train lại.

python scripts/build_retrain_set.py --name vong1
python scripts/train_yolo.py --name v2 --data data/retrain/vong1/data.yaml

Giả lập nhà máy có loại lỗi mới: train một model chưa từng học loại 6, rồi để QC gặp loại đó.

python scripts/build_retrain_set.py --name thieu-loai-6 --hide-class 6 --no-qc
"""

import argparse
import sys

from _common import ROOT

sys.path.insert(0, str(ROOT / "backend"))

from aoi.data.dataset import CLASS_NAMES, Box, LabeledImage
from aoi.training.retrain import LeakError, build_round
from aoi.training.yolo_export import pick_training
from app.core.config import load_settings
from app.db import retrain
from app.db.connection import Database

# Giống scripts/prepare_yolo.py, để model mới chỉ khác model cũ ở phần ảnh QC thêm vào.
GOOD_PER_BOARD, SEED = 45, 2024


def qc_images(settings) -> tuple[list[LabeledImage], int]:
    """Ảnh sai đã đủ nhãn, và số ảnh phải bỏ lại vì QC chưa chọn loại lỗi."""
    with Database(settings.db_path).connect() as db:
        rows = retrain.wrong_images(db)
        images = [
            LabeledImage(
                name=f"{r['serial']}_{r['row']}-{r['col']}",
                path=settings.station_dir / r["file"],
                board=r["board_type"],
                boxes=tuple(Box(*box) for box in retrain.true_boxes(db, r["id"])),
                source_name=r["source_name"],
            )
            for r in rows
            if r["ready"]
        ]
    return images, len(rows) - len(images)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="tên bộ dữ liệu, ví dụ vong1")
    parser.add_argument("--hide-class", type=int, choices=list(CLASS_NAMES), help="bỏ nhãn của một loại lỗi")
    parser.add_argument("--no-qc", action="store_true", help="chỉ dùng ảnh train gốc")
    args = parser.parse_args()

    settings = load_settings()
    data = settings.data
    added, skipped = ([], 0) if args.no_qc else qc_images(settings)
    if not added and not args.no_qc:
        sys.exit("Chưa có ảnh sai nào đủ nhãn. Vào trang QC, xem xong vài ảnh và chọn loại lỗi cho từng khung.")
    try:
        summary = build_round(
            ROOT / "data" / "retrain" / args.name,
            pick_training(data.labeled("train"), GOOD_PER_BOARD, SEED),
            added,
            data.labeled("compare"),
            data.labeled("test"),
            args.hide_class,
        )
    except (FileExistsError, LeakError) as error:
        sys.exit(str(error))

    print(f"Ảnh train gốc: {summary.base_images}")
    print(
        f"Ảnh QC thêm vào: {summary.added_images} (bỏ {summary.duplicate_images} ảnh trùng, {skipped} ảnh thiếu loại)"
    )
    print(f"Ảnh val để chọn epoch: {summary.val_images}, không có ảnh hàng sản xuất")
    print(f"Tổng khung trong tập train: {summary.boxes}")
    print("Đã kiểm tra: không có ảnh test và không có ảnh dùng để so model trong tập train.")
    print(
        f"\nTrain tiếp bằng:\n  python scripts/train_yolo.py --name <tên> --data {summary.data_yaml.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
