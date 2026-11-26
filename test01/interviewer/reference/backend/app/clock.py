from __future__ import annotations

import os
from datetime import datetime, timezone


def now() -> datetime:
    frozen = os.environ.get("NEXLOAN_NOW")
    if frozen:
        parsed = datetime.fromisoformat(frozen.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
