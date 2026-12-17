"""Warm-up · Chance, averages and logs.

Plain Python only. math.exp(x) is e^x and math.log(x) is the natural log.
Press ▶ Run tests to grade your work.
"""
import math


def conditional(both, b_total):
    """P(A | B) from counts.

    both: number of cases where A and B are both true.
    b_total: number of cases where B is true.
    conditional(9, 10) -> 0.9
    """
    raise NotImplementedError


def mean_and_variance(xs):
    """Return (mean, variance). Variance is the average squared distance from the mean.

    mean_and_variance([2, 4, 6]) -> (4.0, 2.666...)
    """
    raise NotImplementedError


def softmax(scores):
    """Turn raw scores into probabilities, as a list.

    Step 1: e^x of every score. Step 2: divide each by the total.
    softmax([2, 1, 0]) -> about [0.67, 0.24, 0.09]
    """
    raise NotImplementedError


def surprise(p):
    """Minus the natural log of p.

    surprise(1.0) -> 0, surprise(0.1) -> about 2.30
    """
    raise NotImplementedError
