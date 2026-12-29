import pytest

from simulator import actions


@pytest.fixture(autouse=True)
def _reset():
    actions.reset()
    yield
    actions.reset()


def test_restart_changes_once():
    r1 = actions.restart("payments", "i-1")
    r2 = actions.restart("payments", "i-1")
    assert r1.changed is True
    assert r2.changed is False


def test_restart_different_instance_is_new():
    r1 = actions.restart("payments", "i-1")
    r2 = actions.restart("payments", "i-2")
    assert r1.changed is True
    assert r2.changed is True


def test_rollback_changes_once():
    r1 = actions.rollback("payments", "2.2")
    r2 = actions.rollback("payments", "2.2")
    assert r1.changed is True
    assert r2.changed is False


def test_rollback_to_current_version_is_noop():
    actions.rollback("payments", "2.2")
    r = actions.rollback("payments", "2.2")
    assert r.changed is False


def test_add_capacity_changes_once():
    r1 = actions.add_capacity("payments", 2)
    r2 = actions.add_capacity("payments", 2)
    assert r1.changed is True
    assert r2.changed is False
    assert r1.metadata["capacity"] == 3


def test_add_capacity_rejects_non_positive():
    with pytest.raises(ValueError, match="amount must be positive"):
        actions.add_capacity("payments", 0)


def test_clear_queue_changes_once():
    r1 = actions.clear_queue("orders")
    r2 = actions.clear_queue("orders")
    assert r1.changed is True
    assert r2.changed is False


def test_actions_are_independent_per_service():
    actions.restart("payments", "i-1")
    r = actions.restart("orders", "i-1")
    assert r.changed is True