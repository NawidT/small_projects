from __future__ import annotations

import os
import sqlite3
from datetime import timedelta

from fastapi import HTTPException, Header

from .clock import iso, now
from .db import write_tx
from .inventory import available_count

HOLD_TTL_SECONDS = int(os.environ.get("PADBOOK_HOLD_TTL", "900"))


def _pad(conn: sqlite3.Connection, pad_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM pads WHERE id = ?", (pad_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Pad not found")
    return row


def _pad_name(conn: sqlite3.Connection, pad_id: int) -> str:
    row = conn.execute("SELECT name FROM pads WHERE id = ?", (pad_id,)).fetchone()
    return row["name"] if row else f"Pad #{pad_id}"


def hold_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    stamp = iso(now())
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "pad_id": row["pad_id"],
        "pad_name": _pad_name(conn, row["pad_id"]),
        "quantity": row["quantity"],
        "created_at": row["created_at"],
        "expires_at": row["expires_at"],
        "converted_stay_id": row["converted_stay_id"],
        "active": row["converted_stay_id"] is None and row["expires_at"] > stamp,
    }


def stay_to_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    owner = conn.execute("SELECT name, email FROM users WHERE id = ?", (row["user_id"],)).fetchone()
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "member_name": owner["name"] if owner else None,
        "member_email": owner["email"] if owner else None,
        "pad_id": row["pad_id"],
        "pad_name": _pad_name(conn, row["pad_id"]),
        "hold_id": row["hold_id"],
        "quantity": row["quantity"],
        "started_at": row["started_at"],
        "due_at": row["due_at"],
        "departed_at": row["departed_at"],
    }


def create_hold(conn: sqlite3.Connection, user: sqlite3.Row, pad_id: int, quantity: int) -> dict:
    with write_tx(conn):
        _pad(conn, pad_id)
        if available_count(conn, pad_id) < quantity:
            raise HTTPException(status_code=409, detail="Not enough pads available")
        t = now()
        cur = conn.execute(
            """
            INSERT INTO holds (user_id, pad_id, quantity, created_at, expires_at, converted_stay_id)
            VALUES (?, ?, ?, ?, ?, NULL)
            """,
            (user["id"], pad_id, quantity, iso(t), iso(t + timedelta(seconds=HOLD_TTL_SECONDS))),
        )
        row = conn.execute("SELECT * FROM holds WHERE id = ?", (cur.lastrowid,)).fetchone()
        return hold_to_dict(conn, row)


def list_my_holds(conn: sqlite3.Connection, user: sqlite3.Row) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM holds WHERE user_id = ? ORDER BY id DESC",
        (user["id"],),
    ).fetchall()
    return [hold_to_dict(conn, row) for row in rows]


def get_stay_for_reader(conn: sqlite3.Connection, stay_id: int, user: sqlite3.Row) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM stays WHERE id = ?", (stay_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Stay not found")
    if user["role"] != "staff" and row["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Stay not found")
    return row


def create_stay(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    pad_id: int,
    quantity: int,
    hold_id: int | None,
    idempotency_key: str | None,
) -> dict:
    with write_tx(conn):
        return _create_stay_inner(conn, user, pad_id, quantity, hold_id, idempotency_key)


def _create_stay_inner(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    pad_id: int,
    quantity: int,
    hold_id: int | None,
    idempotency_key: str | None,
) -> dict:
    if idempotency_key:
        existing = conn.execute(
            "SELECT * FROM stays WHERE user_id = ? AND idempotency_key = ?",
            (user["id"], idempotency_key),
        ).fetchone()
        if existing is not None:
            return stay_to_dict(conn, existing)

    pad = _pad(conn, pad_id)
    hold_row = None
    if hold_id is not None:
        hold_row = conn.execute("SELECT * FROM holds WHERE id = ?", (hold_id,)).fetchone()
        if hold_row is None or hold_row["user_id"] != user["id"]:
            raise HTTPException(status_code=404, detail="Hold not found")
        if hold_row["pad_id"] != pad_id:
            raise HTTPException(status_code=409, detail="Hold is for a different pad")
        if hold_row["converted_stay_id"] is not None:
            converted = conn.execute(
                "SELECT * FROM stays WHERE id = ?",
                (hold_row["converted_stay_id"],),
            ).fetchone()
            return stay_to_dict(conn, converted)
        if hold_row["expires_at"] <= iso(now()):
            raise HTTPException(status_code=409, detail="Hold expired")
        quantity = hold_row["quantity"]

    ignore = hold_row["id"] if hold_row is not None else None
    if available_count(conn, pad_id, ignore_hold_id=ignore) < quantity:
        raise HTTPException(status_code=409, detail="Not enough pads available")

    t = now()
    due = t + timedelta(days=pad["stay_nights"])
    cur = conn.execute(
        """
        INSERT INTO stays (
            user_id, pad_id, hold_id, quantity, started_at, due_at, departed_at, idempotency_key
        ) VALUES (?, ?, ?, ?, ?, ?, NULL, ?)
        """,
        (user["id"], pad_id, hold_id, quantity, iso(t), iso(due), idempotency_key),
    )
    stay_id = cur.lastrowid
    if hold_row is not None:
        conn.execute(
            "UPDATE holds SET converted_stay_id = ? WHERE id = ?",
            (stay_id, hold_row["id"]),
        )
    row = conn.execute("SELECT * FROM stays WHERE id = ?", (stay_id,)).fetchone()
    return stay_to_dict(conn, row)


