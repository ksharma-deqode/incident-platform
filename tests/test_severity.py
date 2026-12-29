import pytest

from core.severity import normalize_severity, severity_rank


def test_normalize_warn_variants():
    assert normalize_severity("WARN") == "warning"
    assert normalize_severity("warning") == "warning"
    assert normalize_severity("Warning") == "warning"
    assert normalize_severity("2") == "warning"


def test_normalize_error_variants():
    assert normalize_severity("ERROR") == "error"
    assert normalize_severity("err") == "error"
    assert normalize_severity("3") == "error"


def test_normalize_critical_variants():
    assert normalize_severity("CRITICAL") == "critical"
    assert normalize_severity("fatal") == "critical"
    assert normalize_severity("4") == "critical"
    assert normalize_severity("5") == "critical"


def test_normalize_debug_and_info():
    assert normalize_severity("DEBUG") == "debug"
    assert normalize_severity("info") == "info"
    assert normalize_severity("1") == "info"


def test_unknown_severity_raises():
    with pytest.raises(ValueError, match="Unknown severity"):
        normalize_severity("banana")


def test_severity_rank_order():
    assert severity_rank("debug") == 0
    assert severity_rank("info") == 1
    assert severity_rank("warning") == 2
    assert severity_rank("error") == 3
    assert severity_rank("critical") == 4


def test_severity_rank_accepts_variants():
    assert severity_rank("WARN") == 2
    assert severity_rank("5") == 4