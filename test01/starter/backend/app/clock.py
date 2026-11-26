from __future__ import annotations

from datetime import datetime, timezone


def now() -> datetime:
    # Starter uses wall-clock local time. Product rules say UTC.
    return datetime.now()


def iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
