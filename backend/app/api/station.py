"""Màn hình trạm: băng chuyền, ngưỡng, sự cố giả lập."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from aoi.data.defect_names import DEFECT_NAMES
from aoi.inspection.decision import Thresholds
from app.api.deps import ServicesDep
from app.db import boards, models, settings
from app.schemas.station import IncidentsIn, ThresholdsIn
from app.services.decisions import rules_status
from app.services.inspection import fill_missing_decisions

router = APIRouter(prefix="/api", tags=["station"])


@router.get("/defects")
def defect_names():
    return [{"id": i, "en": n.en, "vi": n.vi, "zh": n.zh, "pinyin": n.pinyin} for i, n in DEFECT_NAMES.items()]


@router.get("/station")
def station_state(services: ServicesDep):
    with services.database.connect() as db:
        enabled = settings.get(db, "incidents", [])
        recent = boards.summaries(db, limit=12)
        undecided = db.execute("SELECT COUNT(*) FROM boards WHERE final_verdict IS NULL").fetchone()[0]
        return {
            "running": services.conveyor.running,
            "error": services.conveyor.error,
            "ticket": services.settings.ticket,
            "model": dict(models.active(db)),
            "thresholds": asdict(settings.get_thresholds(db, services.settings.thresholds)),
            "incidents": [
                {
                    "id": n.incident.id,
                    "name": n.name,
                    "name_zh": n.name_zh,
                    "enabled": n.incident.id in enabled,
                }
                for n in services.settings.incidents
            ],
            "rules": rules_status(),
            "undecided_boards": undecided,
            "recent": [dict(r) for r in recent],
        }


@router.post("/station/start", status_code=204)
def start(services: ServicesDep):
    services.conveyor.start()


@router.post("/station/pause", status_code=204)
def pause(services: ServicesDep):
    services.conveyor.pause()


@router.post("/station/step")
def step(services: ServicesDep):
    """Đưa đúng một bảng qua trạm, dùng khi băng chuyền đang dừng."""
    if services.conveyor.running:
        raise HTTPException(409, "Băng chuyền đang chạy")
    return {"board_id": services.conveyor.step()}


@router.put("/station/thresholds", status_code=204)
def set_thresholds(body: ThresholdsIn, services: ServicesDep):
    """Chỉ áp dụng cho bảng vào sau. Bảng cũ giữ ngưỡng đã lưu."""
    with services.database.connect() as db:
        settings.put_thresholds(db, Thresholds(**body.model_dump()))


@router.put("/station/incidents", status_code=204)
def set_incidents(body: IncidentsIn, services: ServicesDep):
    known = {n.incident.id for n in services.settings.incidents}
    if unknown := set(body.enabled) - known:
        raise HTTPException(422, f"Không có sự cố {sorted(unknown)}")
    with services.database.connect() as db:
        settings.put(db, "incidents", sorted(set(body.enabled)))


@router.post("/decisions/fill")
def fill_decisions(services: ServicesDep):
    """Tính quyết định cho các tấm đang để trống, ví dụ sau khi sửa một quy tắc bị lỗi."""
    with services.database.connect() as db:
        return {"filled_boards": fill_missing_decisions(db)}
