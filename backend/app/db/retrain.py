"""Tìm ảnh máy làm sai, theo lời QC."""

import sqlite3

# Chỉ lấy ảnh QC đã xem xong, vì nhãn của ảnh đang xem dở thì chưa đầy đủ.
WRONG_IMAGES = """
SELECT t.id, t.board_id, b.serial, b.station, b.captured_at, t.row, t.col, t.file, t.board_type, t.source_name,
  (SELECT COUNT(*) FROM qc_reviews q WHERE q.image_id = t.id AND q.voided_at IS NULL
     AND q.action = 'false_alarm') AS false_alarms,
  (SELECT COUNT(*) FROM qc_reviews q WHERE q.image_id = t.id AND q.voided_at IS NULL
     AND q.action = 'missed') AS missed,
  (SELECT COUNT(*) FROM qc_reviews q JOIN detections d ON d.id = q.detection_id WHERE q.image_id = t.id
     AND q.voided_at IS NULL AND q.action = 'confirmed' AND d.class_id <> 0 AND q.class_id <> 0
     AND d.class_id <> q.class_id) AS wrong_type,
  (SELECT COUNT(*) FROM qc_reviews q WHERE q.image_id = t.id AND q.voided_at IS NULL
     AND q.action IN ('confirmed', 'missed') AND COALESCE(q.class_id, 0) = 0) AS without_type
FROM board_images t JOIN boards b ON b.id = t.board_id
WHERE EXISTS (SELECT 1 FROM qc_reviews q WHERE q.image_id = t.id AND q.voided_at IS NULL AND q.action = 'image_done')
"""


def wrong_images(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(f"SELECT * FROM ({WRONG_IMAGES}) WHERE false_alarms + missed + wrong_type > 0 ORDER BY id")
    return [{**dict(r), "ready": r["without_type"] == 0} for r in rows]


def true_boxes(db: sqlite3.Connection, image_id: int) -> list[sqlite3.Row]:
    """Nhãn đúng của ảnh: khung QC xác nhận (có thể đã vẽ lại) và khung QC vẽ thêm."""
    return db.execute(
        "SELECT x1, y1, x2, y2, class_id FROM qc_reviews WHERE image_id = ? AND voided_at IS NULL"
        " AND action IN ('confirmed', 'missed') ORDER BY id",
        (image_id,),
    ).fetchall()
