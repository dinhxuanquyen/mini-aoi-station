"""Bảng so B1 với B2: precision, recall, thời gian, báo nhầm trên bảng ĐẠT giả lập.

python scripts/compare_methods.py --name v1 --conf 0.25                # xem trên tập val
python scripts/compare_methods.py --name v1 --conf 0.25 --split test   # chấm lần cuối, chỉ chạy khi đã chốt

Thay 0.25 bằng ngưỡng đã chọn từ tune_b2.py. Cần metrics.py (bài tự viết 2).
"""

import argparse
import platform
import statistics
import sys
import time

import numpy as np
import torch

from _common import DATA_ROOT, MODEL_DIR, STEP2_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, load_split, read_gray
from aoi.data.split import load_train_val
from aoi.evaluation.comparison import exercises_ready, score, score_by_class
from aoi.inspection.template_compare import find_defects
from aoi.inspection.yolo_detector import keep_confident, open_detector
from aoi.simulation.good_board import make_good_board

SEED = 2024
WARM_UP = 3


def run(inspect, pairs):
    """Soi mọi cặp (ảnh, mẫu). Trả về khung của từng ảnh và thời gian trung vị, tính bằng ms."""
    for test, template in pairs[:WARM_UP]:
        inspect(test, template)
    found, times = [], []
    for test, template in pairs:
        start = time.perf_counter()
        found.append(inspect(test, template))
        times.append((time.perf_counter() - start) * 1000)
    return found, statistics.median(times)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="v1", help="tên model trong models/")
    parser.add_argument("--conf", type=float, required=True, help="ngưỡng tin cậy đã chọn trên tập val")
    parser.add_argument("--split", choices=["val", "test"], default="val")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not exercises_ready():
        sys.exit("Chưa đo được: hãy viết src/aoi/evaluation/metrics.py, rồi chạy pytest tests/exercises.")

    samples = load_split(DATA_ROOT, "test") if args.split == "test" else load_train_val(DATA_ROOT)[1]
    pairs = [(read_gray(s.test_path), read_gray(s.template_path)) for s in samples]
    labels = [load_labels(s.label_path) for s in samples]
    rng = np.random.default_rng(SEED)
    good = [(make_good_board(template, rng), template) for _, template in pairs]

    methods = {"B1 so mẫu (CPU)": find_defects}
    devices = {"CPU": "cpu", "GPU": "0"} if torch.cuda.is_available() else {"CPU": "cpu"}
    for label, device in devices.items():
        detect = open_detector(MODEL_DIR / f"{args.name}.pt", device, min_confidence=args.conf)
        methods[f"B2 YOLO ({label})"] = lambda test, template, d=detect: keep_confident(d(test, template), args.conf)

    lines = [
        f"# So B1 với B2 trên tập {args.split}",
        "",
        f"{len(samples)} ảnh, model `{args.name}`, ngưỡng tin cậy {args.conf}. Khớp khi IoU > 0,33, chỉ chấm vị trí.",
        "",
        "| Cách kiểm tra | Precision | Recall | Đúng | Báo nhầm | Bỏ sót | Thời gian | Bảng ĐẠT giả lập bị báo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    results = {}
    for name, inspect in methods.items():
        found, ms = run(inspect, pairs)
        results[name] = list(zip(labels, found, strict=True))
        s = score(results[name])
        false_boards = sum(bool(inspect(*pair)) for pair in good)
        lines.append(
            f"| {name} | {s.precision:.4f} | {s.recall:.4f} | {s.tp} | {s.fp} | {s.fn} "
            f"| {ms:.1f} ms | {false_boards} / {len(good)} |"
        )

    b1 = score_by_class(next(iter(results.values())), same_class=False)
    b2 = score_by_class(list(results.values())[-1], same_class=True)
    lines += [
        "",
        "Theo loại lỗi. Với B2, đoán sai loại cũng tính là sai. B1 không biết loại nên chỉ có recall.",
        "",
        "| Loại | Số nhãn | B1 recall | B2 precision | B2 recall |",
        "|---|---|---|---|---|",
    ]
    for c, name in CLASS_NAMES.items():
        count = b2[c].tp + b2[c].fn
        lines.append(f"| {name} | {count} | {b1[c].recall:.4f} | {b2[c].precision:.4f} | {b2[c].recall:.4f} |")
    gpu = f", GPU {torch.cuda.get_device_name(0)}" if torch.cuda.is_available() else ""
    lines += [
        "",
        f"Thời gian là trung vị mỗi ảnh, không tính đọc file, bỏ {WARM_UP} ảnh đầu. "
        f"Máy {platform.system()}, {platform.processor() or platform.machine()}{gpu}.",
        "Bảng ĐẠT là ảnh mẫu được làm lệch và nhiễu bằng máy tính, không phải ảnh chụp thật.",
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    target = STEP2_DIR / args.name / f"b1_vs_b2_{args.split}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"Đã lưu {target}")


if __name__ == "__main__":
    main()
