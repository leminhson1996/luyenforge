import pytest

from solution import (
    cac,
    cohort_revenue,
    evaluate,
    ltv,
    ltv_to_cac,
    max_churn_for_ratio,
    payback_months,
)


# ---------- the four formulas ----------

def test_cac():
    assert cac(50_000, 100) == pytest.approx(500)
    assert cac(0, 10) == 0


def test_cac_rejects_zero_customers():
    with pytest.raises(ValueError):
        cac(50_000, 0)
    with pytest.raises(ValueError):
        cac(-1, 10)


def test_ltv():
    assert ltv(100, 0.8, 0.02) == pytest.approx(4_000)
    assert ltv(100, 0.8, 0.05) == pytest.approx(1_600)


def test_ltv_rejects_percent_units():
    with pytest.raises(ValueError):
        ltv(100, 80, 0.02)  # 80 instead of 0.8
    with pytest.raises(ValueError):
        ltv(100, 0.8, 2)  # 2 instead of 0.02


def test_ltv_rejects_zero_churn():
    with pytest.raises(ValueError):
        ltv(100, 0.8, 0)


def test_payback():
    assert payback_months(500, 100, 0.8) == pytest.approx(6.25)
    with pytest.raises(ValueError):
        payback_months(500, 100, 0)
    with pytest.raises(ValueError):
        payback_months(500, 100, 80)


def test_ratio():
    assert ltv_to_cac(4_000, 500) == pytest.approx(8)
    with pytest.raises(ValueError):
        ltv_to_cac(4_000, 0)


# ---------- evaluate ----------

def test_evaluate_healthy():
    r = evaluate(50_000, 100, 100, 0.8, 0.02)
    assert set(r) == {"cac", "ltv", "ratio", "payback_months", "verdict"}
    assert r["cac"] == pytest.approx(500)
    assert r["ltv"] == pytest.approx(4_000)
    assert r["ratio"] == pytest.approx(8)
    assert r["payback_months"] == pytest.approx(6.25)
    assert r["verdict"] == "healthy"


def test_evaluate_good_ratio_but_slow_payback_is_watch():
    # ratio = (100*0.8/0.01)/2000 = 4, but payback = 2000/80 = 25 months
    r = evaluate(200_000, 100, 100, 0.8, 0.01)
    assert r["ratio"] == pytest.approx(4)
    assert r["payback_months"] == pytest.approx(25)
    assert r["verdict"] == "watch"


def test_evaluate_middling_ratio_is_watch():
    # ltv = 50*0.6/0.05 = 600, cac = 300 → ratio 2, payback 10
    assert evaluate(30_000, 100, 50, 0.6, 0.05)["verdict"] == "watch"


def test_evaluate_unprofitable():
    # AI product with thin margin: ltv = 20*0.3/0.10 = 60, cac = 200
    r = evaluate(20_000, 100, 20, 0.3, 0.10)
    assert r["ratio"] == pytest.approx(0.3)
    assert r["verdict"] == "unprofitable"


def test_evaluate_boundaries():
    # ratio exactly 3 counts as healthy: ltv = 96*0.5/0.125 = 384, cac = 128
    r = evaluate(12_800, 100, 96, 0.5, 0.125)
    assert r["ratio"] == pytest.approx(3)
    assert r["verdict"] == "healthy"
    # payback exactly 12 counts as healthy: cac = 600, margin/month = 50
    r = evaluate(60_000, 100, 100, 0.5, 1 / 128)
    assert r["payback_months"] == pytest.approx(12)
    assert r["verdict"] == "healthy"


# ---------- cohorts ----------

def test_cohort_shape_and_first_months():
    rev = cohort_revenue(1_000, 100, 0.1, 3)
    assert rev == pytest.approx([100_000, 90_000, 81_000])
    assert cohort_revenue(1_000, 100, 0.1, 0) == []


def test_cohort_sum_converges_to_ltv_formula():
    # over a long horizon, margin per customer equals the LTV formula
    rev = cohort_revenue(500, 100, 0.02, 2_000)
    per_customer_margin = sum(rev) * 0.8 / 500
    assert per_customer_margin == pytest.approx(ltv(100, 0.8, 0.02), rel=1e-6)


# ---------- sensitivity ----------

def test_max_churn_for_ratio():
    churn = max_churn_for_ratio(3, 500, 100, 0.8)
    assert churn == pytest.approx(80 / 1500)
    assert ltv_to_cac(ltv(100, 0.8, churn), 500) == pytest.approx(3)
