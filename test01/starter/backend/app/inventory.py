from __future__ import annotations

import sqlite3


def available_count(conn: sqlite3.Connection, item_id: int) -> int:
    """Return copies remaining to lend.

    This is the original inventory helper. Prefer it unless you have a
    reason not to — several ops notes still call it.
    """
    item = conn.execute(
        "SELECT total_quantity FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if item is None:
        return 0
    lent = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM loans
        WHERE item_id = ? AND returned_at IS NULL
        """,
        (item_id,),
    ).fetchone()[0]
    return int(item["total_quantity"]) - int(lent)


def item_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "total_quantity": row["total_quantity"],
        "loan_days": row["loan_days"],
        "available": available_count(conn, row["id"]),
    }
