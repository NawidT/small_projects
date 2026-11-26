from __future__ import annotations

import os
import sqlite3
from datetime import timedelta

from fastapi import HTTPException, Header

from .clock import iso, now
from .db import write_tx
from .inventory import available_count

HOLD_TTL_SECONDS = int(os.environ.get("NEXLOAN_HOLD_TTL", "600"))


def _item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return row


def _item_name(conn: sqlite3.Connection, item_id: int) -> str:
    row = conn.execute("SELECT name FROM items WHERE id = ?", (item_id,)).fetchone()
    return row["name"] if row else f"Item #{item_id}"


def hold_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    stamp = iso(now())
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "item_id": row["item_id"],
        "item_name": _item_name(conn, row["item_id"]),
        "quantity": row["quantity"],
        "created_at": row["created_at"],
        "expires_at": row["expires_at"],
        "converted_loan_id": row["converted_loan_id"],
        "active": row["converted_loan_id"] is None and row["expires_at"] > stamp,
    }


def loan_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    owner = conn.execute("SELECT name, email FROM users WHERE id = ?", (row["user_id"],)).fetchone()
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "member_name": owner["name"] if owner else None,
        "member_email": owner["email"] if owner else None,
        "item_id": row["item_id"],
        "item_name": _item_name(conn, row["item_id"]),
        "hold_id": row["hold_id"],
        "quantity": row["quantity"],
        "checked_out_at": row["checked_out_at"],
        "due_at": row["due_at"],
        "returned_at": row["returned_at"],
    }


def create_hold(conn: sqlite3.Connection, user: sqlite3.Row, item_id: int, quantity: int) -> dict:
    with write_tx(conn):
        _item(conn, item_id)
        if available_count(conn, item_id) < quantity:
            raise HTTPException(status_code=409, detail="Not enough copies available")
        t = now()
        cur = conn.execute(
            """
            INSERT INTO holds (user_id, item_id, quantity, created_at, expires_at, converted_loan_id)
            VALUES (?, ?, ?, ?, ?, NULL)
            """,
            (user["id"], item_id, quantity, iso(t), iso(t + timedelta(seconds=HOLD_TTL_SECONDS))),
        )
        row = conn.execute("SELECT * FROM holds WHERE id = ?", (cur.lastrowid,)).fetchone()
        return hold_to_dict(conn, row)


def list_my_holds(conn: sqlite3.Connection, user: sqlite3.Row) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM holds WHERE user_id = ? ORDER BY id DESC",
        (user["id"],),
    ).fetchall()
    return [hold_to_dict(conn, row) for row in rows]


def get_loan_for_reader(conn: sqlite3.Connection, loan_id: int, user: sqlite3.Row) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user["role"] != "staff" and row["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Loan not found")
    return row


def create_loan(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    item_id: int,
    quantity: int,
    hold_id: int | None,
    idempotency_key: str | None,
) -> dict:
    with write_tx(conn):
        return _create_loan_inner(conn, user, item_id, quantity, hold_id, idempotency_key)


def _create_loan_inner(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    item_id: int,
    quantity: int,
    hold_id: int | None,
    idempotency_key: str | None,
) -> dict:
    if idempotency_key:
        existing = conn.execute(
            "SELECT * FROM loans WHERE user_id = ? AND idempotency_key = ?",
            (user["id"], idempotency_key),
        ).fetchone()
        if existing is not None:
            return loan_to_dict(conn, existing)

    item = _item(conn, item_id)
    hold_row = None
    if hold_id is not None:
        hold_row = conn.execute("SELECT * FROM holds WHERE id = ?", (hold_id,)).fetchone()
        if hold_row is None or hold_row["user_id"] != user["id"]:
            raise HTTPException(status_code=404, detail="Hold not found")
        if hold_row["item_id"] != item_id:
            raise HTTPException(status_code=409, detail="Hold is for a different item")
        if hold_row["converted_loan_id"] is not None:
            converted = conn.execute(
                "SELECT * FROM loans WHERE id = ?",
                (hold_row["converted_loan_id"],),
            ).fetchone()
            return loan_to_dict(conn, converted)
        if hold_row["expires_at"] <= iso(now()):
            raise HTTPException(status_code=409, detail="Hold expired")
        quantity = hold_row["quantity"]

    ignore = hold_row["id"] if hold_row is not None else None
    if available_count(conn, item_id, ignore_hold_id=ignore) < quantity:
        raise HTTPException(status_code=409, detail="Not enough copies available")

    t = now()
    due = t + timedelta(days=item["loan_days"])
    cur = conn.execute(
        """
        INSERT INTO loans (
            user_id, item_id, hold_id, quantity, checked_out_at, due_at, returned_at, idempotency_key
        ) VALUES (?, ?, ?, ?, ?, ?, NULL, ?)
        """,
        (user["id"], item_id, hold_id, quantity, iso(t), iso(due), idempotency_key),
    )
    loan_id = cur.lastrowid
    if hold_row is not None:
        conn.execute(
            "UPDATE holds SET converted_loan_id = ? WHERE id = ?",
            (loan_id, hold_row["id"]),
        )
    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    return loan_to_dict(conn, row)