def list_my_stays(conn: sqlite3.Connection, user: sqlite3.Row) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM stays WHERE user_id = ? ORDER BY started_at DESC, id DESC",
        (user["id"],),
    ).fetchall()
    return [stay_to_dict(conn, row) for row in rows]


def list_staff_stays(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM stays ORDER BY started_at DESC, id DESC").fetchall()
    return [stay_to_dict(conn, row) for row in rows]


def depart_stay(conn: sqlite3.Connection, user: sqlite3.Row, stay_id: int) -> dict:
    with write_tx(conn):
        return _depart_stay_inner(conn, user, stay_id)


def _depart_stay_inner(conn: sqlite3.Connection, user: sqlite3.Row, stay_id: int) -> dict:
    row = conn.execute("SELECT * FROM stays WHERE id = ?", (stay_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Stay not found")
    if user["role"] != "staff" and row["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Stay not found")
    if row["departed_at"] is None:
        conn.execute(
            "UPDATE stays SET departed_at = ? WHERE id = ?",
            (iso(now()), stay_id),
        )
        _fulfill_waitlist(conn, row["pad_id"])
        row = conn.execute("SELECT * FROM stays WHERE id = ?", (stay_id,)).fetchone()
    return stay_to_dict(conn, row)


def _fulfill_waitlist(conn: sqlite3.Connection, pad_id: int) -> None:
    waiter = conn.execute(
        """
        SELECT * FROM waitlist
        WHERE pad_id = ? AND fulfilled_hold_id IS NULL
        ORDER BY id ASC
        LIMIT 1
        """,
        (pad_id,),
    ).fetchone()
    if waiter is None or available_count(conn, pad_id) < 1:
        return
    t = now()
    cur = conn.execute(
        """
        INSERT INTO holds (user_id, pad_id, quantity, created_at, expires_at, converted_stay_id)
        VALUES (?, ?, 1, ?, ?, NULL)
        """,
        (
            waiter["user_id"],
            pad_id,
            iso(t),
            iso(t + timedelta(seconds=HOLD_TTL_SECONDS)),
        ),
    )
    conn.execute(
        "UPDATE waitlist SET fulfilled_hold_id = ? WHERE id = ?",
        (cur.lastrowid, waiter["id"]),
    )


def join_waitlist(conn: sqlite3.Connection, user: sqlite3.Row, pad_id: int) -> dict:
    with write_tx(conn):
        return _join_waitlist_inner(conn, user, pad_id)


def _join_waitlist_inner(conn: sqlite3.Connection, user: sqlite3.Row, pad_id: int) -> dict:
    _pad(conn, pad_id)
    if available_count(conn, pad_id) > 0:
        raise HTTPException(status_code=409, detail="Pads are still available")
    existing = conn.execute(
        """
        SELECT * FROM waitlist
        WHERE user_id = ? AND pad_id = ? AND fulfilled_hold_id IS NULL
        """,
        (user["id"], pad_id),
    ).fetchone()
    if existing is not None:
        return {"id": existing["id"], "pad_id": pad_id, "user_id": user["id"]}
    cur = conn.execute(
        "INSERT INTO waitlist (user_id, pad_id, created_at, fulfilled_hold_id) VALUES (?, ?, ?, NULL)",
        (user["id"], pad_id, iso(now())),
    )
    return {"id": cur.lastrowid, "pad_id": pad_id, "user_id": user["id"]}


def idempotency_header(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> str | None:
    if idempotency_key is None:
        return None
    key = idempotency_key.strip()
    return key or None
