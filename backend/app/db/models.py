"""Truy vấn về phiên bản model."""

import json
import sqlite3

from app.db.connection import now

ACTIVE = """
SELECT m.*, a.activated_at, a.reason FROM model_activations a
JOIN model_versions m ON m.id = a.model_version_id ORDER BY a.id DESC LIMIT 1
"""


def add_version(
    db: sqlite3.Connection,
    name: str,
    method: str,
    weights_file: str | None = None,
    sha256: str | None = None,
    note: str = "",
) -> int:
    return db.execute(
        "INSERT INTO model_versions (name, method, weights_file, weights_sha256, note, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (name, method, weights_file, sha256, note, now()),
    ).lastrowid


def active(db: sqlite3.Connection) -> sqlite3.Row | None:
    return db.execute(ACTIVE).fetchone()


def activate(db: sqlite3.Connection, model_id: int, reason: str) -> None:
    db.execute(
        "INSERT INTO model_activations (model_version_id, reason, activated_at) VALUES (?, ?, ?)",
        (model_id, reason, now()),
    )


def previous(db: sqlite3.Connection) -> sqlite3.Row | None:
    """Model dùng ngay trước model hiện tại."""
    current = active(db)
    return db.execute(
        "SELECT m.* FROM model_activations a JOIN model_versions m ON m.id = a.model_version_id"
        " WHERE m.id <> ? ORDER BY a.id DESC LIMIT 1",
        (current["id"],),
    ).fetchone()


def get(db: sqlite3.Connection, model_id: int) -> sqlite3.Row | None:
    return db.execute("SELECT * FROM model_versions WHERE id = ?", (model_id,)).fetchone()


def all_versions(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute("SELECT * FROM model_versions ORDER BY id").fetchall()


def history(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT a.id, a.model_version_id, m.name, a.reason, a.activated_at FROM model_activations a"
        " JOIN model_versions m ON m.id = a.model_version_id ORDER BY a.id DESC"
    ).fetchall()


def add_evaluation(db: sqlite3.Connection, model_id: int, dataset: str, result: dict) -> None:
    db.execute(
        "INSERT INTO model_evaluations (model_version_id, dataset, result, evaluated_at) VALUES (?, ?, ?, ?)",
        (model_id, dataset, json.dumps(result), now()),
    )


def latest_evaluation(db: sqlite3.Connection, model_id: int) -> dict | None:
    row = db.execute(
        "SELECT * FROM model_evaluations WHERE model_version_id = ? ORDER BY id DESC LIMIT 1", (model_id,)
    ).fetchone()
    if row is None:
        return None
    return {"dataset": row["dataset"], "evaluated_at": row["evaluated_at"], **json.loads(row["result"])}
