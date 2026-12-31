"""Chạy B1 trên một nhóm ảnh và ghi số đo thô.

Script này CỐ Ý không tính precision/recall: phần đó bạn tự viết.
Nó chỉ đếm khung "chạm" nhau (giao nhau ít nhất 1 pixel), chưa xét IoU.
"""

import argparse
import csv
import random
import statistics
import time

import cv2
import numpy as np

from _common import DATA_ROOT, REPORT_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, load_split, read_gray, write_image
from aoi.inspection.template_compare import CompareConfig, find_defects

SEED = 2024
GROUPS = {"tune": (0, 20), "eval": (20, 70)}  # hai nhóm không có ảnh chung


def touches(a, b) -> bool:
    return a.x1 < b.x2 and b.x1 < a.x2 and a.y1 < b.y2 and b.y1 < a.y2


def draw(gray, labels, found):
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    for b in labels:
        cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), (0, 160, 0), 2)
    for b in found:
        cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), (0, 0, 255), 2)
    return image


def main() -> None:
    default = CompareConfig()
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=GROUPS, default="eval")
    parser.add_argument("--open-size", type=int, default=default.open_size)
    parser.add_argument("--merge-size", type=int, default=default.merge_size)
    parser.add_argument("--min-area", type=int, default=default.min_area)
    parser.add_argument("--padding", type=int, default=default.padding)
    parser.add_argument("--no-save", action="store_true", help="chỉ in, không ghi file")
    args = parser.parse_args()
    cfg = CompareConfig(
        open_size=args.open_size,
        merge_size=args.merge_size,
        min_area=args.min_area,
        padding=args.padding,
    )

    pool = load_split(DATA_ROOT, "trainval")
    random.Random(SEED).shuffle(pool)
    samples = pool[slice(*GROUPS[args.group])]

    rows, box_rows, results, times = [], [], [], []
    missed_by_class = dict.fromkeys(CLASS_NAMES, 0)
    total_by_class = dict.fromkeys(CLASS_NAMES, 0)
    find_defects(read_gray(samples[0].test_path), read_gray(samples[0].template_path), cfg)  # chạy nháp
    for s in samples:
        test, template = read_gray(s.test_path), read_gray(s.template_path)
        start = time.perf_counter()
        found = find_defects(test, template, cfg)
        times.append((time.perf_counter() - start) * 1000)

        labels = load_labels(s.label_path)
        missed = [g for g in labels if not any(touches(g, f) for f in found)]
        extra = [f for f in found if not any(touches(g, f) for g in labels)]
        shared = [f for f in found if sum(touches(g, f) for g in labels) > 1]
        for g in labels:
            total_by_class[g.class_id] += 1
        for g in missed:
            missed_by_class[g.class_id] += 1
        rows.append([s.name, len(labels), len(found), len(missed), len(extra), len(shared), f"{times[-1]:.3f}"])
        box_rows += [[s.name, f.x1, f.y1, f.x2, f.y2] for f in found]
        results.append((len(missed) + len(extra) + len(shared), s, labels, found))

    total = [sum(r[i] for r in rows) for i in range(1, 6)]
    lines = [
        f"Nhóm: {args.group}, {len(samples)} cặp ảnh từ trainval, seed {SEED}",
        f"Cấu hình: {cfg}",
        f"Khung nhãn: {total[0]}",
        f"Khung B1 tìm ra: {total[1]}",
        f"Khung nhãn không có khung B1 nào chạm vào: {total[2]}",
        f"Khung B1 không chạm khung nhãn nào: {total[3]}",
        f"Khung B1 chạm từ 2 khung nhãn trở lên: {total[4]}",
        "Nhãn không được chạm, theo loại: "
        + ", ".join(f"{n} {missed_by_class[c]}/{total_by_class[c]}" for c, n in CLASS_NAMES.items()),
        f"Thời gian so mẫu mỗi cặp ảnh (không tính đọc file): trung vị {statistics.median(times):.2f} ms, "
        f"chậm nhất {max(times):.2f} ms",
        "Precision / recall: chưa đo (phần bạn tự viết)",
    ]
    print("\n".join(lines))
    if args.no_save:
        return

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / f"b1_{args.group}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    header = ["name", "labels", "found", "missed_touch", "extra_touch", "shared", "ms"]
    for filename, head, data in (
        (f"b1_{args.group}_per_image.csv", header, rows),
        (f"b1_{args.group}_boxes.csv", ["name", "x1", "y1", "x2", "y2"], box_rows),
    ):
        with open(REPORT_DIR / filename, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([head, *data])

    # 4 ảnh có nhiều điểm bất thường nhất: xanh = nhãn, đỏ = B1
    results.sort(key=lambda r: -r[0])
    tiles = []
    for _, s, labels, found in results[:4]:
        image = draw(read_gray(s.test_path), labels, found)
        cv2.putText(image, s.name, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 0), 2, cv2.LINE_AA)
        tiles.append(cv2.copyMakeBorder(image, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(90, 90, 90)))
    write_image(REPORT_DIR / f"b1_{args.group}_4_anh_kho.png", np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))


if __name__ == "__main__":
    main()
