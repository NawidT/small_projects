from __future__ import annotations

import sqlite3

from .clock import iso, now


def available_count(
    conn: sqlite3.Connection,
    pad_id: int,
    *,
    at: str | None = None,
    ignore_hold_id: int | None = None,
) -> int:
    """Pads remaining after open stays and unexpired, unconverted holds."""
    pad = conn.execute(
        "SELECT total_quantity FROM pads WHERE id = ?",
        (pad_id,),
    ).fetchone()
    if pad is None:
        return 0
    at = at or iso(now())
    occupied = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM stays
        WHERE pad_id = ? AND departed_at IS NULL
        """,
        (pad_id,),
    ).fetchone()[0]
    hold_sql = """
        SELECT COALESCE(SUM(quantity), 0)
        FROM holds
        WHERE pad_id = ?
          AND converted_stay_id IS NULL
          AND expires_at > ?
    """
    params: list = [pad_id, at]
    if ignore_hold_id is not None:
        hold_sql += " AND id != ?"
        params.append(ignore_hold_id)
    held = conn.execute(hold_sql, params).fetchone()[0]
    return int(pad["total_quantity"]) - int(occupied) - int(held)


def pad_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "total_quantity": row["total_quantity"],
        "stay_nights": row["stay_nights"],
        "available": available_count(conn, row["id"]),
    }
