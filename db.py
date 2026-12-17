"""Minimal SQLite call detail record (CDR) storage for MiniTwilio."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "minitwilio.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the calls table if it does not exist."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS calls (
                uuid TEXT PRIMARY KEY,
                caller TEXT,
                callee TEXT,
                status TEXT NOT NULL,
                created_at TEXT,
                answered_at TEXT,
                ended_at TEXT,
                hangup_cause TEXT,
                duration_sec REAL
            )
            """
        )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_create(uuid: str, caller: str, callee: str) -> None:
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO calls (uuid, caller, callee, status, created_at)
            VALUES (?, ?, ?, 'RINGING', ?)
            """,
            (uuid, caller, callee, _now_iso()),
        )


def record_answer(uuid: str) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE calls
            SET status = 'ANSWERED', answered_at = ?
            WHERE uuid = ?
            """,
            (_now_iso(), uuid),
        )


def record_hangup(uuid: str, hangup_cause: str, duration_sec: float | None) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE calls
            SET status = 'HANGUP', ended_at = ?, hangup_cause = ?, duration_sec = ?
            WHERE uuid = ?
            """,
            (_now_iso(), hangup_cause, duration_sec, uuid),
        )


def list_calls(limit: int = 50) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM calls ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
