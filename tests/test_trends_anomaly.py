from core.trends import is_anomalous

def test_is_anomalous_true():
    assert is_anomalous(100.0, 80.0) is True

def test_is_anomalous_false():
    assert is_anomalous(70.0, 80.0) is False

def test_is_anomalous_equal_is_false():
    assert is_anomalous(80.0, 80.0) is False