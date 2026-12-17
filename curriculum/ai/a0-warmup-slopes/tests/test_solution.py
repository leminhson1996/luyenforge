import pytest

from solution import minimise, slope, step_downhill


def test_slope_of_x_squared():
    assert slope(lambda x: x**2, 3.0) == pytest.approx(6.0, abs=1e-5)
    assert slope(lambda x: x**2, -2.0) == pytest.approx(-4.0, abs=1e-5)


def test_slope_of_lines_and_constants():
    assert slope(lambda x: 3 * x + 7, 10.0) == pytest.approx(3.0, abs=1e-5)
    assert slope(lambda x: 5.0, 1.0) == pytest.approx(0.0, abs=1e-9), "a constant never changes"


def test_slope_nudges_both_ways():
    # x**3 at 1 with a big nudge: one-sided gives 3.31, two-sided gives 3.01
    got = slope(lambda x: x**3, 1.0, h=0.1)
    assert got == pytest.approx(3.01, abs=1e-6), f"got {got:.4f}: use f(x+h) - f(x-h), divided by 2h"


def test_chain_rule_example():
    assert slope(lambda x: (3 * x + 1) ** 2, 1.0) == pytest.approx(24.0, abs=1e-4), "the worked example from section 5"


def test_step_downhill():
    assert step_downhill(3, 6, 0.1) == pytest.approx(2.4)
    assert step_downhill(-2, -4, 0.1) == pytest.approx(-1.6), "with a negative slope, downhill is to the right"


def test_minimise_counts_steps():
    assert minimise(lambda x: x**2, 3.0, lr=0.1, steps=0) == 3.0
    assert minimise(lambda x: x**2, 3.0, lr=0.1, steps=3) == pytest.approx(1.536, abs=1e-5), "see the table in section 7"


def test_minimise_finds_the_bottom():
    assert minimise(lambda x: (x - 4) ** 2 + 1, 0.0) == pytest.approx(4.0, abs=1e-3)
    assert minimise(lambda x: (x + 2) ** 2, 5.0) == pytest.approx(-2.0, abs=1e-3)
