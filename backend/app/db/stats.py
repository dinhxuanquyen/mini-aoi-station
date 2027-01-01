"""Đếm cho trang thống kê. Mọi con số đều đếm thẳng từ bảng gốc, không lưu sẵn kết quả cộng dồn."""

import sqlite3

from aoi.monitoring.alerts import HourCount

# Một dòng mỗi bảng, kèm các cờ cần đếm.
BOARD_FLAGS = """
SELECT b.id, b.station, b.captured_at, b.final_verdict, b.expected_images,
  (SELECT COUNT(*) FROM board_images WHERE board_id = b.id) AS received,
  EXISTS (SELECT 1 FROM counted_detections d JOIN board_images t ON t.id = d.image_id
          WHERE t.board_id = b.id) AS flagged,
  EXISTS (SELECT 1 FROM qc_reviews q JOIN board_images t ON t.id = q.image_id
          WHERE t.board_id = b.id AND q.voided_at IS NULL AND q.action IN ('confirmed', 'missed')) AS confirmed
FROM boards b
WHERE (:station IS NULL OR b.station = :station)
  AND (:start IS NULL OR b.captured_at >= :start) AND (:end IS NULL OR b.captured_at < :end)
"""

BY_HOUR = f"""
SELECT substr(captured_at, 1, 13) AS hour, COUNT(*) AS boards, SUM(flagged) AS flagged, SUM(confirmed) AS confirmed,
  SUM(received < expected_images) AS incomplete,
  SUM(final_verdict IS 'PASS') AS passed, SUM(final_verdict IS 'FAIL') AS failed,
  SUM(final_verdict IS 'REVIEW') AS review, SUM(final_verdict IS NULL) AS undecided
FROM ({BOARD_FLAGS}) GROUP BY hour ORDER BY hour
"""

IN_RANGE = """
image_id IN (SELECT t.id FROM board_images t JOIN boards b ON b.id = t.board_id
WHERE (:station IS NULL OR b.station = :station)
  AND (:start IS NULL OR b.captured_at >= :start) AND (:end IS NULL OR b.captured_at < :end))
"""


def scope(station: str | None = None, start: str | None = None, end: str | None = None) -> dict:
    return {"station": station, "start": start, "end": end}


def by_hour(db: sqlite3.Connection, where: dict) -> list[dict]:
    return [dict(r) for r in db.execute(BY_HOUR, where)]


def hour_counts(rows: list[dict]) -> list[HourCount]:
    return [HourCount(r["hour"], r["boards"], r["flagged"]) for r in rows]


def machine_types(db: sqlite3.Connection, where: dict) -> dict[int, int]:
    """Số khung máy báo theo loại. Mã 0 là máy không biết loại."""
    sql = f"SELECT class_id, COUNT(*) AS n FROM counted_detections WHERE {IN_RANGE} GROUP BY class_id"
    return {r["class_id"]: r["n"] for r in db.execute(sql, where)}


def qc_types(db: sqlite3.Connection, where: dict) -> dict[int, int]:
    """Số lỗi thật theo loại do QC chọn, gồm cả lỗi máy bỏ sót."""
    sql = f"""SELECT COALESCE(class_id, 0) AS class_id, COUNT(*) AS n FROM qc_reviews
              WHERE voided_at IS NULL AND action IN ('confirmed', 'missed') AND {IN_RANGE} GROUP BY 1"""
    return {r["class_id"]: r["n"] for r in db.execute(sql, where)}


def qc_outcomes(db: sqlite3.Connection, where: dict) -> dict[str, int]:
    """Đúng lỗi, Báo nhầm, Bỏ sót, chỉ tính trên các ảnh QC đã xem xong."""
    sql = f"""SELECT action, COUNT(*) AS n FROM qc_reviews q WHERE voided_at IS NULL AND {IN_RANGE}
              AND EXISTS (SELECT 1 FROM qc_reviews d WHERE d.image_id = q.image_id
                          AND d.action = 'image_done' AND d.voided_at IS NULL) GROUP BY action"""
    found = {r["action"]: r["n"] for r in db.execute(sql, where)}
    return {name: found.get(name, 0) for name in ("confirmed", "false_alarm", "missed", "image_done")}


def totals(db: sqlite3.Connection, where: dict) -> dict:
    images = db.execute(
        f"""SELECT COUNT(*) AS images, SUM(problem IS NOT NULL) AS problem_images, AVG(duration_ms) AS mean_ms
            FROM inspections WHERE {IN_RANGE}""",
        where,
    ).fetchone()
    used = db.execute(
        f"""SELECT DISTINCT m.name FROM inspections i JOIN model_versions m ON m.id = i.model_version_id
            WHERE {IN_RANGE} ORDER BY m.id""",
        where,
    ).fetchall()
    return {
        "images": images["images"],
        "problem_images": images["problem_images"] or 0,
        "mean_ms": images["mean_ms"],
        "models": [r["name"] for r in used],
    }
