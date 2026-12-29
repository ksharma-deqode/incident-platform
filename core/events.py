"""Standard Event shape and JSON log parser.

Every source (JSON logs, text logs, metrics, alerts, deployments) is
converted into this one shape at the border of the system.
"""
from __future__ import annotations

import json
import re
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


_TEXT_LOG_RE = re.compile(
    r"^(?P<time>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+"
    r"(?P<level>[A-Za-z]+|\d+)\s+"
    r"(?P<service>[A-Za-z0-9_-]+)\s+"
    r"(?P<message>.+)$"
)


def parse_text_log(line: str) -> Event:
    """Parse one plain-text log line into an Event.

    Format: <time> <level> <service> <message>
    Example: 2026-01-15 14:07:22 ERROR payments Timeout after 3021 ms
    """
    line = line.strip()
    m = _TEXT_LOG_RE.match(line)
    if not m:
        raise ValueError(f"Unrecognised text log format: {line!r}")

    return Event(
        service=m.group("service"),
        level=m.group("level"),
        message=m.group("message"),
        time=m.group("time"),
        trace_id=None,
        source="text_log",
    )

_METRIC_RE = re.compile(
    r"^(?P<service_metric>[A-Za-z0-9_.-]+)\s+"
    r"(?P<value>-?\d+(?:\.\d+)?)\s+"
    r"(?P<time>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)$"
)


def parse_metric(line: str) -> Event:
    """Parse one metric line into an Event.

    Format: <service>.<metric> <value> <time>
    Example: payments.db_connections 100 2026-01-15T14:07:22Z

    The metric name and value are encoded in the message so downstream
    code can read them without re-parsing.
    """
    line = line.strip()
    m = _METRIC_RE.match(line)
    if not m:
        raise ValueError(f"Unrecognised metric format: {line!r}")

    service_metric = m.group("service_metric")
    if "." not in service_metric:
        raise ValueError(
            f"Metric must be '<service>.<metric>', got: {service_metric!r}"
        )
    service, metric_name = service_metric.split(".", 1)
    value = m.group("value")

    return Event(
        service=service,
        level="INFO",
        message=f"{metric_name}={value}",
        time=m.group("time"),
        trace_id=None,
        source="metric",
    )