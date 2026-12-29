"""Severity map: normalise every service's severity to one canonical scale."""
from __future__ import annotations

# Canonical scale, lowest to highest.
SEVERITY_LEVELS = {
    "debug": 0,
    "info": 1,
    "warning": 2,
    "error": 3,
    "critical": 4,
}

# Every known variant → canonical name.
_SEVERITY_ALIASES = {
    # debug
    "debug": "debug",
    "dbg": "debug",
    "0": "debug",
    # info
    "info": "info",
    "information": "info",
    "1": "info",
    # warning
    "warn": "warning",
    "warning": "warning",
    "2": "warning",
    # error
    "err": "error",
    "error": "error",
    "3": "error",
    # critical
    "crit": "critical",
    "critical": "critical",
    "fatal": "critical",
    "4": "critical",
    "5": "critical",
}


def normalize_severity(raw: str | int) -> str:
    """Return the canonical severity name for any known variant.

    Raises ValueError for unknown values.
    """
    key = str(raw).strip().lower()
    if key not in _SEVERITY_ALIASES:
        raise ValueError(f"Unknown severity: {raw!r}")
    return _SEVERITY_ALIASES[key]


def severity_rank(raw: str | int) -> int:
    """Return the numeric rank (0=debug … 4=critical)."""
    return SEVERITY_LEVELS[normalize_severity(raw)]