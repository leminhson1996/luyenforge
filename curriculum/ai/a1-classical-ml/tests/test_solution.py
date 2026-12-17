import warnings

import numpy as np
import pytest

from solution import (
    bce_loss_and_grad,
    fit_logistic,
    precision_recall,
    sigmoid,
    standardize,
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


def _data(seed=0, n=200):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    w_true = np.array([2.0, -3.0, 0.0])
    logits = X @ w_true + 0.5 + 0.5 * rng.normal(size=n)
    y = (logits > 0).astype(np.float64)
    return X, y


# ---------- sigmoid ----------

def test_sigmoid_known_values_and_shape():
    assert float(sigmoid(0.0)) == pytest.approx(0.5)
    z = np.array([[-2.0, -0.5, 0.0], [0.5, 2.0, 30.0]])
    s = sigmoid(z)
    assert np.shape(s) == z.shape
    np.testing.assert_allclose(s, 1.0 / (1.0 + np.exp(-z)), rtol=1e-12)
    np.testing.assert_allclose(s + sigmoid(-z), 1.0, rtol=1e-12, err_msg="sigmoid(z) + sigmoid(-z) must be 1")


def test_sigmoid_is_stable_for_large_inputs():
    z = np.array([-1000.0, -745.0, -40.0, 40.0, 745.0, 1000.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an overflow RuntimeWarning fails the test
        s = sigmoid(z)
    assert np.all(np.isfinite(s)), f"got {s}"
    assert s[0] == pytest.approx(0.0, abs=1e-12)
    assert s[-1] == pytest.approx(1.0, abs=1e-12)
    assert s[2] == pytest.approx(np.exp(-40.0), rel=1e-9), "the negative tail lost precision"
    assert np.all(np.diff(s) >= 0), "sigmoid must be non-decreasing"


# ---------- bce_loss_and_grad ----------

def test_bce_hand_computed_at_zero_weights():
    X = np.array([[1.0, 2.0], [3.0, -1.0], [0.0, 1.0], [2.0, 2.0]])
    y = np.array([1.0, 0.0, 0.0, 1.0])
    loss, dw, db = bce_loss_and_grad(X, y, np.zeros(2), 0.0)
    assert float(loss) == pytest.approx(np.log(2.0)), "with w = 0 every p is 0.5, so the loss is ln 2"
    np.testing.assert_allclose(dw, [0.0, -0.5], atol=1e-12)  # X.T @ (0.5 - y) / 4
    assert float(db) == pytest.approx(0.0, abs=1e-12)
    assert np.shape(dw) == (2,), "a gradient must have the same shape as its parameter"


def test_bce_grad_matches_numerical():
    X, y = _data()
    w = np.random.default_rng(1).normal(size=3)
    b = -0.3
    _, dw, db = bce_loss_and_grad(X, y, w, b)
    num_dw = _reference_numgrad(lambda v: bce_loss_and_grad(X, y, v, b)[0], w)
    num_db = _reference_numgrad(lambda v: bce_loss_and_grad(X, y, w, float(v[0]))[0], [b])[0]
    np.testing.assert_allclose(dw, num_dw, rtol=1e-5, atol=1e-7)
    assert float(db) == pytest.approx(num_db, rel=1e-5, abs=1e-7)


def test_bce_l2_changes_loss_and_dw_but_not_db():
    X, y = _data()
    w = np.array([0.5, -1.5, 2.0])
    b = 4.0
    loss0, dw0, db0 = bce_loss_and_grad(X, y, w, b, l2=0.0)
    loss1, dw1, db1 = bce_loss_and_grad(X, y, w, b, l2=0.4)
    assert float(loss1) - float(loss0) == pytest.approx(0.2 * np.sum(w**2)), "penalty is (l2 / 2) * sum(w ** 2)"
    np.testing.assert_allclose(np.asarray(dw1) - np.asarray(dw0), 0.4 * w, rtol=1e-9, atol=1e-12)
    assert float(db1) == pytest.approx(float(db0)), "the bias must not be regularised"
    num_dw = _reference_numgrad(lambda v: bce_loss_and_grad(X, y, v, b, l2=0.4)[0], w)
    np.testing.assert_allclose(dw1, num_dw, rtol=1e-5, atol=1e-7)


def test_bce_is_finite_when_confidently_wrong():
    X = np.array([[1000.0], [-1000.0]])
    y = np.array([0.0, 1.0])  # both predictions are as wrong as possible
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        loss, dw, db = bce_loss_and_grad(X, y, np.array([1.0]), 0.0)
    assert np.isfinite(loss), f"loss is {loss}: log(0) leaked through"
    assert float(loss) > 10.0, "a confidently wrong model must have a large loss"
    np.testing.assert_allclose(dw, [1000.0], rtol=1e-9)  # (1000 * 1 + -1000 * -1) / 2
    assert float(db) == pytest.approx(0.0, abs=1e-9)


# ---------- fit_logistic ----------

def test_fit_learns_the_data():
    X, y = _data()
    w, b, _ = fit_logistic(X, y, lr=0.5, steps=500)
    pred = (X @ w + b > 0).astype(np.float64)
    acc = float(np.mean(pred == y))
    assert acc > 0.9, f"training accuracy is only {acc:.3f}"
    assert w[0] > 0 and w[1] < 0, "the signs of the learned weights are wrong"
    assert abs(w[2]) < min(abs(w[0]), abs(w[1])), "the irrelevant feature should get the smallest weight"


def test_fit_loss_curve():
    X, y = _data()
    _, _, losses = fit_logistic(X, y, lr=0.5, steps=200)
    losses = np.asarray(losses, dtype=float)
    assert len(losses) == 200
    assert losses[0] == pytest.approx(np.log(2.0)), "losses[0] should be the loss at w=0, b=0"
    assert np.all(np.diff(losses) <= 1e-12), "loss should never increase at this learning rate"
    assert losses[-1] < 0.35


def test_fit_l2_shrinks_weights():
    X, y = _data()
    w_plain, _, _ = fit_logistic(X, y, lr=0.5, steps=500, l2=0.0)
    w_reg, b_reg, losses = fit_logistic(X, y, lr=0.5, steps=500, l2=0.5)
    assert np.linalg.norm(w_reg) < 0.5 * np.linalg.norm(w_plain), "l2 should pull the weights towards zero"
    converged_loss, _, _ = bce_loss_and_grad(X, y, w_reg, b_reg, l2=0.5)
    assert losses[-1] == pytest.approx(float(converged_loss), rel=1e-3), "losses must include the L2 term"


# ---------- standardize ----------

def test_standardize_uses_train_statistics_only():
    rng = np.random.default_rng(0)
    X_train = rng.normal(loc=[10.0, -5.0], scale=[2.0, 0.1], size=(100, 2))
    X_val = rng.normal(loc=[14.0, -5.2], scale=[4.0, 0.3], size=(30, 2))
    tr, va = standardize(X_train, X_val)
    np.testing.assert_allclose(tr.mean(axis=0), 0.0, atol=1e-9)
    np.testing.assert_allclose(tr.std(axis=0), 1.0, rtol=1e-9)
    mu, sd = X_train.mean(axis=0), X_train.std(axis=0)
    np.testing.assert_allclose(
        va, (X_val - mu) / sd, rtol=1e-9, atol=1e-9,
        err_msg="X_other must be scaled with the mean and std of X_train",
    )
    assert abs(va.mean(axis=0)[0]) > 0.5, "X_other was centred with its own mean: that is data leakage"


def test_standardize_constant_column_and_no_mutation():
    X_train = np.array([[1, 7], [3, 7], [5, 7]])  # integer input, second column is constant
    X_val = np.array([[3, 9]])
    t0, v0 = X_train.copy(), X_val.copy()
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # dividing by a zero std warns
        tr, va = standardize(X_train, X_val)
    assert np.all(np.isfinite(tr)) and np.all(np.isfinite(va)), "a zero std produced NaN or inf"
    np.testing.assert_allclose(tr[:, 1], 0.0, atol=1e-12)
    np.testing.assert_allclose(va, [[0.0, 2.0]], atol=1e-12)
    np.testing.assert_allclose(tr[:, 0], [-1.224744871, 0.0, 1.224744871], rtol=1e-8, atol=1e-12)
    np.testing.assert_array_equal(X_train, t0, err_msg="standardize mutated X_train")
    np.testing.assert_array_equal(X_val, v0, err_msg="standardize mutated X_other")


# ---------- precision_recall ----------

def test_precision_recall_hand_computed():
    y_true = np.array([1, 1, 1, 1, 0, 0, 0, 0, 0, 0])
    y_pred = np.array([1, 1, 1, 0, 1, 1, 0, 0, 0, 0])
    precision, recall = precision_recall(y_true, y_pred)  # TP=3, FP=2, FN=1
    assert precision == pytest.approx(3 / 5)
    assert recall == pytest.approx(3 / 4)
    p2, r2 = precision_recall(y_true.astype(bool), y_pred.astype(bool))
    assert (p2, r2) == pytest.approx((3 / 5, 3 / 4)), "boolean arrays must work too"


def test_precision_recall_zero_division():
    y_true = np.array([0] * 99 + [1])
    always_negative = np.zeros(100, dtype=int)  # 99% accurate and useless
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        precision, recall = precision_recall(y_true, always_negative)
        assert precision == 0.0, "no predicted positives: precision is defined as 0.0"
        assert recall == 0.0
        p2, r2 = precision_recall(np.zeros(5, dtype=int), np.array([1, 0, 0, 0, 0]))
        assert p2 == 0.0
        assert r2 == 0.0, "no real positives: recall is defined as 0.0"
    assert not np.isnan(precision) and not np.isnan(r2)
