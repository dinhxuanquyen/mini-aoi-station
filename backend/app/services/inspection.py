"""Kiểm tra từng ảnh nhỏ, rồi gộp thành kết quả cả bảng."""

import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import read_gray
from aoi.inspection.decision import BoxAction, Thresholds, Verdict
from aoi.inspection.finding import Finding
from aoi.inspection.inspector import Inspector
from app.db import boards
from app.services.decisions import Decision, call_rule


@dataclass(frozen=True)
class ImageResult:
    findings: list[Finding] = field(default_factory=list)
    problem: str | None = None
    brightness: float | None = None
    duration_ms: float | None = None

    def decide(self, thresholds: Thresholds) -> Decision:
        if self.problem:  # không soi được thì không được phép ĐẠT
            return Decision(Verdict.REVIEW)
        return call_rule("decide_image", self.findings, thresholds)


def try_read(path: Path | None) -> np.ndarray | None:
    try:
        return read_gray(path) if path else None
    except (OSError, ValueError, cv2.error):
        return None


def inspect_image(inspector: Inspector, image_path: Path, template_path: Path | None) -> ImageResult:
    image = try_read(image_path)
    if image is None:
        return ImageResult(problem="bad_image")
    brightness = round(float(image.mean()), 1)
    template = None
    if inspector.needs_template:
        template = try_read(template_path)
        if template is None:
            return ImageResult(problem="no_template", brightness=brightness)
        if template.shape != image.shape:
            return ImageResult(problem="size_mismatch", brightness=brightness)
    start = time.perf_counter()
    findings = inspector.find(image, template)
    duration = round((time.perf_counter() - start) * 1000, 2)
    return ImageResult(findings, None, brightness, duration)


def save_result(
    db: sqlite3.Connection, image_id: int, model_id: int, thresholds: Thresholds, result: ImageResult
) -> None:
    decided = result.decide(thresholds)
    boards.add_inspection(
        db,
        result.findings,
        image_id=image_id,
        model_version_id=model_id,
        review_from=thresholds.review_from,
        fail_from=thresholds.fail_from,
        verdict=decided.verdict,
        problem=result.problem,
        note=decided.note,
        brightness=result.brightness,
        duration_ms=result.duration_ms,
    )


def image_after_qc(db: sqlite3.Connection, image: sqlite3.Row) -> Decision:
    """Kết quả hiện tại của một ảnh: QC đã xem thì theo QC, chưa xem thì theo máy."""
    reviews = boards.reviews_of(db, image["id"])
    if not reviews:
        return Decision(Verdict(image["verdict"]) if image["verdict"] else None, image["note"])
    by_box = {r["detection_id"]: BoxAction(r["action"]) for r in reviews if r["detection_id"] is not None}
    actions = [by_box.get(d["id"]) for d in boards.detections_of(db, image["id"])]
    missed = sum(r["action"] == "missed" for r in reviews)
    done = any(r["action"] == "image_done" for r in reviews)
    return call_rule("decide_after_qc", actions, missed, done)


def merge(results: list[Decision], expected_images: int) -> Decision:
    for result in results:
        if result.verdict is None:  # còn ảnh chưa quyết định thì cả bảng cũng chưa
            return result
    return call_rule("decide_board", [r.verdict for r in results], expected_images)


def refresh_board(db: sqlite3.Connection, board_id: int) -> None:
    """Tính lại kết quả cả bảng. Gọi sau khi kiểm tra xong và mỗi lần QC thay đổi."""
    expected = db.execute("SELECT expected_images FROM boards WHERE id = ?", (board_id,)).fetchone()[0]
    images = boards.images_of(db, board_id)
    machine = merge([Decision(Verdict(i["verdict"]) if i["verdict"] else None, i["note"]) for i in images], expected)
    final = merge([image_after_qc(db, i) for i in images], expected)
    boards.set_verdicts(db, board_id, machine.verdict, final.verdict, final.note)


def fill_missing_decisions(db: sqlite3.Connection) -> int:
    """Tính quyết định cho các dòng còn trống, từ khung và ngưỡng ĐÃ LƯU. Dòng đã có thì giữ nguyên."""
    rows = db.execute("SELECT id, review_from, fail_from FROM inspections WHERE verdict IS NULL").fetchall()
    for row in rows:
        findings = [boards.to_finding(d) for d in boards.raw_detections(db, row["id"])]
        decided = call_rule("decide_image", findings, Thresholds(row["review_from"], row["fail_from"]))
        db.execute(
            "UPDATE inspections SET verdict = ?, note = ? WHERE id = ?", (decided.verdict, decided.note, row["id"])
        )
    waiting = db.execute("SELECT id FROM boards WHERE machine_verdict IS NULL OR final_verdict IS NULL").fetchall()
    for board in waiting:
        refresh_board(db, board["id"])
    left = db.execute("SELECT COUNT(*) FROM boards WHERE final_verdict IS NULL").fetchone()[0]
    return len(waiting) - left
