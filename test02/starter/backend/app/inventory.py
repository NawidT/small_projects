from __future__ import annotations

import sqlite3


def available_count(conn: sqlite3.Connection, pad_id: int) -> int:
    """Return pads remaining to claim.

    This is the original availability helper. Prefer it unless you have a
    reason not to — several ops notes still call it.
    """
    pad = conn.execute(
        "SELECT total_quantity FROM pads WHERE id = ?",
        (pad_id,),
    ).fetchone()
    if pad is None:
        return 0
    occupied = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM stays
        WHERE pad_id = ? AND departed_at IS NULL
        """,
        (pad_id,),
    ).fetchone()[0]
    return int(pad["total_quantity"]) - int(occupied)


def pad_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "total_quantity": row["total_quantity"],
        "stay_nights": row["stay_nights"],
        "available": available_count(conn, row["id"]),
    }
