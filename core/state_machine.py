"""Incident state machine: allows only correct moves."""
from __future__ import annotations

# The normal forward path.
FORWARD_PATH = [
    "open",
    "investigating",
    "waiting_approval",
    "repairing",
    "checking",
    "recovered",
    "closed",
]

# Any state can move to this one.
ESCAPE_STATE = "with_person"

# All valid states.
STATES = set(FORWARD_PATH) | {ESCAPE_STATE}


class InvalidTransition(ValueError):
    """Raised when a state transition is not allowed."""


def can_transition(current: str, nxt: str) -> bool:
    """True if moving from `current` to `nxt` is allowed."""
    if current not in STATES:
        return False
    if nxt not in STATES:
        return False
    if current == nxt:
        return False

    # Terminal states cannot move anywhere.
    if current in ("closed", ESCAPE_STATE):
        return False

    # Any non-terminal state can move to with_person.
    if nxt == ESCAPE_STATE:
        return True

    # Only the next step in the forward path.
    cur_idx = FORWARD_PATH.index(current)
    nxt_idx = FORWARD_PATH.index(nxt)
    return nxt_idx == cur_idx + 1


def transition(current: str, nxt: str, reason: str | None = None) -> str:
    """Move from `current` to `nxt`. Returns `nxt`.

    Skipping forward (e.g. open → closed) is only allowed with a reason.
    Raises InvalidTransition otherwise.
    """
    if not can_transition(current, nxt):
        # Allow a forward skip only with a reason
        if (
            current in FORWARD_PATH
            and nxt in FORWARD_PATH
            and FORWARD_PATH.index(nxt) > FORWARD_PATH.index(current)
            and reason
        ):
            return nxt
        raise InvalidTransition(
            f"Cannot move from {current!r} to {nxt!r}"
            + ("" if reason is None else f" (reason={reason!r})")
        )
    return nxt