"""Dò cấu hình B1 trên 100 ảnh lấy từ tập train. Không đụng tới val và test.

Quy tắc chọn, đặt trước khi chạy: trong các cấu hình chạm được ít nhất 95% khung nhãn,
lấy cấu hình có ít khung thừa nhất. Ưu tiên không bỏ sót vì lọt lỗi tốn kém hơn báo nhầm.
"""

import csv
import itertools
import random
import statistics
from multiprocessing import Pool

import cv2

from _common import DATA_ROOT, REPORT_DIR
from aoi.data.dataset import load_labels, read_gray
from aoi.data.split import load_train_val
from aoi.evaluation.coverage import touches, untouched
from aoi.inspection.template_compare import CompareConfig, find_defects

SEED = 2024
COUNT = 100
MIN_TOUCHED = 0.95
# padding = 0 để đếm theo đúng vùng khác mẫu, khung nới rộng không "chạm hộ" nhãn.
GRID = [
    CompareConfig(max_shift=shift, edge_tolerance=edge, open_size=opening, min_area=area, padding=0)
    for shift, edge, opening, area in itertools.product((0, 4), (0, 1), (3, 5), (5, 10, 20, 40))
]


def evaluate(sample):
    """Với mỗi cấu hình: số khung tìm ra, nhãn không được chạm, khung thừa, phần nhãn rộng hơn khung."""
    cv2.setNumThreads(1)
    test, template = read_gray(sample.test_path), read_gray(sample.template_path)
    labels = load_labels(sample.label_path)
    result = []
    for cfg in GRID:
        found = find_defects(test, template, cfg)
        margins = []
        for label in labels:
            hits = [f for f in found if touches(label, f)]
            if len(hits) == 1:
                margins.append((label.x2 - label.x1 - hits[0].x2 + hits[0].x1) / 2)
                margins.append((label.y2 - label.y1 - hits[0].y2 + hits[0].y1) / 2)
        result.append((len(found), len(untouched(labels, found)), len(untouched(found, labels)), margins))
    return len(labels), result


def main() -> None:
    train, _ = load_train_val(DATA_ROOT)
    samples = random.Random(SEED).sample(train, COUNT)
    with Pool(4) as pool:
        results = pool.map(evaluate, samples)

    total = sum(n for n, _ in results)
    rows = []
    for i, cfg in enumerate(GRID):
        found, missed, extra = (sum(r[i][k] for _, r in results) for k in range(3))
        margin = statistics.median(m for _, r in results for m in r[i][3])
        rows.append((cfg, found, missed, extra, margin))
    passed = [r for r in rows if r[2] <= (1 - MIN_TOUCHED) * total]
    best = min(passed, key=lambda r: (r[3], r[2]))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORT_DIR / "b1_tune.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "max_shift edge_tolerance open_size min_area labels found missed_touch extra_touch margin chosen".split()
        )
        for row in rows:
            cfg, *numbers, margin = row
            writer.writerow(
                [cfg.max_shift, cfg.edge_tolerance, cfg.open_size, cfg.min_area]
                + [total, *numbers, margin, "x" if row is best else ""]
            )
    for cfg, found, missed, extra, margin in sorted(rows, key=lambda r: r[3]):
        print(
            f"shift={cfg.max_shift} edge={cfg.edge_tolerance} open={cfg.open_size} area={cfg.min_area:2}: "
            f"nhãn {total}, tìm ra {found}, không chạm {missed}, thừa {extra}, nhãn rộng hơn {margin:.1f} px mỗi phía"
        )
    print("Chọn:", best[0], f"và padding khoảng {best[4]:.1f}")


if __name__ == "__main__":
    main()
