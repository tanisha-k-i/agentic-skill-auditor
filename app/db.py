"""SQLite persistence for audit runs and their agent traces."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.environ.get("DB_PATH") or ("/tmp/audits.db" if os.environ.get("VERCEL") else "audits.db")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                tags TEXT NOT NULL,
                verdict TEXT NOT NULL,
                trace TEXT NOT NULL,
                iterations INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def create_audit(description: str, tags: list[str], run: dict) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO audits (description, tags, verdict, trace, iterations, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                description,
                json.dumps(tags),
                json.dumps(run["verdict"]),
                json.dumps(run["trace"]),
                run["iterations"],
                created_at,
            ),
        )
        audit_id = cur.lastrowid
    return get_audit(audit_id)


def _row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "description": row["description"],
        "tags": json.loads(row["tags"]),
        "verdict": json.loads(row["verdict"]),
        "trace": json.loads(row["trace"]),
        "iterations": row["iterations"],
        "created_at": row["created_at"],
    }


def get_audit(audit_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM audits WHERE id = ?", (audit_id,)).fetchone()
    return _row_to_dict(row) if row else None


def list_audits(limit: int = 20) -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM audits ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [_row_to_dict(row) for row in rows]
