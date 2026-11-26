from __future__ import annotations

from datetime import timedelta

from .auth import hash_password
from .clock import iso, now
from .db import connect, init_schema

HOLD_TTL_SECONDS = 600

USERS = [
    ("avery@nexloan.test", "neighborhood", "Avery Chen", "member"),
    ("blair@nexloan.test", "neighborhood", "Blair Okonkwo", "member"),
    ("casey@nexloan.test", "neighborhood", "Casey Singh", "staff"),
]

ITEMS = [
    ("Circular saw", "power", 1, 3),
    ("Cordless drill", "power", 3, 7),
    ("Pressure washer", "outdoor", 1, 3),
    ("Projector", "media", 2, 7),
    ("DSLR kit", "media", 1, 5),
    ("Folding table", "event", 4, 7),
]


def reset() -> None:
    conn = connect()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("waitlist", "loans", "holds", "sessions", "items", "users"):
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

    for name, category, qty, days in ITEMS:
        conn.execute(
            "INSERT INTO items (name, category, total_quantity, loan_days) VALUES (?, ?, ?, ?)",
            (name, category, qty, days),
        )

    t = now()
    # Avery currently has the circular saw out.
    conn.execute(
        """
        INSERT INTO loans (user_id, item_id, hold_id, quantity, checked_out_at, due_at, returned_at)
        VALUES (1, 1, NULL, 1, ?, ?, NULL)
        """,
        (iso(t - timedelta(days=1)), iso(t + timedelta(days=2))),
    )
    # Avery is holding the only pressure washer until she can pick it up after work.
    conn.execute(
        """
        INSERT INTO holds (user_id, item_id, quantity, created_at, expires_at, converted_loan_id)
        VALUES (1, 3, 1, ?, ?, NULL)
        """,
        (iso(t), iso(t + timedelta(seconds=HOLD_TTL_SECONDS))),
    )
    # Blair returned a projector last month — history for GET /me/loans.
    conn.execute(
        """
        INSERT INTO loans (user_id, item_id, hold_id, quantity, checked_out_at, due_at, returned_at)
        VALUES (2, 4, NULL, 1, ?, ?, ?)
        """,
        (
            iso(t - timedelta(days=40)),
            iso(t - timedelta(days=33)),
            iso(t - timedelta(days=34)),
        ),
    )


if __name__ == "__main__":
    reset()
    print("seeded", __import__("os").environ.get("NEXLOAN_DB", "nexloan.db"))
