"""Thử nhiều ngưỡng tin cậy của B2 trên tập val, để Quyền chọn một ngưỡng.

Cần metrics.py (bài tự viết 2). Script chỉ in bảng, không chọn hộ.
"""

import argparse
import csv
import sys

import torch

from _common import DATA_ROOT, MODEL_DIR, STEP2_DIR
from aoi.data.dataset import load_labels, read_gray
from aoi.data.split import load_train_val
from aoi.evaluation.comparison import exercises_ready, score
from aoi.inspection.yolo_detector import keep_confident, open_detector

THRESHOLDS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="v1", help="tên model trong models/")
    args = parser.parse_args()
    if not exercises_ready():
        sys.exit("Chưa đo được: hãy viết src/aoi/evaluation/metrics.py, rồi chạy pytest tests/exercises.")

    device = "0" if torch.cuda.is_available() else "cpu"
    detect = open_detector(MODEL_DIR / f"{args.name}.pt", device, min_confidence=min(THRESHOLDS))
    _, val = load_train_val(DATA_ROOT)
    images = [(load_labels(s.label_path), detect(read_gray(s.test_path), read_gray(s.template_path))) for s in val]

    header = ["threshold", "tp", "fp", "fn", "precision", "recall"]
    rows = []
    print(f"Model {args.name}, {len(val)} ảnh val, khớp khi IoU > 0,33, chỉ chấm vị trí")
    print(f"{'ngưỡng':>7} {'đúng':>6} {'nhầm':>6} {'sót':>6} {'precision':>10} {'recall':>7}")
    for threshold in THRESHOLDS:
        s = score([(labels, keep_confident(found, threshold)) for labels, found in images])
        rows.append([threshold, s.tp, s.fp, s.fn, f"{s.precision:.4f}", f"{s.recall:.4f}"])
        print(f"{threshold:>7} {s.tp:>6} {s.fp:>6} {s.fn:>6} {s.precision:>10.4f} {s.recall:>7.4f}")

    target = STEP2_DIR / args.name / "b2_thresholds_val.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])
    print(f"Đã lưu {target}")


if __name__ == "__main__":
    main()
