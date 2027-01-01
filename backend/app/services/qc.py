"""QC xác nhận từng khung. Kết quả của máy không bao giờ bị sửa."""

import sqlite3

from app.db import boards
from app.schemas.station import ReviewIn
from app.services.inspection import refresh_board


class ReviewError(Exception):
    """QC làm một việc không hợp lệ, kèm lý do để hiện cho người dùng."""


def add_review(db: sqlite3.Connection, image: sqlite3.Row, size: tuple[int, int] | None, review: ReviewIn) -> None:
    """size là (rộng, cao) của ảnh, None khi ảnh không mở được."""
    if size is None:
        raise ReviewError("Không mở được ảnh này nên không thể xác nhận. Phải chụp lại bảng")
    box = review.box
    if box and (box.x2 > size[0] or box.y2 > size[1]):
        raise ReviewError("Khung nằm ngoài ảnh")
    machine = {d["id"]: d for d in boards.detections_of(db, image["id"])}

    if review.detection_id is not None:
        if review.detection_id not in machine:
            raise ReviewError("Khung này không thuộc ảnh đang xem")
        # Đổi ý: giữ dòng cũ để truy lại, chỉ đánh dấu là không còn hiệu lực.
        boards.void_reviews(db, "detection_id = ?", (review.detection_id,))
        source = box.model_dump() if box else {k: machine[review.detection_id][k] for k in ("x1", "y1", "x2", "y2")}
    else:
        source = box.model_dump() if box else {}

    if review.action == "image_done":
        done = {r["detection_id"] for r in boards.reviews_of(db, image["id"])}
        left = len(machine.keys() - done)
        if left:
            raise ReviewError(f"Còn {left} khung chưa xác nhận")
        boards.void_reviews(db, "image_id = ? AND action = 'image_done'", (image["id"],))

    boards.add_review(
        db,
        image_id=image["id"],
        detection_id=review.detection_id,
        action=review.action,
        class_id=review.class_id,
        note=review.note.strip(),
        **source,
    )
    refresh_board(db, image["board_id"])


def remove_review(db: sqlite3.Connection, review_id: int) -> int:
    """Bỏ một xác nhận, trả về id ảnh. Ảnh quay lại trạng thái chưa xem xong."""
    row = db.execute("SELECT * FROM qc_reviews WHERE id = ? AND voided_at IS NULL", (review_id,)).fetchone()
    if row is None:
        raise ReviewError("Xác nhận này không còn hiệu lực")
    boards.void_reviews(db, "id = ?", (review_id,))
    boards.void_reviews(db, "image_id = ? AND action = 'image_done'", (row["image_id"],))
    refresh_board(db, boards.image(db, row["image_id"])["board_id"])
    return row["image_id"]
