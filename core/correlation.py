"""Correlation engine: join alerts into incidents.

Order of joins (from the handbook):
  1. same fingerprint
  2. same trace ID
  3. same service within the time window
  4. dependency between services
"""
from __future__ import annotations


from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from core.dependencies import depends_on, is_dependency
from core.events import Event
from core.fingerprint import fingerprint
from core.time_cleaner import to_utc

DEFAULT_WINDOW = timedelta(minutes=5)


@dataclass
class IncidentGroup:
    """One group of events that belong to the same incident."""

    events: list[Event] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    @property
    def services(self) -> set[str]:
        return {e.service for e in self.events}

    @property
    def first_event_time(self) -> datetime:
        return min(to_utc(e.time) for e in self.events)


def _event_key(event: Event) -> str:
    return fingerprint(event.service, event.message)


def correlate(
    events: list[Event],
    window: timedelta = DEFAULT_WINDOW,
) -> list[IncidentGroup]:
    """Join events into incident groups.

    Returns a list of IncidentGroup. Each group has events and join reasons.
    """
    if not events:
        return []

    # Sort by time so the window logic is deterministic regardless of input order.
    ordered = sorted(events, key=lambda e: to_utc(e.time))

    groups: list[IncidentGroup] = []

    for event in ordered:
        placed = False

        for group in groups:
            reason = _join_reason(event, group, window)
            if reason:
                group.events.append(event)
                group.reasons.append(reason)
                placed = True
                break

        if not placed:
            groups.append(IncidentGroup(events=[event]))

    return groups


def _join_reason(
    event: Event,
    group: IncidentGroup,
    window: timedelta,
) -> str | None:
    """Return a reason string if `event` belongs in `group`, else None."""

    # 1. Same fingerprint
    event_fp = _event_key(event)
    if any(_event_key(e) == event_fp for e in group.events):
        return f"same fingerprint: {event_fp}"

    # 2. Same trace ID
    if event.trace_id and any(e.trace_id == event.trace_id for e in group.events):
        return f"same trace_id: {event.trace_id}"

    # 3. Same service within the time window
    event_time = to_utc(event.time)
    if event.service in group.services:
        for e in group.events:
            if e.service == event.service:
                if abs(event_time - to_utc(e.time)) <= window:
                    return f"same service within {int(window.total_seconds() // 60)}m: {event.service}"
                break

    # 4. Dependency between services, within the time window
    for e in group.events:
        if is_dependency(event.service, e.service):
            if abs(event_time - to_utc(e.time)) <= window:
                return f"dependency: {event.service} <-> {e.service}"

    return None

def find_first_failing_service(
    unhealthy_services: set[str],
) -> str | None:
    """Return the first failing service: unhealthy and no unhealthy dependency.

    Returns None if no service qualifies (e.g. every unhealthy service
    depends on another unhealthy service).
    """
    candidates = [
        s for s in unhealthy_services
        if not any(dep in unhealthy_services for dep in depends_on(s))
    ]
    if not candidates:
        return None
    # Deterministic tie-break: alphabetical
    return sorted(candidates)[0]