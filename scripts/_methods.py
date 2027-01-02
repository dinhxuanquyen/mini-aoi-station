"""Mở B1, B2 và soi cả một tập ảnh, dùng chung cho các script đo."""

import csv
from dataclasses import replace
from multiprocessing import get_context

import cv2

from _common import GOLDEN_DIR, MODEL_DIR, VISA_BOARDS, VISA_ROOT
from aoi.evaluation.model_check import Inspected, inspect_all
from aoi.inspection.inspector import GoldenSetInspector, YoloInspector


def open_b1() -> GoldenSetInspector:
    return GoldenSetInspector(GOLDEN_DIR, VISA_BOARDS, VISA_ROOT)


def _start() -> None:
    global B1
    cv2.setNumThreads(1)
    B1 = open_b1()


def _inspect(image) -> Inspected:
    return inspect_all(B1, [image])[0]


def run_b1(images, timed: int = 40) -> list[Inspected]:
    """Chạy 4 tiến trình cho nhanh. Thời gian được đo lại riêng trên timed ảnh, vì chạy song song thì đo không đúng."""
    # spawn: mở tiến trình mới hoàn toàn. Nhân bản tiến trình đã nạp OpenCV, torch thì có lúc bị treo trên Linux.
    with get_context("spawn").Pool(4, _start) as pool:
        results = pool.map(_inspect, images, chunksize=8)
    step = max(1, len(images) // timed)
    times = [r.ms for r in inspect_all(open_b1(), images[:1] + images[::step])[1:]]
    return [replace(r, ms=times[i % len(times)]) for i, r in enumerate(results)]


def run_b2(name: str, images) -> list[Inspected]:
    import torch

    inspector = YoloInspector(MODEL_DIR / f"{name}.pt", "0" if torch.cuda.is_available() else "cpu")
    return inspect_all(inspector, images[:1] + images)[1:]  # ảnh đầu để làm nóng máy


def save_boxes(results: list[Inspected], path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["name", "failed", "class_id", "confidence", "x1", "y1", "x2", "y2"])
        for r in results:
            rows = [(f.box.class_id, f.confidence, f.box.x1, f.box.y1, f.box.x2, f.box.y2) for f in r.findings]
            writer.writerows((r.image.name, int(r.failed), *row) for row in rows or [("", "", "", "", "", "")])
