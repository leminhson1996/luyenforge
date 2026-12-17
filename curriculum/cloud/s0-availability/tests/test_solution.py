import pytest

from solution import cheapest_dr, downtime_minutes, in_parallel, in_series, stack_availability

DR = [
    {"name": "active-active", "rto": 1, "rpo": 1, "cost": 100},
    {"name": "backup", "rto": 720, "rpo": 1440, "cost": 5},
    {"name": "warm-standby", "rto": 10, "rpo": 1, "cost": 50},
    {"name": "pilot-light", "rto": 45, "rpo": 5, "cost": 20},
]


def test_downtime():
    assert downtime_minutes(0.999) == pytest.approx(43.2)
    assert downtime_minutes(0.9999, days=365) == pytest.approx(52.56)
    assert downtime_minutes(1.0) == pytest.approx(0)


def test_series():
    assert in_series([0.999, 0.999, 0.999]) == pytest.approx(0.997002999)
    assert in_series([0.5, 0.8]) == pytest.approx(0.4)


def test_parallel():
    assert in_parallel(0.99, 2) == pytest.approx(0.9999), "multiply the failure probabilities, not the availabilities"
    assert in_parallel(0.9, 1) == pytest.approx(0.9)
    assert in_parallel(0.9, 3) == pytest.approx(0.999)


def test_stack():
    got = stack_availability([(0.9999, 1), (0.99, 2), (0.995, 2)])
    assert got == pytest.approx(0.9999 * 0.9999 * 0.999975)


def test_cheapest_dr():
    assert cheapest_dr(DR, rto=60, rpo=15) == "pilot-light"
    assert cheapest_dr(DR, rto=1440, rpo=1440) == "backup"
    assert cheapest_dr(DR, rto=60, rpo=2) == "warm-standby", "both limits must hold: pilot-light loses up to 5 minutes"
    assert cheapest_dr(DR, rto=0.5, rpo=0.5) is None
