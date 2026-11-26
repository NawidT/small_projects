from __future__ import annotations

import sqlite3

from .clock import iso, now


def available_count(
    conn: sqlite3.Connection,
    item_id: int,
    *,
    at: str | None = None,
    ignore_hold_id: int | None = None,
) -> int:
    """Copies remaining after unreturned loans and unexpired, unconverted holds."""
    item = conn.execute(
        "SELECT total_quantity FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if item is None:
        return 0
    at = at or iso(now())
    lent = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM loans
        WHERE item_id = ? AND returned_at IS NULL
        """,
        (item_id,),
    ).fetchone()[0]
    hold_sql = """
        SELECT COALESCE(SUM(quantity), 0)
        FROM holds
        WHERE item_id = ?
          AND converted_loan_id IS NULL
          AND expires_at > ?
    """
    params: list = [item_id, at]
    if ignore_hold_id is not None:
        hold_sql += " AND id != ?"
        params.append(ignore_hold_id)
    held = conn.execute(hold_sql, params).fetchone()[0]
    return int(item["total_quantity"]) - int(lent) - int(held)


def item_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "total_quantity": row["total_quantity"],
        "loan_days": row["loan_days"],
        "available": available_count(conn, row["id"]),
    }
