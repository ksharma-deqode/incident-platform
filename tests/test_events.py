import json
from datetime import datetime, timezone

import pytest

from core.events import Event, parse_json_log


def test_parse_valid_json_log():
    line = json.dumps({
        "service": "payments",
        "level": "ERROR",
        "message": "Timeout after 3021 ms for order 4512",
        "time": "2026-01-15T14:07:22Z",
    })
    event = parse_json_log(line)
    assert event.service == "payments"
    assert event.level == "ERROR"
    assert event.message == "Timeout after 3021 ms for order 4512"
    assert event.time == datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    assert event.trace_id is None
    assert event.source == "json_log"


def test_parse_json_log_with_trace_id():
    line = json.dumps({
        "service": "orders",
        "level": "ERROR",
        "message": "Payments call failed",
        "time": "2026-01-15T14:07:22+00:00",
        "trace_id": "9f8e7d6c5b",
    })
    event = parse_json_log(line)
    assert event.trace_id == "9f8e7d6c5b"


def test_parse_malformed_json_raises():
    with pytest.raises(ValueError, match="Invalid JSON"):
        parse_json_log("{not valid json")


def test_parse_json_missing_fields_raises():
    line = json.dumps({"service": "payments", "level": "ERROR"})
    with pytest.raises(ValueError, match="Missing required fields"):
        parse_json_log(line)


def test_event_time_normalised_to_utc():
    e = Event(
        service="payments",
        level="ERROR",
        message="x",
        time="2026-01-15T14:07:22+05:30",
    )
    assert e.time.tzinfo == timezone.utc
    assert e.time.hour == 8  # 14:07 +05:30 → 08:37 UTC

from core.events import parse_text_log


def test_parse_text_log_valid():
    line = "2026-01-15 14:07:22 ERROR payments Timeout after 3021 ms for order 4512"
    event = parse_text_log(line)
    assert event.service == "payments"
    assert event.level == "ERROR"
    assert event.message == "Timeout after 3021 ms for order 4512"
    assert event.time == datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    assert event.source == "text_log"


def test_parse_text_log_malformed_raises():
    with pytest.raises(ValueError, match="Unrecognised text log format"):
        parse_text_log("this is not a log line")


def test_parse_text_log_message_with_spaces():
    line = "2026-01-15 14:07:22 WARN orders Payments call failed, request 9f8e7d6c5b"
    event = parse_text_log(line)
    assert event.message == "Payments call failed, request 9f8e7d6c5b"

from core.events import parse_metric


def test_parse_metric_valid():
    line = "payments.db_connections 100 2026-01-15T14:07:22Z"
    event = parse_metric(line)
    assert event.service == "payments"
    assert event.level == "INFO"
    assert event.message == "db_connections=100"
    assert event.time == datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    assert event.source == "metric"


def test_parse_metric_float_value():
    line = "payments.cpu_usage 0.87 2026-01-15T14:07:22Z"
    event = parse_metric(line)
    assert event.message == "cpu_usage=0.87"


def test_parse_metric_missing_dot_raises():
    line = "db_connections 100 2026-01-15T14:07:22Z"
    with pytest.raises(ValueError, match="must be '<service>.<metric>'"):
        parse_metric(line)


def test_parse_metric_malformed_raises():
    with pytest.raises(ValueError, match="Unrecognised metric format"):
        parse_metric("not a metric line")

from core.events import parse_alert, parse_deployment


def test_parse_alert_valid():
    event = parse_alert({
        "service": "payments",
        "severity": "critical",
        "message": "DB connections exhausted",
        "time": "2026-01-15T14:07:22Z",
    })
    assert event.service == "payments"
    assert event.level == "critical"
    assert event.message == "DB connections exhausted"
    assert event.source == "alert"


def test_parse_alert_accepts_level_key():
    event = parse_alert({
        "service": "orders",
        "level": "warning",
        "message": "slow response",
        "time": "2026-01-15T14:07:22Z",
    })
    assert event.level == "warning"


def test_parse_alert_missing_fields_raises():
    with pytest.raises(ValueError, match="Alert missing required fields"):
        parse_alert({"service": "payments"})


def test_parse_deployment_valid():
    event = parse_deployment({
        "service": "payments",
        "version": "2.3",
        "deployed_at": "2026-01-15T14:02:00Z",
        "deployed_by": "alice",
    })
    assert event.service == "payments"
    assert event.level == "INFO"
    assert event.message == "deployed version=2.3 by=alice"
    assert event.time == datetime(2026, 1, 15, 14, 2, 0, tzinfo=timezone.utc)
    assert event.source == "deployment"


def test_parse_deployment_missing_fields_raises():
    with pytest.raises(ValueError, match="Deployment missing required fields"):
        parse_deployment({"service": "payments"})