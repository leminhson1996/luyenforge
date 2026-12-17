import numpy as np
import pytest

from solution import gradient_descent, mse_loss_and_grad, numerical_gradient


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


def _data(seed=0, n=50):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    w_true = np.array([2.0, -1.0, 0.5])
    y = X @ w_true + 0.7 + 0.01 * rng.normal(size=n)
    return X, y, w_true


# ---------- numerical_gradient ----------

def test_numgrad_quadratic():
    x = np.array([1.0, -2.0, 3.0])
    g = numerical_gradient(lambda v: np.sum(v**2), x)
    np.testing.assert_allclose(g, 2 * x, rtol=1e-6, atol=1e-8)


def test_numgrad_uses_central_difference():
    # f(x) = x^3 at x = 1 with h = 0.01: forward diff ≈ 3.0301, central ≈ 3.0001
    g = numerical_gradient(lambda v: np.sum(v**3), np.array([1.0]), h=1e-2)
    assert abs(g[0] - 3.0) < 2e-4, f"got {g[0]:.6f}: looks like a forward difference"


def test_numgrad_matrix_shape_and_no_mutation():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(3, 4))
    x0 = x.copy()
    A = rng.normal(size=(3, 4))
    g = numerical_gradient(lambda m: np.sum(A * m**2), x)
    assert g.shape == x.shape
    np.testing.assert_allclose(g, 2 * A * x0, rtol=1e-5, atol=1e-7)
    np.testing.assert_array_equal(x, x0, err_msg="numerical_gradient mutated its input")


def test_numgrad_integer_input():
    g = numerical_gradient(lambda v: np.sum(v**2), np.array([1, 2]))
    assert np.asarray(g).dtype == np.float64
    np.testing.assert_allclose(g, [2.0, 4.0], rtol=1e-6)


# ---------- mse_loss_and_grad ----------

def test_mse_hand_computed():
    X = np.array([[1.0], [2.0]])
    y = np.array([1.0, 2.0])
    loss, dw, db = mse_loss_and_grad(X, y, np.array([0.0]), 0.0)
    assert loss == pytest.approx(2.5)  # (1 + 4) / 2
    np.testing.assert_allclose(dw, [-5.0])  # 2/2 * (1·-1 + 2·-2)
    assert float(db) == pytest.approx(-3.0)  # 2/2 * (-1 + -2)


def test_mse_grad_matches_numerical():
    X, y, _ = _data()
    w = np.random.default_rng(1).normal(size=3)
    b = 0.3
    _, dw, db = mse_loss_and_grad(X, y, w, b)
    num_dw = _reference_numgrad(lambda v: mse_loss_and_grad(X, y, v, b)[0], w)
    num_db = _reference_numgrad(lambda v: mse_loss_and_grad(X, y, w, float(v[0]))[0], [b])[0]
    np.testing.assert_allclose(dw, num_dw, rtol=1e-5, atol=1e-7)
    assert float(db) == pytest.approx(num_db, rel=1e-5, abs=1e-7)
    assert np.shape(dw) == w.shape, "a gradient must have the same shape as its parameter"


# ---------- gradient_descent ----------

def test_gd_recovers_parameters():
    X, y, w_true = _data()
    w, b, _ = gradient_descent(X, y, lr=0.1, steps=500)
    np.testing.assert_allclose(w, w_true, atol=0.02)
    assert float(b) == pytest.approx(0.7, abs=0.02)


def test_gd_loss_curve():
    X, y, _ = _data()
    _, _, losses = gradient_descent(X, y, lr=0.1, steps=200)
    losses = np.asarray(losses, dtype=float)
    assert len(losses) == 200
    assert losses[0] == pytest.approx(np.mean(y**2)), "losses[0] should be the loss at w=0, b=0"
    assert np.all(np.diff(losses) <= 1e-12), "loss should never increase at this learning rate"
    assert losses[-1] < 1e-3
