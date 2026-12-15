"""Data access for applications and their status history (parameterised SQL only)."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from tracker.db import Database
from tracker.models import (
    STATUSES,
    Application,
    ApplicationIn,
    ApplicationUpdate,
    Stats,
    StatusEvent,
)

_COLUMNS = ("company", "position", "url", "status", "location", "applied_on", "offer_text", "notes")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_to_application(row: sqlite3.Row) -> Application:
    return Application(**dict(row))


def _to_db(value: object) -> object:
    # Dates and URLs are stored as ISO strings.
    return None if value is None else str(value) if not isinstance(value, str) else value


def _record_event(conn: sqlite3.Connection, app_id: int, old: str | None, new: str) -> None:
    conn.execute(
        "INSERT INTO status_events (application_id, from_status, to_status, at) "
        "VALUES (?, ?, ?, ?)",
        (app_id, old, new, _now()),
    )


def create(db: Database, data: ApplicationIn) -> Application:
    values = data.model_dump()
    if values["status"] != "wishlist" and values["applied_on"] is None:
        values["applied_on"] = date.today()
    now = _now()
    with db.connect() as conn:
        cursor = conn.execute(
            f"INSERT INTO applications ({', '.join(_COLUMNS)}, created_at, updated_at) "
            f"VALUES ({', '.join('?' for _ in _COLUMNS)}, ?, ?)",
            [*(_to_db(values[c]) for c in _COLUMNS), now, now],
        )
        app_id = int(cursor.lastrowid)
        _record_event(conn, app_id, None, values["status"])
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    return _row_to_application(row)


def get(db: Database, app_id: int) -> Application | None:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    return _row_to_application(row) if row else None


def list_all(
    db: Database, status: str | None = None, query: str | None = None
) -> list[Application]:
    sql = "SELECT * FROM applications WHERE 1 = 1"
    params: list[object] = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if query:
        sql += " AND (company LIKE ? OR position LIKE ? OR location LIKE ?)"
        params += [f"%{query}%"] * 3
    sql += " ORDER BY updated_at DESC, id DESC"
    with db.connect() as conn:
        return [_row_to_application(r) for r in conn.execute(sql, params).fetchall()]


def update(db: Database, app_id: int, patch: ApplicationUpdate) -> Application | None:
    changes = patch.model_dump(exclude_unset=True)
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
        if row is None:
            return None
        old_status = row["status"]
        new_status = changes.get("status") or old_status
        if new_status != "wishlist" and row["applied_on"] is None and "applied_on" not in changes:
            changes["applied_on"] = date.today()
        if changes:
            assignments = ", ".join(f"{column} = ?" for column in changes)
            conn.execute(
                f"UPDATE applications SET {assignments}, updated_at = ? WHERE id = ?",
                [*(_to_db(v) for v in changes.values()), _now(), app_id],
            )
        if new_status != old_status:
            _record_event(conn, app_id, old_status, new_status)
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    return _row_to_application(row)


def delete(db: Database, app_id: int) -> bool:
    with db.connect() as conn:
        return conn.execute("DELETE FROM applications WHERE id = ?", (app_id,)).rowcount > 0


def events(db: Database, app_id: int) -> list[StatusEvent]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM status_events WHERE application_id = ? ORDER BY at, id", (app_id,)
        ).fetchall()
    return [StatusEvent(**dict(r)) for r in rows]


def stats(db: Database) -> Stats:
    with db.connect() as conn:
        counts = dict(
            conn.execute("SELECT status, COUNT(*) FROM applications GROUP BY status").fetchall()
        )
        # Use the history: an application rejected after an interview still reached one.
        reached_interview = conn.execute(
            "SELECT COUNT(DISTINCT e.application_id) FROM status_events e "
            "JOIN applications a ON a.id = e.application_id "
            "WHERE e.to_status IN ('interview', 'offer')"
        ).fetchone()[0]
    by_status = {s: int(counts.get(s, 0)) for s in STATUSES}
    applied = sum(by_status.values()) - by_status["wishlist"]
    answered = by_status["interview"] + by_status["offer"] + by_status["rejected"]
    return Stats(
        total=sum(by_status.values()),
        by_status=by_status,
        applied=applied,
        response_rate=round(answered / applied, 3) if applied else 0.0,
        interview_rate=round(reached_interview / applied, 3) if applied else 0.0,
        offers=by_status["offer"],
    )
