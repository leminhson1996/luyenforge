import pytest

from solution import conditional, mean_and_variance, softmax, surprise


def test_conditional_alert_table():
    assert conditional(9, 10) == pytest.approx(0.9), "P(alert | attack)"
    assert conditional(9, 108) == pytest.approx(0.08333, abs=1e-4), "P(attack | alert)"


def test_mean_and_variance():
    m, v = mean_and_variance([2, 4, 6])
    assert m == pytest.approx(4.0)
    assert v == pytest.approx(8 / 3), "average the squared distances: divide by n, which is 3 here"
    m, v = mean_and_variance([5, 5, 5, 5])
    assert (m, v) == (pytest.approx(5.0), pytest.approx(0.0)), "identical numbers have no spread"


def test_softmax_example():
    p = softmax([2, 1, 0])
    assert len(p) == 3
    assert p == pytest.approx([0.6652, 0.2447, 0.0900], abs=1e-3)


def test_softmax_adds_up_to_one():
    assert sum(softmax([-3, 0.5, 2, 2])) == pytest.approx(1.0)
    assert softmax([7, 7]) == pytest.approx([0.5, 0.5]), "equal scores get equal probabilities"


def test_surprise():
    assert surprise(1.0) == pytest.approx(0.0)
    assert surprise(0.1) == pytest.approx(2.302585, abs=1e-5), "use math.log, the natural log, with a minus sign"
    assert surprise(0.01) > surprise(0.5)
