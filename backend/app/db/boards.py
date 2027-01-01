"""Truy vấn về bảng mạch, ảnh nhỏ, kết quả của máy và của QC."""

import sqlite3

from aoi.data.dataset import Box
from aoi.inspection.finding import Finding
from app.db.connection import now

# Mỗi ảnh lấy lần kiểm tra mới nhất.
IMAGES = """
SELECT b.*, i.id AS inspection_id, i.review_from, i.fail_from, i.verdict, i.problem, i.note, i.brightness,
       i.duration_ms, i.inspected_at, m.name AS model, m.method
FROM board_images b
LEFT JOIN inspections i ON i.id = (SELECT MAX(id) FROM inspections WHERE image_id = b.id)
LEFT JOIN model_versions m ON m.id = i.model_version_id
"""

SUMMARY = """
SELECT b.*,
  (SELECT COUNT(*) FROM board_images WHERE board_id = b.id) AS received_images,
  (SELECT COUNT(*) FROM counted_detections d JOIN board_images t ON t.id = d.image_id
     WHERE t.board_id = b.id) AS box_count,
  (SELECT COUNT(*) FROM board_images t JOIN inspections i ON i.image_id = t.id
     WHERE t.board_id = b.id AND i.problem IS NOT NULL) AS problem_images,
  (SELECT COUNT(*) FROM board_images t WHERE t.board_id = b.id
     AND (EXISTS (SELECT 1 FROM counted_detections d WHERE d.image_id = t.id)
          OR EXISTS (SELECT 1 FROM inspections i WHERE i.image_id = t.id AND i.problem IS NOT NULL))
     AND NOT EXISTS (SELECT 1 FROM qc_reviews q WHERE q.image_id = t.id
                     AND q.action = 'image_done' AND q.voided_at IS NULL)) AS images_waiting,
  (SELECT COUNT(DISTINCT q.image_id) FROM qc_reviews q JOIN board_images t ON t.id = q.image_id
     WHERE t.board_id = b.id AND q.voided_at IS NULL) AS reviewed_images
FROM boards b
"""


def insert(db: sqlite3.Connection, table: str, **values) -> int:
    """Tên bảng và tên cột luôn viết sẵn trong code, chỉ giá trị mới đi qua dấu hỏi."""
    marks = ", ".join("?" * len(values))
    return db.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", tuple(values.values())).lastrowid


def add_inspection(db: sqlite3.Connection, findings: list[Finding], **values) -> int:
    inspection_id = insert(db, "inspections", inspected_at=now(), **values)
    db.executemany(
        "INSERT INTO detections (inspection_id, x1, y1, x2, y2, class_id, confidence) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(inspection_id, f.box.x1, f.box.y1, f.box.x2, f.box.y2, f.box.class_id, f.confidence) for f in findings],
    )
    return inspection_id


def last_board(db: sqlite3.Connection) -> sqlite3.Row | None:
    return db.execute("SELECT * FROM boards ORDER BY id DESC LIMIT 1").fetchone()


def summaries(db: sqlite3.Connection, where: str = "", args: tuple = (), limit: int = 50) -> list[sqlite3.Row]:
    """where là điều kiện viết sẵn trong code, giá trị người dùng nhập chỉ đi qua args."""
    return db.execute(f"SELECT * FROM ({SUMMARY}) {where} ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()


def summary(db: sqlite3.Connection, board_id: int) -> sqlite3.Row | None:
    rows = summaries(db, "WHERE id = ?", (board_id,), 1)
    return rows[0] if rows else None


def images_of(db: sqlite3.Connection, board_id: int) -> list[sqlite3.Row]:
    return db.execute(f"{IMAGES} WHERE b.board_id = ? ORDER BY b.row, b.col", (board_id,)).fetchall()


def image(db: sqlite3.Connection, image_id: int) -> sqlite3.Row | None:
    return db.execute(f"{IMAGES} WHERE b.id = ?", (image_id,)).fetchone()


def detections_of(db: sqlite3.Connection, image_id: int) -> list[sqlite3.Row]:
    """Các khung được tính đến, theo lần kiểm tra mới nhất của ảnh."""
    return db.execute(
        "SELECT * FROM counted_detections WHERE image_id = ?"
        " AND inspection_id = (SELECT MAX(id) FROM inspections WHERE image_id = ?) ORDER BY id",
        (image_id, image_id),
    ).fetchall()


def reviews_of(db: sqlite3.Connection, image_id: int) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM qc_reviews WHERE image_id = ? AND voided_at IS NULL ORDER BY id", (image_id,)
    ).fetchall()


def add_review(db: sqlite3.Connection, **values) -> int:
    return insert(db, "qc_reviews", created_at=now(), **values)


def void_reviews(db: sqlite3.Connection, where: str, args: tuple) -> int:
    return db.execute(
        f"UPDATE qc_reviews SET voided_at = ? WHERE voided_at IS NULL AND {where}", (now(), *args)
    ).rowcount


def set_verdicts(db: sqlite3.Connection, board_id: int, machine: str | None, final: str | None, note: str | None):
    db.execute(
        "UPDATE boards SET machine_verdict = ?, final_verdict = ?, verdict_note = ? WHERE id = ?",
        (machine, final, note, board_id),
    )


def raw_detections(db: sqlite3.Connection, inspection_id: int) -> list[sqlite3.Row]:
    """Mọi khung của một lần kiểm tra, kể cả khung dưới ngưỡng."""
    return db.execute("SELECT * FROM detections WHERE inspection_id = ? ORDER BY id", (inspection_id,)).fetchall()


def to_finding(row: sqlite3.Row) -> Finding:
    return Finding(Box(row["x1"], row["y1"], row["x2"], row["y2"], row["class_id"]), row["confidence"])
