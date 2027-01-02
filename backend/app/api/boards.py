"""Tấm mạch, ảnh từng mạch và xác nhận của QC."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from app.api.deps import Services, ServicesDep
from app.db import boards
from app.schemas.station import ReviewIn
from app.services.inspection import image_after_qc, try_read
from app.services.qc import ReviewError, add_review, remove_review

router = APIRouter(prefix="/api", tags=["boards"])

FILTERS = {
    "all": "1 = 1",
    # Cần QC: còn ảnh chưa xem xong, thiếu ảnh, hoặc đang ở mức CẦN KIỂM TRA.
    "waiting": "(images_waiting > 0 OR received_images < expected_images OR final_verdict = 'REVIEW')",
    "reviewed": "reviewed_images > 0 AND images_waiting = 0",
}


@router.get("/boards")
def list_boards(
    services: ServicesDep,
    show: Literal["all", "waiting", "reviewed"] = "all",
    station: str | None = None,
    serial: str | None = Query(default=None, max_length=40),
    hour: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}$"),
    limit: int = Query(default=50, ge=1, le=500),
):
    where, args = [FILTERS[show]], []
    if station:
        where.append("station = ?")
        args.append(station)
    if hour:
        where.append("substr(captured_at, 1, 13) = ?")
        args.append(hour)
    if serial:
        where.append("instr(serial, ?) > 0")
        args.append(serial.strip().upper())
    with services.database.connect() as db:
        return [dict(r) for r in boards.summaries(db, "WHERE " + " AND ".join(where), tuple(args), limit)]


@router.get("/boards/{board_id}")
def get_board(board_id: int, services: ServicesDep):
    with services.database.connect() as db:
        board = boards.summary(db, board_id)
        if board is None:
            raise HTTPException(404, "Không có tấm này")
        images = []
        for image in boards.images_of(db, board_id):
            reviews = boards.reviews_of(db, image["id"])
            images.append(
                {
                    "id": image["id"],
                    "row": image["row"],
                    "col": image["col"],
                    "verdict": image["verdict"],
                    "final_verdict": image_after_qc(db, image).verdict,
                    "problem": image["problem"],
                    "box_count": len(boards.detections_of(db, image["id"])),
                    "missed_count": sum(r["action"] == "missed" for r in reviews),
                    "done": any(r["action"] == "image_done" for r in reviews),
                }
            )
        return {**dict(board), "images": images}


def find_image(db, image_id: int):
    image = boards.image(db, image_id)
    if image is None:
        raise HTTPException(404, "Không có ảnh này")
    return image


def image_detail(db, image_id: int) -> dict:
    image = find_image(db, image_id)
    reviews = boards.reviews_of(db, image_id)
    by_box = {r["detection_id"]: dict(r) for r in reviews if r["detection_id"] is not None}
    hidden = {"sim_has_defect", "file"}  # không để lộ sự thật của phần giả lập
    return {
        **{k: image[k] for k in image.keys() if k not in hidden},
        "final_verdict": image_after_qc(db, image).verdict,
        "boxes": [{**dict(d), "review": by_box.get(d["id"])} for d in boards.detections_of(db, image_id)],
        "missed": [dict(r) for r in reviews if r["action"] == "missed"],
        "done": next((dict(r) for r in reviews if r["action"] == "image_done"), None),
    }


@router.get("/images/{image_id}")
def get_image(image_id: int, services: ServicesDep):
    with services.database.connect() as db:
        return image_detail(db, image_id)


@router.get("/images/{image_id}/picture")
def get_picture(image_id: int, services: ServicesDep):
    with services.database.connect() as db:
        path = services.settings.station_dir / find_image(db, image_id)["file"]
    return send(path)


@router.get("/images/{image_id}/reference")
def get_reference(image_id: int, services: ServicesDep):
    """Ảnh mạch tốt cùng loại, đã xoay cho trùng với ảnh đang xem."""
    with services.database.connect() as db:
        image = find_image(db, image_id)
    picture = try_read(services.settings.station_dir / image["file"])
    if image["board_type"] is None or picture is None:
        raise HTTPException(404, "Không biết loại mạch hoặc không mở được ảnh")
    return Response(services.references.beside(image["board_type"], picture), media_type="image/jpeg")


def send(path) -> FileResponse:
    if not path.is_file():
        raise HTTPException(404, "Không thấy file ảnh")
    return FileResponse(path)


@router.post("/images/{image_id}/reviews")
def create_review(image_id: int, body: ReviewIn, services: ServicesDep):
    with services.database.connect() as db:
        image = find_image(db, image_id)
        try:
            add_review(db, image, picture_size(services, image), body)
        except ReviewError as error:
            raise HTTPException(409, str(error)) from error
        return image_detail(db, image_id)


@router.delete("/reviews/{review_id}")
def delete_review(review_id: int, services: ServicesDep):
    with services.database.connect() as db:
        try:
            return image_detail(db, remove_review(db, review_id))
        except ReviewError as error:
            raise HTTPException(409, str(error)) from error


def picture_size(services: Services, image) -> tuple[int, int] | None:
    picture = try_read(services.settings.station_dir / image["file"])
    return None if picture is None else (picture.shape[1], picture.shape[0])
