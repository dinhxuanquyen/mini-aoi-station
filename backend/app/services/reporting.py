"""Thống kê theo giờ, cảnh báo, và báo cáo tuần."""

import sqlite3
from datetime import date, timedelta

from aoi.data.defect_names import DEFECT_NAMES
from aoi.evaluation import metrics
from aoi.monitoring.alerts import AlertConfig, check_hours
from app.db import stats

NOT_MEASURED = "chưa đo"


def hourly(db: sqlite3.Connection, config: AlertConfig, where: dict, hours: int | None = None) -> list[dict]:
    """Mỗi giờ một dòng, kèm mức bình thường và giới hạn. Mức bình thường tính từ toàn bộ các giờ trước đó."""
    rows = stats.by_hour(db, where)
    checks = {c.hour: c for c in check_hours(stats.hour_counts(rows), config)}
    merged = [
        {**r, "rate": c.rate, "baseline": c.baseline, "limit": c.limit, "alert": c.alert}
        for r in rows
        if (c := checks[r["hour"]])
    ]
    return merged[-hours:] if hours else merged


def alerts(
    db: sqlite3.Connection, config: AlertConfig, stations: tuple[str, ...], start: str | None = None, end=None
) -> list[dict]:
    """Xét cả dây chuyền rồi xét riêng từng trạm, vì một trạm hỏng dễ bị hai trạm tốt che mất."""
    found = []
    for station in (None, *stations):
        for row in hourly(db, config, stats.scope(station)):
            if (
                row["alert"]
                and (start is None or row["hour"] >= start[:13])
                and (end is None or row["hour"] < end[:13])
            ):
                found.append({k: row[k] for k in ("hour", "boards", "flagged", "rate", "baseline", "limit")})
                found[-1]["station"] = station
    return sorted(found, key=lambda a: (a["hour"], a["station"] or ""), reverse=True)


def by_type(db: sqlite3.Connection, where: dict) -> list[dict]:
    machine, qc = stats.machine_types(db, where), stats.qc_types(db, where)
    return [{"class_id": i, "machine": machine.get(i, 0), "qc": qc.get(i, 0)} for i in (*DEFECT_NAMES, 0)]


def qc_scores(outcomes: dict[str, int]) -> dict:
    """Precision, recall theo lời QC, tính bằng hàm Quyền viết trong metrics.py. Chưa tính được thì trả None."""
    tp, fp, fn = outcomes["confirmed"], outcomes["false_alarm"], outcomes["missed"]
    scores = {"precision": None, "recall": None, "note": None}
    if tp + fp + fn == 0:
        return {**scores, "note": "QC chưa xác nhận khung nào"}
    try:
        precision, recall = metrics.precision_recall(tp, fp, fn)
    except NotImplementedError:
        return {**scores, "note": "chờ viết hàm precision_recall trong src/aoi/evaluation/metrics.py"}
    # Mẫu số bằng 0 thì con số đó không có nghĩa, không in 0%.
    return {
        "precision": precision if tp + fp else None,
        "recall": recall if tp + fn else None,
        "note": None,
    }


def percent(value: float | None) -> str:
    return NOT_MEASURED if value is None else f"{value * 100:.1f}%".replace(".", ",")


def weekly_report(db: sqlite3.Connection, config: AlertConfig, stations: tuple[str, ...], start: date) -> str:
    """Báo cáo một trang cho 7 ngày kể từ start, dạng Markdown."""
    end = start + timedelta(days=7)
    where = stats.scope(start=start.isoformat(), end=end.isoformat())
    rows, totals, outcomes = stats.by_hour(db, where), stats.totals(db, where), stats.qc_outcomes(db, where)
    total = {k: sum(r[k] for r in rows) for k in ("boards", "flagged", "incomplete", "passed", "failed", "review")}
    undecided = sum(r["undecided"] for r in rows)
    scores = qc_scores(outcomes)
    note = f" ({scores['note']})" if scores["note"] else ""
    types = sorted((t for t in by_type(db, where) if t["qc"]), key=lambda t: -t["qc"])
    warnings = alerts(db, config, stations, where["start"], where["end"])
    speed = NOT_MEASURED if totals["mean_ms"] is None else f"{totals['mean_ms']:.1f} ms".replace(".", ",")

    def name(class_id: int) -> str:
        return DEFECT_NAMES[class_id].display if class_id else "chưa chọn loại"

    lines = [
        f"# Báo cáo tuần {start:%d/%m/%Y} đến {end - timedelta(days=1):%d/%m/%Y}",
        "",
        "Số liệu từ bảng mạch giả lập, không phải nhà máy thật.",
        "",
        "| Chỉ số | Kết quả |",
        "|---|---|",
        f"| Bảng đã kiểm tra | {total['boards']} |",
        f"| Ảnh nhỏ đã kiểm tra | {totals['images']} |",
        f"| Bảng có khung lỗi máy báo | {total['flagged']} |",
        f"| ĐẠT / LỖI / CẦN KIỂM TRA | {total['passed']} / {total['failed']} / {total['review']} |",
        f"| Bảng chưa có quyết định | {undecided} |",
        f"| Bảng thiếu ảnh | {total['incomplete']} |",
        f"| Ảnh không soi được | {totals['problem_images']} |",
        f"| Thời gian soi trung bình mỗi ảnh | {speed} |",
        f"| Cách kiểm tra đã dùng | {', '.join(totals['models']) or 'không có'} |",
        "",
        "## QC xác nhận",
        "",
        f"QC đã xem xong {outcomes['image_done']} ảnh: {outcomes['confirmed']} khung đúng lỗi, "
        f"{outcomes['false_alarm']} khung báo nhầm, {outcomes['missed']} lỗi bị bỏ sót.",
        "",
        f"- Precision theo QC: {percent(scores['precision'])}{note}",
        f"- Recall theo QC: {percent(scores['recall'])}{note}",
        "",
        "QC chủ yếu xem ảnh máy đã báo, nên lỗi bị bỏ sót ở ảnh khác không được đếm. "
        "Vì vậy recall ở đây thường cao hơn thật.",
        "",
        "## Lỗi hay gặp",
        "",
        *([f"{i}. {name(t['class_id'])}: {t['qc']}" for i, t in enumerate(types, 1)] or ["QC chưa xác nhận lỗi nào."]),
        "",
        "## Cảnh báo",
        "",
        *(
            [
                f"- {a['hour'][8:10]}/{a['hour'][5:7]} {a['hour'][11:]} giờ, {a['station'] or 'cả dây chuyền'}: "
                f"{a['flagged']}/{a['boards']} bảng có khung lỗi, bình thường {percent(a['baseline'])}"
                for a in reversed(warnings)
            ]
            or ["Không có cảnh báo nào."]
        ),
        "",
        "## Nhận xét và việc tuần sau",
        "",
        "(người viết báo cáo tự điền)",
        "",
    ]
    return "\n".join(lines)
