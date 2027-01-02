"""Chọn cấu hình B1 cho bảng đã gắn linh kiện và lưu mẫu của từng loại bảng vào models/golden/.

Chỉ dùng tập train. Ảnh tốt của train chia hai phần rời nhau: một phần để học khoảng màu, 80 ảnh để chọn mức báo lỗi.
Quy tắc chọn, đặt trước khi chạy: mức báo lỗi được đặt để 5% trong 80 ảnh tốt bị báo, rồi lấy cấu hình có nhiều
ảnh lỗi được báo đúng chỗ nhất, tính chung 4 loại bảng. Bằng nhau thì lấy cấu hình cần ít ảnh tốt hơn.
"""

import csv
import itertools
import random
import statistics
from dataclasses import replace
from multiprocessing import Pool

import cv2

from _common import ASSEMBLY_DIR, GOLDEN_DIR, VISA_BOARDS, VISA_ROOT, VISA_SPLIT
from aoi.data.visa import BOARDS, load_boxes, load_photos, read_color
from aoi.data.visa_split import load_split_file, photos_in
from aoi.evaluation.coverage import touches
from aoi.inspection.alignment import BoardAligner, load_board_specs, shrink_area
from aoi.inspection.golden_compare import (
    GoldenConfig,
    GoldenModel,
    boxes_from,
    choose_limit,
    learn_range,
    suspicion,
)

SEED = 2024
FALSE_ALARM = 0.05
LIMIT_PHOTOS = 80
GOOD_COUNTS = (25, 100, 300)
TOLERANCES = (0, 4, 8)
GRID = list(itertools.product(GOOD_COUNTS, TOLERANCES))


def tune_board(board):
    """Trả về (số ảnh lỗi, {cấu hình: (số ảnh báo đúng chỗ, số nhãn không chạm, số nhãn, các mức nới khung, model)})."""
    cv2.setNumThreads(1)
    spec, cfg = load_board_specs(VISA_BOARDS)[board], GoldenConfig(padding=0)
    aligner = BoardAligner(read_color(VISA_ROOT / spec.reference))
    area = shrink_area(spec.area)
    train = [p for p in photos_in(load_photos(VISA_ROOT), load_split_file(VISA_SPLIT), "train") if p.board == board]
    good = [p for p in train if p.is_good]
    random.Random(SEED).shuffle(good)
    good = [aligner.align(read_color(VISA_ROOT / p.image)).image for p in good[: LIMIT_PHOTOS + max(GOOD_COUNTS)]]
    for_limit, for_range = good[:LIMIT_PHOTOS], good[LIMIT_PHOTOS:]
    bad = []
    for p in train:
        labels = load_boxes(VISA_ROOT, p)[0]
        if labels:  # bỏ ảnh tốt và ảnh chỉ có loại lỗi không chấm
            photo = read_color(VISA_ROOT / p.image)
            bad.append((aligner.align(photo), (photo.shape[1], photo.shape[0]), labels))

    result = {}
    for count, tolerance in GRID:
        cfg = replace(cfg, tolerance=tolerance)
        model = GoldenModel(*learn_range(for_range[:count], area), area, limit=0.0)
        limit = choose_limit([float(suspicion(g, model, cfg).max()) for g in for_limit], FALSE_ALARM)
        model = replace(model, limit=limit)
        caught = missed = total = 0
        margins = []
        for aligned, size, labels in bad:
            found = boxes_from(suspicion(aligned.image, model, cfg), model, aligned, cfg, size)
            hits = [[f for f in found if touches(label, f)] for label in labels]
            caught += any(hits)
            missed += sum(not h for h in hits)
            total += len(labels)
            for label, h in zip(labels, hits, strict=True):
                if len(h) == 1:
                    margins += [
                        (label.x2 - label.x1 - h[0].x2 + h[0].x1) / 2,
                        (label.y2 - label.y1 - h[0].y2 + h[0].y1) / 2,
                    ]
        result[count, tolerance] = (caught, missed, total, margins, model)
    return len(bad), result


def main() -> None:
    with Pool(4) as pool:
        boards = dict(zip(BOARDS, pool.map(tune_board, BOARDS), strict=True))
    rows = []
    for key in GRID:
        parts = [boards[b][1][key] for b in BOARDS]
        caught, missed, labels = (sum(p[i] for p in parts) for i in range(3))
        margin = statistics.median(m for p in parts for m in p[3])
        rows.append((*key, caught, missed, labels, margin, [p[0] for p in parts]))
    best = max(rows, key=lambda r: (r[2], -r[0]))

    total = sum(boards[b][0] for b in BOARDS)
    folder = ASSEMBLY_DIR / "step1"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "b1_tune.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["good_photos", "tolerance", "bad_photos", "caught", "labels", "missed_touch", "margin"]
            + [f"caught_{b}" for b in BOARDS]
            + ["chosen"]
        )
        for row in rows:
            count, tolerance, caught, missed, labels, margin, by_board = row
            writer.writerow(
                [count, tolerance, total, caught, labels, missed, margin, *by_board, "x" if row is best else ""]
            )
            print(
                f"{count:3} ảnh tốt, bỏ qua lệch {tolerance}: báo đúng chỗ {caught}/{total} ảnh lỗi {by_board}, "
                f"nhãn không chạm {missed}/{labels}, nhãn rộng hơn khung {margin:.1f} px mỗi phía"
            )
    print(f"Chọn: {best[0]} ảnh tốt, tolerance={best[1]}, padding khoảng {best[5]:.1f}")
    for board in BOARDS:
        model = boards[board][1][best[0], best[1]][4]
        model.save(GOLDEN_DIR / f"{board}.npz")
        print(f"  {board}: mức báo lỗi {model.limit:.1f}")


if __name__ == "__main__":
    main()
