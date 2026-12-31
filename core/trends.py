"""Trend anomaly detection."""
from __future__ import annotations


def is_anomalous(value: float, p95: float) -> bool:
    """True if value is above the p95 normal level."""
    return value > p95