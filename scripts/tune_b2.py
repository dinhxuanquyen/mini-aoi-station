"""Thử nhiều ngưỡng tin cậy của B2 trên tập val. Script chỉ in bảng, không chọn hộ."""

import argparse
import csv

from _common import B2_DIR, visa
from _methods import run_b2
from aoi.evaluation.model_check import summarize

THRESHOLDS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
HEADER = ["threshold", "precision", "recall", "bad_images_caught", "bad_images", "good_images_flagged", "good_images"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="v1", help="tên model trong models/")
    args = parser.parse_args()

    results = run_b2(args.name, visa().labeled("val"))
    rows = []
    print(f"Model {args.name}, {len(results)} ảnh val, khớp khi IoU > 0,33, chỉ chấm vị trí")
    print(f"{'ngưỡng':>7} {'precision':>10} {'recall':>7} {'ảnh lỗi bắt được':>18} {'ảnh tốt bị báo':>16}")
    for threshold in THRESHOLDS:
        s = {"threshold": threshold, **summarize(results, threshold)}
        rows.append([round(s[key], 4) for key in HEADER])
        caught = f"{s['bad_images_caught']}/{s['bad_images']}"
        flagged = f"{s['good_images_flagged']}/{s['good_images']}"
        print(f"{threshold:>7} {s['precision']:>10.3f} {s['recall']:>7.3f} {caught:>18} {flagged:>16}")

    target = B2_DIR / args.name / "thresholds_val.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([HEADER, *rows])
    print(f"Đã lưu {target}")


if __name__ == "__main__":
    main()
