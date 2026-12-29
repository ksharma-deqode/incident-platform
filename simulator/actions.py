"""Simulator actions: restart, rollback, add capacity, clear queue.

Every action is idempotent: calling it twice with the same arguments
produces one result. Each action logs what it did.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# In-memory record of what each service is doing.
# Keyed by service name.
_service_state: dict[str, dict] = {}

# Records of actions already applied, so repeats are no-ops.
_applied: set[tuple] = set()


def _state(service: str) -> dict:
    return _service_state.setdefault(
        service,
        {
            "version": None,
            "capacity": 1,
            "queue_cleared_at": None,
            "restarted_instances": set(),
        },
    )


@dataclass
class ActionResult:
    """What an action did. `changed` is False if it was a repeat (idempotent)."""

    action: str
    service: str
    changed: bool
    detail: str
    metadata: dict = field(default_factory=dict)


def restart(service: str, instance: str = "default") -> ActionResult:
    """Restart one instance of a service. Idempotent per (service, instance)."""
    key = ("restart", service, instance)
    state = _state(service)
    if key in _applied:
        logger.info("restart %s/%s already applied — no-op", service, instance)
        return ActionResult(
            action="restart",
            service=service,
            changed=False,
            detail=f"instance {instance} already restarted",
        )
    _applied.add(key)
    state["restarted_instances"].add(instance)
    logger.info("restart %s/%s applied", service, instance)
    return ActionResult(
        action="restart",
        service=service,
        changed=True,
        detail=f"restarted instance {instance}",
        metadata={"instance": instance},
    )


def rollback(service: str, version: str) -> ActionResult:
    """Roll a service back to `version`. Idempotent per (service, version)."""
    key = ("rollback", service, version)
    state = _state(service)
    if key in _applied or state["version"] == version:
        logger.info("rollback %s to %s already applied — no-op", service, version)
        return ActionResult(
            action="rollback",
            service=service,
            changed=False,
            detail=f"already at version {version}",
        )
    _applied.add(key)
    state["version"] = version
    logger.info("rollback %s to %s applied", service, version)
    return ActionResult(
        action="rollback",
        service=service,
        changed=True,
        detail=f"rolled back to version {version}",
        metadata={"version": version},
    )


def add_capacity(service: str, amount: int = 1) -> ActionResult:
    """Add `amount` capacity to a service. Idempotent per (service, amount)."""
    if amount <= 0:
        raise ValueError("amount must be positive")
    key = ("add_capacity", service, amount)
    state = _state(service)
    if key in _applied:
        logger.info("add_capacity %s +%s already applied — no-op", service, amount)
        return ActionResult(
            action="add_capacity",
            service=service,
            changed=False,
            detail=f"capacity +{amount} already applied",
        )
    _applied.add(key)
    state["capacity"] += amount
    logger.info("add_capacity %s +%s applied (now %s)", service, amount, state["capacity"])
    return ActionResult(
        action="add_capacity",
        service=service,
        changed=True,
        detail=f"capacity increased by {amount} (now {state['capacity']})",
        metadata={"amount": amount, "capacity": state["capacity"]},
    )


def clear_queue(service: str) -> ActionResult:
    """Clear a stuck queue for a service. Idempotent per service."""
    key = ("clear_queue", service)
    state = _state(service)
    if key in _applied:
        logger.info("clear_queue %s already applied — no-op", service)
        return ActionResult(
            action="clear_queue",
            service=service,
            changed=False,
            detail="queue already cleared",
        )
    _applied.add(key)
    state["queue_cleared_at"] = True
    logger.info("clear_queue %s applied", service)
    return ActionResult(
        action="clear_queue",
        service=service,
        changed=True,
        detail="queue cleared",
    )


def reset() -> None:
    """Clear all simulator state. For tests only."""
    _service_state.clear()
    _applied.clear()