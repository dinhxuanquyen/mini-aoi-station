"""Thống kê, cảnh báo và báo cáo tuần."""

from datetime import date

from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse

from app.api.deps import ServicesDep
from app.db import stats
from app.services import reporting

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
def overview(
    services: ServicesDep, station: str | None = None, hours: int | None = Query(default=None, ge=1, le=24 * 31)
):
    """Thống kê của các giờ gần nhất có bảng chạy qua, mặc định là tất cả."""
    config = services.settings
    with services.database.connect() as db:
        rows = reporting.hourly(db, config.alert, stats.scope(station), hours)
        where = stats.scope(station, start=rows[0]["hour"] if rows else None)
        outcomes = stats.qc_outcomes(db, where)
        found = reporting.alerts(db, config.alert, config.line.stations, where["start"])
        return {
            "stations": config.line.stations,
            "hours": rows,
            "types": reporting.by_type(db, where),
            "qc": {**outcomes, **reporting.qc_scores(outcomes)},
            "totals": stats.totals(db, where),
            "alerts": [a for a in found if station is None or a["station"] == station],
        }


@router.get("/weekly", response_class=PlainTextResponse)
def weekly(services: ServicesDep, start: date):
    config = services.settings
    with services.database.connect() as db:
        return reporting.weekly_report(db, config.alert, config.line.stations, start)
