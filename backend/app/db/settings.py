"""Các giá trị chỉnh được khi đang chạy: ngưỡng, sự cố đang bật."""

import json
import sqlite3
from dataclasses import asdict

from aoi.inspection.decision import Thresholds


def get(db: sqlite3.Connection, key: str, default):
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def put(db: sqlite3.Connection, key: str, value) -> None:
    db.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        (key, json.dumps(value)),
    )


def get_thresholds(db: sqlite3.Connection, default: Thresholds) -> Thresholds:
    return Thresholds(**get(db, "thresholds", asdict(default)))


def put_thresholds(db: sqlite3.Connection, thresholds: Thresholds) -> None:
    put(db, "thresholds", asdict(thresholds))
