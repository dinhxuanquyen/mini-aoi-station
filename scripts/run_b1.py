"""Đo B1 trên 50 ảnh lấy từ tập val và trên 50 bảng ĐẠT giả lập.

Script này CỐ Ý không tính precision/recall: phần đó Quyền tự viết trong
src/aoi/evaluation/metrics.py. Ở đây chỉ đếm khung "chạm" nhau, xem coverage.py.
"""

import csv
import platform
import random
import statistics
import time

import cv2
import numpy as np

from _common import DATA_ROOT, REPORT_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, read_gray, write_image
from aoi.data.split import board_group, load_train_val
from aoi.evaluation.coverage import touches, untouched
from aoi.inspection.template_compare import CompareConfig, find_defects
from aoi.simulation.good_board import make_good_board

SEED = 2024
COUNT = 50
WARM_UP = 3


def timed(test, template, cfg):
    start = time.perf_counter()
    found = find_defects(test, template, cfg)
    return found, (time.perf_counter() - start) * 1000


def save_csv(name, header, rows):
    with open(REPORT_DIR / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def draw(gray, labels, found, title):
    """Xanh lá: nhãn. Đỏ: khung B1."""
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    for boxes, color in ((labels, (0, 160, 0)), (found, (0, 0, 255))):
        for b in boxes:
            cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), color, 2)
    cv2.putText(image, title, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 0), 2, cv2.LINE_AA)
    return cv2.copyMakeBorder(image, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(90, 90, 90))


def main() -> None:
    cfg = CompareConfig()
    _, val = load_train_val(DATA_ROOT)
    samples = random.Random(SEED).sample(val, COUNT)
    for s in samples[:WARM_UP]:
        find_defects(read_gray(s.test_path), read_gray(s.template_path), cfg)

    image_rows, box_rows, results, times = [], [], [], []
    missed_by_class = dict.fromkeys(CLASS_NAMES, 0)
    total_by_class = dict.fromkeys(CLASS_NAMES, 0)
    for s in samples:
        test = read_gray(s.test_path)
        found, ms = timed(test, read_gray(s.template_path), cfg)
        labels = load_labels(s.label_path)
        missed, extra = untouched(labels, found), untouched(found, labels)
        shared = [f for f in found if sum(touches(f, label) for label in labels) > 1]
        for label in labels:
            total_by_class[label.class_id] += 1
        for label in missed:
            missed_by_class[label.class_id] += 1
        times.append(ms)
        image_rows.append([s.name, board_group(s), len(labels), len(found), len(missed), len(extra), len(shared)])
        box_rows += [[s.name, f.x1, f.y1, f.x2, f.y2] for f in found]
        results.append((len(missed) + len(extra), s.name, test, labels, found))

    rng = np.random.default_rng(SEED)
    good_rows = []
    for s in samples:
        template = read_gray(s.template_path)
        good_rows.append([s.name, len(find_defects(make_good_board(template, rng), template, cfg))])
    false_boards = sum(n > 0 for _, n in good_rows)

    labels, found, missed, extra, shared = (sum(r[i] for r in image_rows) for i in range(2, 7))
    by_class = ", ".join(f"{name} {missed_by_class[c]}/{total_by_class[c]}" for c, name in CLASS_NAMES.items())
    text = "\n".join(
        [
            f"Ảnh: {COUNT} cặp từ tập val (nhóm bảng mạch không dùng để dò cấu hình), seed {SEED}",
            f"Cấu hình: {cfg}",
            f"Khung nhãn: {labels}",
            f"Khung B1 tìm ra: {found}",
            f"Khung nhãn không có khung B1 nào chạm vào: {missed}",
            f"  theo loại: {by_class}",
            f"Khung B1 không chạm khung nhãn nào: {extra}",
            f"Khung B1 chạm từ 2 khung nhãn trở lên: {shared}",
            f"Số ảnh có ít nhất 1 khung thừa: {sum(r[5] > 0 for r in image_rows)}/{COUNT}",
            f"Bảng ĐẠT GIẢ LẬP bị báo lỗi: {false_boards}/{COUNT}, tổng {sum(n for _, n in good_rows)} khung",
            f"Thời gian mỗi cặp ảnh, không tính đọc file: trung vị {statistics.median(times):.1f} ms, "
            f"chậm nhất {max(times):.1f} ms, máy {platform.system()} {platform.machine()}, chỉ CPU",
            "Precision / recall: chưa đo (chờ Quyền viết src/aoi/evaluation/metrics.py)",
        ]
    )
    print(text)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "b1_eval.txt").write_text(text + "\n", encoding="utf-8")
    save_csv(
        "b1_eval_per_image.csv",
        ["name", "group", "labels", "found", "missed_touch", "extra_touch", "shared"],
        image_rows,
    )
    save_csv("b1_eval_boxes.csv", ["name", "x1", "y1", "x2", "y2"], box_rows)
    save_csv("b1_good_boards_simulated.csv", ["template", "false_boxes"], good_rows)

    results.sort(key=lambda r: -r[0])
    tiles = [draw(test, labels, found, name) for _, name, test, labels, found in results[:4]]
    write_image(REPORT_DIR / "b1_4_anh_kho.png", np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))


if __name__ == "__main__":
    main()
