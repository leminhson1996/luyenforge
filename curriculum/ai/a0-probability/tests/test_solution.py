import numpy as np
import pytest

from solution import (
    bayes_posterior,
    cross_entropy,
    gaussian_mle,
    kl_divergence,
    log_softmax,
    logsumexp,
)


def _reference_numgrad(f, x, h=1e-6):
    x = np.array(x, dtype=np.float64)
    g = np.zeros_like(x)
    for idx in np.ndindex(x.shape):
        old = x[idx]
        x[idx] = old + h
        fp = f(x)
        x[idx] = old - h
        fm = f(x)
        x[idx] = old
        g[idx] = (fp - fm) / (2 * h)
    return g


# ---------- bayes_posterior ----------

def test_bayes_alert_triage_base_rate():
    # 99% detection, 1% false positives, 1 in 1000 events malicious
    p = bayes_posterior(0.001, 0.99, 0.01)
    assert float(p) == pytest.approx(0.00099 / (0.00099 + 0.00999), rel=1e-9), (
        f"got {float(p):.4f}, expected about 0.0902: the denominator is "
        "sensitivity*prior + false_positive_rate*(1 - prior)"
    )
    assert float(bayes_posterior(0.5, 0.8, 0.2)) == pytest.approx(0.8)


def test_bayes_edge_cases():
    assert float(bayes_posterior(0.0, 0.99, 0.01)) == pytest.approx(0.0), "a zero prior stays zero"
    assert float(bayes_posterior(0.3, 0.9, 0.0)) == pytest.approx(1.0), "no false positives: an alert is certain"
    p = bayes_posterior(0.5, 0.0, 0.0)
    assert p == 0.0, "when P(E) == 0, return 0.0 instead of dividing by zero"


# ---------- gaussian_mle ----------

def test_gaussian_mle_divides_by_n():
    mu, sigma2 = gaussian_mle(np.array([1, 2, 3, 4]))
    assert float(mu) == pytest.approx(2.5)
    assert float(sigma2) == pytest.approx(1.25), (
        f"got {float(sigma2):.4f}: the MLE variance divides by n (1.25), not n - 1 (1.6667)"
    )
    x = np.random.default_rng(0).normal(loc=3.0, scale=2.0, size=500)
    mu, sigma2 = gaussian_mle(x)
    assert float(mu) == pytest.approx(np.mean(x), rel=1e-12)
    assert float(sigma2) == pytest.approx(np.var(x), rel=1e-12)


# ---------- logsumexp ----------

def test_logsumexp_matches_naive_on_small_values_and_axes():
    rng = np.random.default_rng(1)
    z = rng.normal(size=(3, 4))
    z0 = z.copy()
    for axis in (0, 1, -1):
        out = logsumexp(z, axis=axis)
        expected = np.log(np.sum(np.exp(z0), axis=axis))
        assert np.shape(out) == expected.shape, f"axis={axis}: expected shape {expected.shape}, got {np.shape(out)}"
        np.testing.assert_allclose(out, expected, rtol=1e-12)
    np.testing.assert_allclose(logsumexp(z), np.log(np.sum(np.exp(z0), axis=-1)), rtol=1e-12, err_msg="the default axis is -1")
    np.testing.assert_array_equal(z, z0, err_msg="logsumexp mutated its input")


def test_logsumexp_is_stable_for_huge_and_tiny_values():
    big = logsumexp(np.array([1000.0, 1000.0]))
    small = logsumexp(np.array([-1000.0, -1000.0]))
    mixed = logsumexp(np.array([[1000.0, 0.0, -1000.0], [-5.0, -5.0, -5.0]]), axis=1)
    assert float(big) == pytest.approx(1000.0 + np.log(2.0), rel=1e-12), "exp(1000) overflows: subtract the max first"
    assert float(small) == pytest.approx(-1000.0 + np.log(2.0), rel=1e-12), "exp(-1000) underflows to 0: subtract the max first"
    np.testing.assert_allclose(mixed, [1000.0, -5.0 + np.log(3.0)], rtol=1e-12)


# ---------- log_softmax ----------

def test_log_softmax_normalises_and_keeps_shape():
    rng = np.random.default_rng(2)
    z = rng.normal(size=(2, 3, 5))
    out = log_softmax(z)
    assert out.shape == z.shape
    np.testing.assert_allclose(np.exp(out).sum(axis=-1), 1.0, rtol=1e-12, err_msg="probabilities must sum to 1 over the last axis")
    e = np.exp(z)
    np.testing.assert_allclose(out, np.log(e / e.sum(axis=-1, keepdims=True)), rtol=1e-10, atol=1e-12)
    np.testing.assert_allclose(log_softmax(np.array([0.0, 0.0])), [np.log(0.5)] * 2, rtol=1e-12, err_msg="1-D input must work")


