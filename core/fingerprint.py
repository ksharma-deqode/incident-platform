"""Fingerprint: turn a noisy alert message into a stable pattern."""
import re

_NUMBER_RE = re.compile(r"[0-9a-f]{8,}|\d+(\.\d+)?")


def fingerprint(service: str, message: str) -> str:
    """Return a stable key for an alert, ignoring IDs, numbers and times.

    Example:
        fingerprint("payments", "Timeout after 3021 ms for order 4512")
        == "payments|timeout after # ms for order #"
    """
    text = _NUMBER_RE.sub("#", message.lower())
    text = " ".join(text.split())
    return f"{service}|{text}"