from __future__ import annotations

import os
import sqlite3
from collections.abc import Generator

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('member', 'staff'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    total_quantity INTEGER NOT NULL,
    loan_days INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS holds (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    quantity INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    converted_loan_id INTEGER
);

CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    hold_id INTEGER,
    quantity INTEGER NOT NULL,
    checked_out_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    returned_at TEXT,
    idempotency_key TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS loans_idemp
    ON loans(user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;

CREATE TABLE IF NOT EXISTS waitlist (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    created_at TEXT NOT NULL,
    fulfilled_hold_id INTEGER REFERENCES holds(id)
);
"""


def db_path() -> str:
    return os.environ.get("NEXLOAN_DB", "nexloan.db")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), timeout=8.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = connect()
    try:
        yield conn
    finally:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        conn.close()


def begin_write(conn: sqlite3.Connection) -> None:
    conn.execute("BEGIN IMMEDIATE")


def write_tx(conn: sqlite3.Connection):
    from contextlib import contextmanager

    @contextmanager
    def _tx():
        begin_write(conn)
        try:
            yield
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise

    return _tx()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
