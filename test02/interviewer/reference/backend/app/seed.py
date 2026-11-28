from __future__ import annotations

from datetime import timedelta

from .auth import hash_password
from .clock import iso, now
from .db import connect, init_schema

HOLD_TTL_SECONDS = 900

USERS = [
    ("drew@padbook.test", "trailhead", "Drew Alvarez", "member"),
    ("ellis@padbook.test", "trailhead", "Ellis Nakamura", "member"),
    ("finn@padbook.test", "trailhead", "Finn Ortega", "staff"),
]

PADS = [
    ("Tent pad", "tent", 4, 2),
    ("Van pad", "vehicle", 2, 3),
    ("RV pull-through", "vehicle", 1, 3),
    ("Accessible pad", "tent", 1, 2),
    ("Group site", "group", 1, 2),
    ("Bike-in pad", "tent", 3, 1),
]


def reset() -> None:
    conn = connect()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("waitlist", "stays", "holds", "sessions", "pads", "users"):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute("PRAGMA foreign_keys = ON")
        init_schema(conn)
        _seed(conn)
        conn.commit()
    finally:
        conn.close()


def _seed(conn) -> None:
    for email, password, name, role in USERS:
        conn.execute(
            "INSERT INTO users (email, password_hash, name, role) VALUES (?, ?, ?, ?)",
            (email, hash_password(password), name, role),
        )

    for name, category, qty, nights in PADS:
        conn.execute(
            "INSERT INTO pads (name, category, total_quantity, stay_nights) VALUES (?, ?, ?, ?)",
            (name, category, qty, nights),
        )

    t = now()
    # Drew is currently overnight on a tent pad.
    conn.execute(
        """
        INSERT INTO stays (user_id, pad_id, hold_id, quantity, started_at, due_at, departed_at)
        VALUES (1, 1, NULL, 1, ?, ?, NULL)
        """,
        (iso(t - timedelta(days=1)), iso(t + timedelta(days=1))),
    )
    # Drew is holding the only RV pull-through until they finish dinner in town.
    conn.execute(
        """
        INSERT INTO holds (user_id, pad_id, quantity, created_at, expires_at, converted_stay_id)
        VALUES (1, 3, 1, ?, ?, NULL)
        """,
        (iso(t), iso(t + timedelta(seconds=HOLD_TTL_SECONDS))),
    )
    # Ellis departed a group site last month — history for GET /me/stays.
    conn.execute(
        """
        INSERT INTO stays (user_id, pad_id, hold_id, quantity, started_at, due_at, departed_at)
        VALUES (2, 5, NULL, 1, ?, ?, ?)
        """,
        (
            iso(t - timedelta(days=40)),
            iso(t - timedelta(days=38)),
            iso(t - timedelta(days=39)),
        ),
    )


if __name__ == "__main__":
    reset()
    print("seeded", __import__("os").environ.get("PADBOOK_DB", "padbook.db"))
