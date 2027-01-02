"""Train B2. Chạy thử trước, rồi mới train thật:

python scripts/train_yolo.py --smoke      # 2 epoch trên 5% ảnh, chỉ để biết máy chạy được
python scripts/train_yolo.py --name v1    # train thật, lưu vào models/v1.pt
python scripts/train_yolo.py --name v1 --resume   # train tiếp nếu máy tắt giữa chừng
"""

import argparse
import json
import platform
import shutil
import sys
import time
from pathlib import Path

import torch
import ultralytics
from ultralytics.utils import YAML

from _common import B2_DIR, MODEL_DIR, ROOT, YOLO_ROOT

CONFIG = ROOT / "configs" / "train_yolo.yaml"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="v1", help="tên lần train, ví dụ v1")
    parser.add_argument(
        "--data", type=Path, default=YOLO_ROOT / "data.yaml", help="bộ dữ liệu khác, ví dụ khi train lại"
    )
    parser.add_argument("--config", type=Path, default=CONFIG, help="file cấu hình khác, khi thử nghiệm")
    parser.add_argument("--epochs", type=int, help="thay số epoch trong file cấu hình, ví dụ khi chỉ có CPU")
    parser.add_argument("--imgsz", type=int, help="thay kích thước ảnh trong file cấu hình, ví dụ 960")
    parser.add_argument("--resume", action="store_true", help="train tiếp lần --name đang dở (máy tắt giữa chừng)")
    parser.add_argument("--smoke", action="store_true", help="chạy thử nhanh, kết quả không dùng để đánh giá")
    parser.add_argument("--cpu", action="store_true", help="chấp nhận train bằng CPU, rất chậm")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = args.data.resolve()
    if not data.exists():
        sys.exit("Chưa có dữ liệu YOLO. Chạy python scripts/prepare_yolo.py trước.")
    if not torch.cuda.is_available() and not (args.cpu or args.smoke):
        sys.exit("PyTorch không thấy GPU nên tôi dừng lại. Xem docs/training.md, hoặc thêm --cpu nếu vẫn muốn chạy.")

    name = "smoke" if args.smoke else args.name
    target = MODEL_DIR / f"{name}.pt"
    if target.exists() and not args.smoke:
        sys.exit(f"Đã có {target}. Đặt tên khác bằng --name để không ghi đè model cũ.")

    config = YAML.load(args.config)
    if args.epochs:
        config["epochs"] = args.epochs
    if args.imgsz:
        config["imgsz"] = args.imgsz
    if args.smoke:
        config |= {"epochs": 2, "fraction": 0.05}
    device = 0 if torch.cuda.is_available() else "cpu"

    MODEL_DIR.mkdir(exist_ok=True)
    options = {k: v for k, v in config.items() if k != "model"}
    weights = MODEL_DIR / config["model"]  # chưa có thì Ultralytics tự tải về đây
    if args.resume:
        weights = ROOT / "runs" / name / "weights" / "last.pt"
        if not weights.exists():
            sys.exit(f"Không có gì để train tiếp: thiếu {weights}")
        options = {"resume": True}  # Ultralytics tự đọc lại cấu hình cũ từ last.pt
    model = ultralytics.YOLO(str(weights))
    start = time.perf_counter()
    model.train(data=str(data), device=device, project=str(ROOT / "runs"), name=name, exist_ok=args.smoke, **options)
    minutes = (time.perf_counter() - start) / 60

    run_dir = model.trainer.save_dir
    shutil.copyfile(model.trainer.best, target)
    if args.smoke:
        print(f"Chạy thử xong sau {minutes:.1f} phút. Số đo lần này không có ý nghĩa.")
        return

    report = B2_DIR / name
    report.mkdir(parents=True, exist_ok=True)
    # Đường học: loss và mAP theo từng epoch. Ảnh là .svg hoặc .png tùy phiên bản Ultralytics.
    for file in run_dir.glob("results.*"):
        shutil.copyfile(file, report / file.name)
    record = {
        "config": config,
        "data": data.relative_to(ROOT).as_posix() if data.is_relative_to(ROOT) else data.name,
        "minutes": round(minutes, 1),  # nếu resumed là true thì chỉ tính phần chạy tiếp
        "resumed": args.resume,
        "device": torch.cuda.get_device_name(0) if device == 0 else f"CPU {platform.machine()}",
        "torch": torch.__version__,
        "ultralytics": ultralytics.__version__,
        "python": platform.python_version(),
    }
    (report / "train.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Xong sau {minutes:.1f} phút. Model: {target}. Mở ảnh results trong {report} để đọc đường học.")


if __name__ == "__main__":
    main()
