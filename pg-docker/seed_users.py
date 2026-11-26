"""Create a users table in the local Postgres container and insert a few rows."""

import time

import psycopg

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/app"

USERS = [
    ("ada@example.com", "Ada Lovelace"),
    ("grace@example.com", "Grace Hopper"),
    ("katherine@example.com", "Katherine Johnson"),
]


def connect(attempts: int = 30) -> psycopg.Connection:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            return psycopg.connect(DATABASE_URL)
        except psycopg.OperationalError as exc:
            last_error = exc
            time.sleep(1)
    raise SystemExit(f"Could not connect to {DATABASE_URL}: {last_error}")


def main() -> None:
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL
                )
                """
            )
            cur.executemany(
                """
                INSERT INTO users (email, name)
                VALUES (%s, %s)
                ON CONFLICT (email) DO NOTHING
                """,
                USERS,
            )
            cur.execute("SELECT id, email, name FROM users ORDER BY id")
            rows = cur.fetchall()

        conn.commit()

    print(f"users ({len(rows)} rows)")
    for user_id, email, name in rows:
        print(f"  {user_id}: {name} <{email}>")


if __name__ == "__main__":
    main()
