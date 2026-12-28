from core.fingerprint import fingerprint


def test_fingerprint_removes_numbers_and_ids():
    a = fingerprint("payments", "Timeout after 3021 ms for order 4512")
    b = fingerprint("payments", "Timeout after 5170 ms for order 4877")
    assert a == b == "payments|timeout after # ms for order #"


def test_fingerprint_removes_hex_request_id():
    assert fingerprint("orders", "Payments call failed, request 9f8e7d6c5b") == \
           "orders|payments call failed, request #"


def test_fingerprint_keeps_service_separate():
    assert fingerprint("payments", "Timeout") != fingerprint("orders", "Timeout")


def test_fingerprint_collapses_whitespace_and_case():
    assert fingerprint("payments", "  TIMEOUT   after 12 ms ") == \
           "payments|timeout after # ms"