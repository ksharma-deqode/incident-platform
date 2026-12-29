import pytest

from core.state_machine import (
    InvalidTransition,
    can_transition,
    transition,
)


def test_forward_path_allowed():
    assert transition("open", "investigating") == "investigating"
    assert transition("investigating", "waiting_approval") == "waiting_approval"
    assert transition("waiting_approval", "repairing") == "repairing"
    assert transition("repairing", "checking") == "checking"
    assert transition("checking", "recovered") == "recovered"
    assert transition("recovered", "closed") == "closed"


def test_any_state_to_with_person():
    for state in ["open", "investigating", "waiting_approval", "repairing", "checking", "recovered"]:
        assert transition(state, "with_person") == "with_person"


def test_open_to_closed_refused_without_reason():
    with pytest.raises(InvalidTransition):
        transition("open", "closed")


def test_open_to_closed_allowed_with_reason():
    assert transition("open", "closed", reason="false alarm") == "closed"


def test_backward_transition_refused():
    with pytest.raises(InvalidTransition):
        transition("investigating", "open")


def test_closed_is_terminal():
    with pytest.raises(InvalidTransition):
        transition("closed", "open")
    with pytest.raises(InvalidTransition):
        transition("closed", "with_person")


def test_with_person_is_terminal():
    with pytest.raises(InvalidTransition):
        transition("with_person", "open")


def test_can_transition_helpers():
    assert can_transition("open", "investigating") is True
    assert can_transition("open", "closed") is False
    assert can_transition("open", "open") is False
    assert can_transition("banana", "open") is False