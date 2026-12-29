"""Standard Event shape and JSON log parser.

Every source (JSON logs, text logs, metrics, alerts, deployments) is
converted into this one shape at the border of the system.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, field_validator


class Event(BaseModel):
    """One event from any source, in one standard shape."""

    service: str
    level: str
    message: str
    time: datetime
    trace_id: str | None = None
    source: str = "json_log"

    @field_validator("time", mode="before")
    @classmethod
    def _ensure_utc(cls, v: Any) -> datetime:
        """Accept ISO strings or datetimes; always return timezone-aware UTC."""
        if isinstance(v, str):
            # Handle trailing 'Z' (UTC) and offsets
            v = v.replace("Z", "+00:00")
            dt = datetime.fromisoformat(v)
        elif isinstance(v, datetime):
            dt = v
        else:
            raise ValueError(f"Unsupported time type: {type(v)}")

        if dt.tzinfo is None:
            # Naive timestamp — assume UTC (Stage 1 time cleaner will
            # handle wrong clocks properly in a later issue)
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)


def parse_json_log(line: str) -> Event:
    """Parse one JSON log line into an Event.

    Raises ValueError with a clear reason on malformed input.
    """
    try:
        data = json.loads(line)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}") from e

    if not isinstance(data, dict):
        raise ValueError("JSON log line must be an object")

    missing = [k for k in ("service", "level", "message", "time") if k not in data]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    return Event(
        service=data["service"],
        level=data["level"],
        message=data["message"],
        time=data["time"],
        trace_id=data.get("trace_id"),
        source="json_log",
    )