def test_log_softmax_is_stable_for_large_logits():
    out = log_softmax(np.array([[1000.0, 0.0], [1000.0, 1000.0], [-1000.0, 0.0]]))
    assert np.all(np.isfinite(out)), "log_softmax must never return inf or nan: do not take log(softmax(z))"
    np.testing.assert_allclose(out, [[0.0, -1000.0], [np.log(0.5), np.log(0.5)], [-1000.0, 0.0]], atol=1e-9)


# ---------- cross_entropy ----------

def test_cross_entropy_uniform_logits():
    loss, d = cross_entropy(np.zeros((4, 5)), np.array([0, 1, 2, 3]))
    assert float(loss) == pytest.approx(np.log(5.0)), "uniform predictions over C classes cost log(C)"
    assert np.shape(d) == (4, 5), "a gradient must have the same shape as its parameter"
    expected = np.full((4, 5), 0.2 / 4)
    expected[np.arange(4), [0, 1, 2, 3]] -= 1.0 / 4
    np.testing.assert_allclose(d, expected, atol=1e-12, err_msg="dlogits = (softmax - one_hot) / n. Did you divide by n?")


def test_cross_entropy_grad_matches_numerical():
    rng = np.random.default_rng(3)
    logits = rng.normal(size=(6, 4))
    labels = rng.integers(0, 4, size=6)
    logits0 = logits.copy()
    loss, d = cross_entropy(logits, labels)
    np.testing.assert_array_equal(logits, logits0, err_msg="cross_entropy mutated its logits")
    p = np.exp(logits0) / np.exp(logits0).sum(axis=1, keepdims=True)
    assert float(loss) == pytest.approx(-np.mean(np.log(p[np.arange(6), labels])), rel=1e-10)
    num = _reference_numgrad(lambda z: cross_entropy(z, labels)[0], logits0)
    np.testing.assert_allclose(d, num, rtol=1e-5, atol=1e-7)
    np.testing.assert_allclose(np.sum(d, axis=1), 0.0, atol=1e-12, err_msg="each row of dlogits sums to zero")


def test_cross_entropy_is_stable_when_confident():
    logits = np.array([[1000.0, 0.0, 0.0], [1000.0, 0.0, 0.0]])
    right, d_right = cross_entropy(logits, np.array([0, 0]))
    wrong, d_wrong = cross_entropy(logits, np.array([1, 0]))
    assert float(right) == pytest.approx(0.0, abs=1e-9)
    assert float(wrong) == pytest.approx(500.0, rel=1e-9), (
        "confidently wrong on one of two rows should cost 1000 / 2. "
        "inf here means you took log of a probability that underflowed to 0"
    )
    assert np.all(np.isfinite(d_right)) and np.all(np.isfinite(d_wrong))
    np.testing.assert_allclose(d_wrong, [[0.5, -0.5, 0.0], [0.0, 0.0, 0.0]], atol=1e-9)


# ---------- kl_divergence ----------

def test_kl_hand_computed_and_asymmetric():
    p = np.array([0.5, 0.5])
    q = np.array([0.9, 0.1])
    assert float(kl_divergence(p, p)) == pytest.approx(0.0, abs=1e-12)
    assert float(kl_divergence(p, q)) == pytest.approx(0.5 * np.log(0.5 / 0.9) + 0.5 * np.log(0.5 / 0.1), rel=1e-10)
    assert float(kl_divergence(q, p)) == pytest.approx(0.9 * np.log(0.9 / 0.5) + 0.1 * np.log(0.1 / 0.5), rel=1e-10), (
        "KL is not symmetric: the weights come from the first argument"
    )


def test_kl_is_non_negative_on_random_distributions():
    rng = np.random.default_rng(4)
    for _ in range(5):
        p, q = rng.dirichlet(np.ones(6)), rng.dirichlet(np.ones(6))
        kl = float(kl_divergence(p, q))
        assert kl > 0.0
        assert kl == pytest.approx(np.sum(p * np.log(p / q)), rel=1e-10)


def test_kl_handles_zeros():
    kl = kl_divergence(np.array([0.5, 0.5, 0.0]), np.array([0.25, 0.25, 0.5]))
    both_zero = kl_divergence(np.array([1.0, 0.0]), np.array([1.0, 0.0]))
    assert float(kl) == pytest.approx(np.log(2.0), rel=1e-10), "terms with p == 0 contribute 0 (0 * log 0 is nan in NumPy)"
    assert float(both_zero) == pytest.approx(0.0, abs=1e-12)
    assert kl_divergence(np.array([0.5, 0.5]), np.array([1.0, 0.0])) == float("inf"), (
        "q == 0 where p > 0 means infinite divergence"
    )
