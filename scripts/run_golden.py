"""Đo B1 cho bảng đã gắn linh kiện trên tập val. Chạy scripts/tune_golden.py trước.

Script này CỐ Ý không tính precision/recall: phần đó Quyền tự viết trong src/aoi/evaluation/metrics.py.
Ở đây chỉ đếm khung "chạm" nhau, xem coverage.py. Khi đếm thì chưa nới khung, để khung không chạm hộ nhãn.
Khung đã nới, dùng để chấm sau này, nằm trong b1_eval_boxes.csv.
"""

import csv
import platform
import statistics
import time
from collections import Counter, defaultdict
from dataclasses import replace
from multiprocessing import Pool

import cv2
import numpy as np

from _common import ASSEMBLY_DIR, GOLDEN_DIR, VISA_BOARDS, VISA_ROOT, VISA_SPLIT
from aoi.data.dataset import Box, write_image
from aoi.data.defect_names import ASSEMBLY_NAMES
from aoi.data.visa import BOARDS, load_boxes, load_photos, read_color
from aoi.data.visa_split import load_split_file, photos_in
from aoi.evaluation.coverage import untouched
from aoi.inspection.alignment import AlignmentError, load_board_specs
from aoi.inspection.golden_compare import GoldenConfig, GoldenInspector, GoldenModel

FOLDER = ASSEMBLY_DIR / "step1"
RAW = replace(GoldenConfig(), padding=0)
TIMED_PHOTOS = 10  # mỗi loại bảng


def load_inspector(board: str) -> GoldenInspector:
    spec = load_board_specs(VISA_BOARDS)[board]
    return GoldenInspector(read_color(VISA_ROOT / spec.reference), GoldenModel.load(GOLDEN_DIR / f"{board}.npz"), RAW)


def start_worker() -> None:
    global INSPECTORS
    cv2.setNumThreads(1)
    INSPECTORS = {board: load_inspector(board) for board in BOARDS}


def inspect(photo):
    try:
        return INSPECTORS[photo.board].find(read_color(VISA_ROOT / photo.image))
    except AlignmentError:
        return None


def padded(box: Box, amount: int, width: int, height: int) -> Box:
    return Box(
        max(0, box.x1 - amount), max(0, box.y1 - amount), min(width, box.x2 + amount), min(height, box.y2 + amount)
    )


def measure_time(photos) -> list[float]:
    times = []
    for board in BOARDS:
        inspector = load_inspector(board)
        images = [read_color(VISA_ROOT / p.image) for p in photos if p.board == board][: TIMED_PHOTOS + 1]
        for i, image in enumerate(images):
            start = time.perf_counter()
            inspector.find(image)
            if i:  # ảnh đầu để làm nóng máy
                times.append((time.perf_counter() - start) * 1000)
    return times


def draw(photo, labels, found) -> np.ndarray:
    """Xanh lá: nhãn. Đỏ: khung B1."""
    image = read_color(VISA_ROOT / photo.image)
    for boxes, color in ((labels, (0, 220, 0)), (found, (0, 0, 255))):
        for b in boxes:
            cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), color, 4)
    cv2.putText(image, photo.name, (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 255, 255), 3, cv2.LINE_AA)
    return cv2.resize(image, (800, 600), interpolation=cv2.INTER_AREA)


def sheet(rows) -> np.ndarray:
    tiles = [draw(*row) for row in rows[:4]]
    tiles += [np.zeros_like(tiles[0])] * (4 - len(tiles))
    return np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])


def main() -> None:
    photos = photos_in(load_photos(VISA_ROOT), load_split_file(VISA_SPLIT), "val")
    with Pool(4, start_worker) as pool:
        results = pool.map(inspect, photos, chunksize=8)

    good, flagged, bad, caught, extra_on_bad = Counter(), Counter(), Counter(), Counter(), 0
    total, missed = defaultdict(Counter), defaultdict(Counter)
    failed, skipped, image_rows, box_rows, false_alarms, misses = [], 0, [], [], [], []
    for photo, found in zip(photos, results, strict=True):
        if found is None:
            failed.append(photo.name)
            continue
        labels, ignored = load_boxes(VISA_ROOT, photo)
        if not photo.is_good and not labels:
            skipped += 1  # chỉ có loại lỗi không chấm
            continue
        height, width = read_color(VISA_ROOT / photo.image).shape[:2]
        lost, extra = untouched(labels, found), untouched(found, labels + ignored)
        image_rows.append([photo.name, int(photo.is_good), len(labels), len(found), len(lost), len(extra)])
        box_rows += [
            [photo.name, b.x1, b.y1, b.x2, b.y2]
            for b in (padded(f, GoldenConfig().padding, width, height) for f in found)
        ]
        if photo.is_good:
            good[photo.board] += 1
            flagged[photo.board] += bool(found)
            if found:
                false_alarms.append((photo, labels, found))
            continue
        bad[photo.board] += 1
        caught[photo.board] += len(lost) < len(labels)
        extra_on_bad += len(extra)
        for b in labels:
            total[b.class_id][photo.board] += 1
        for b in lost:
            missed[b.class_id][photo.board] += 1
        if len(lost) == len(labels):
            misses.append((photo, labels, found))

    times = measure_time(photos)
    label_count, lost_count = sum(r[2] for r in image_rows), sum(r[4] for r in image_rows)
    text = "\n".join(
        [
            f"Ảnh val: {good.total()} tốt, {bad.total()} lỗi. Không căn được: {len(failed)} {failed}. "
            f"Bỏ qua vì chỉ có loại lỗi không chấm: {skipped}",
            f"Cấu hình: {GoldenConfig()}",
            f"Ảnh TỐT bị báo lỗi: {flagged.total()}/{good.total()} ("
            + ", ".join(f"{b} {flagged[b]}/{good[b]}" for b in BOARDS)
            + ")",
            f"Ảnh LỖI được báo đúng ít nhất một chỗ: {caught.total()}/{bad.total()} ("
            + ", ".join(f"{b} {caught[b]}/{bad[b]}" for b in BOARDS)
            + ")",
            f"Khung nhãn không có khung B1 nào chạm vào: {lost_count}/{label_count}",
            "  theo loại: "
            + ", ".join(f"{n.en} {missed[i].total()}/{total[i].total()}" for i, n in ASSEMBLY_NAMES.items()),
            f"Khung B1 trên ảnh lỗi không chạm nhãn nào: {extra_on_bad}",
            f"Thời gian mỗi ảnh, không tính đọc file: trung vị {statistics.median(times):.0f} ms, "
            f"chậm nhất {max(times):.0f} ms, máy {platform.system()} {platform.machine()}, chỉ CPU",
            "Precision / recall: chưa đo (chờ Quyền viết src/aoi/evaluation/metrics.py)",
        ]
    )
    print(text)
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / "b1_eval.txt").write_text(text + "\n", encoding="utf-8")
    for name, header, rows in (
        ("b1_eval_per_image.csv", ["name", "good", "labels", "found", "missed_touch", "extra_touch"], image_rows),
        ("b1_eval_boxes.csv", ["name", "x1", "y1", "x2", "y2"], box_rows),
    ):
        with open(FOLDER / name, "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows([header, *rows])
    if false_alarms:
        write_image(FOLDER / "b1_bao_nham.jpg", sheet(false_alarms[:: max(1, len(false_alarms) // 4)]))
    if misses:
        write_image(FOLDER / "b1_bo_sot.jpg", sheet(misses))


if __name__ == "__main__":
    main()
