"""D0 · Unit economics.

Model one customer. Plain Python, no libraries.
Money is in dollars. gross_margin and monthly_churn are FRACTIONS (0.8, 0.02).
Raise ValueError on invalid input.
"""
from __future__ import annotations


def cac(sales_marketing_spend: float, new_customers: int) -> float:
    """Customer acquisition cost. new_customers must be > 0, spend must be >= 0."""
    raise NotImplementedError


def ltv(arpu_monthly: float, gross_margin: float, monthly_churn: float) -> float:
    """Gross-margin lifetime value.

    gross_margin must be within [0, 1]. monthly_churn must be within (0, 1].
    """
    raise NotImplementedError


def payback_months(cac_value: float, arpu_monthly: float, gross_margin: float) -> float:
    """Months of gross margin needed to earn back CAC.

    arpu_monthly * gross_margin must be > 0, and gross_margin within [0, 1].
    """
    raise NotImplementedError


def ltv_to_cac(ltv_value: float, cac_value: float) -> float:
    """The LTV:CAC ratio. cac_value must be > 0."""
    raise NotImplementedError


def evaluate(
    sales_marketing_spend: float,
    new_customers: int,
    arpu_monthly: float,
    gross_margin: float,
    monthly_churn: float,
) -> dict:
    """Return {"cac", "ltv", "ratio", "payback_months", "verdict"}.

    verdict: "healthy"      if ratio >= 3 and payback_months <= 12
             "unprofitable" if ratio < 1
             "watch"        otherwise
    """
    raise NotImplementedError


def cohort_revenue(customers: int, arpu_monthly: float, monthly_churn: float, months: int) -> list[float]:
    """Revenue per month for one cohort with constant churn.

    Month 1 is customers * arpu_monthly; each later month keeps (1 - churn) of the previous.
    Returns a list of length `months`.
    """
    raise NotImplementedError


def max_churn_for_ratio(target_ratio: float, cac_value: float, arpu_monthly: float, gross_margin: float) -> float:
    """The highest monthly churn that still reaches target_ratio LTV:CAC."""
    raise NotImplementedError