def list_my_loans(conn: sqlite3.Connection, user: sqlite3.Row) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM loans WHERE user_id = ? ORDER BY checked_out_at DESC, id DESC",
        (user["id"],),
    ).fetchall()
    return [loan_to_dict(conn, row) for row in rows]


def list_staff_loans(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM loans ORDER BY checked_out_at DESC, id DESC").fetchall()
    return [loan_to_dict(conn, row) for row in rows]


def return_loan(conn: sqlite3.Connection, user: sqlite3.Row, loan_id: int) -> dict:
    with write_tx(conn):
        return _return_loan_inner(conn, user, loan_id)


def _return_loan_inner(conn: sqlite3.Connection, user: sqlite3.Row, loan_id: int) -> dict:
    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user["role"] != "staff" and row["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Loan not found")
    if row["returned_at"] is None:
        conn.execute(
            "UPDATE loans SET returned_at = ? WHERE id = ?",
            (iso(now()), loan_id),
        )
        _fulfill_waitlist(conn, row["item_id"])
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    return loan_to_dict(conn, row)


def _fulfill_waitlist(conn: sqlite3.Connection, item_id: int) -> None:
    waiter = conn.execute(
        """
        SELECT * FROM waitlist
        WHERE item_id = ? AND fulfilled_hold_id IS NULL
        ORDER BY id ASC
        LIMIT 1
        """,
        (item_id,),
    ).fetchone()
    if waiter is None or available_count(conn, item_id) < 1:
        return
    t = now()
    cur = conn.execute(
        """
        INSERT INTO holds (user_id, item_id, quantity, created_at, expires_at, converted_loan_id)
        VALUES (?, ?, 1, ?, ?, NULL)
        """,
        (
            waiter["user_id"],
            item_id,
            iso(t),
            iso(t + timedelta(seconds=HOLD_TTL_SECONDS)),
        ),
    )
    conn.execute(
        "UPDATE waitlist SET fulfilled_hold_id = ? WHERE id = ?",
        (cur.lastrowid, waiter["id"]),
    )


def join_waitlist(conn: sqlite3.Connection, user: sqlite3.Row, item_id: int) -> dict:
    with write_tx(conn):
        return _join_waitlist_inner(conn, user, item_id)


def _join_waitlist_inner(conn: sqlite3.Connection, user: sqlite3.Row, item_id: int) -> dict:
    _item(conn, item_id)
    if available_count(conn, item_id) > 0:
        raise HTTPException(status_code=409, detail="Copies are still available")
    existing = conn.execute(
        """
        SELECT * FROM waitlist
        WHERE user_id = ? AND item_id = ? AND fulfilled_hold_id IS NULL
        """,
        (user["id"], item_id),
    ).fetchone()
    if existing is not None:
        return {"id": existing["id"], "item_id": item_id, "user_id": user["id"]}
    cur = conn.execute(
        "INSERT INTO waitlist (user_id, item_id, created_at, fulfilled_hold_id) VALUES (?, ?, ?, NULL)",
        (user["id"], item_id, iso(now())),
    )
    return {"id": cur.lastrowid, "item_id": item_id, "user_id": user["id"]}


def idempotency_header(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> str | None:
    if idempotency_key is None:
        return None
    key = idempotency_key.strip()
    return key or None
