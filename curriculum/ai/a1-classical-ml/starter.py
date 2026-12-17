"""A1 · Classical ML from scratch.

Use NumPy only. Press ▶ Run tests to grade your work.
"""
import numpy as np


def sigmoid(z):
    """Logistic function 1 / (1 + exp(-z)), element-wise.

    z: a scalar or an array of any shape.
    Returns a float64 array with the same shape as z.
    Must be numerically stable: no overflow warnings and no NaN
    for |z| up to 1000. sigmoid(-1000) is 0.0 and sigmoid(1000) is 1.0.
    """
    raise NotImplementedError


def bce_loss_and_grad(X, y, w, b, l2=0.0):
    """Binary cross-entropy for logistic regression, plus its gradients.

    X: (n, d), y: (n,) of 0/1 labels, w: (d,), b: float, l2: float >= 0
    With p = sigmoid(X @ w + b):
        loss = mean(-(y * log(p) + (1 - y) * log(1 - p))) + (l2 / 2) * sum(w ** 2)
    Returns (loss, dw, db). dw has shape (d,), loss and db are scalars.
    The bias is NOT regularised: l2 changes loss and dw, never db.
    The loss must be finite (no inf, no NaN) even when the model is
    confidently wrong, for example a logit of 1000 on a label of 0.
    Vectorise: no Python loop over samples.
    """
    raise NotImplementedError


def fit_logistic(X, y, lr=0.1, steps=1000, l2=0.0):
    """Fit w and b by gradient descent, starting from w = 0 and b = 0.

    Returns (w, b, losses): losses[i] is the loss *before* step i
    (including the L2 term), so len(losses) == steps.
    """
    raise NotImplementedError


def standardize(X_train, X_other):
    """Scale each feature to mean 0 and standard deviation 1.

    X_train: (n, d), X_other: (m, d), for example a validation set.
    The mean and standard deviation of each column are computed on
    X_train ONLY, then applied to both arrays.
    A column that is constant in X_train has standard deviation 0:
    divide it by 1 instead, so it becomes all zeros in X_train.
    Returns (X_train_scaled, X_other_scaled) as float64 arrays.
    Neither input may be changed.
    """
    raise NotImplementedError


def precision_recall(y_true, y_pred):
    """Precision and recall for the positive class (label 1).

    y_true, y_pred: (n,) arrays of 0/1 (ints or bools).
    precision = TP / (TP + FP), recall = TP / (TP + FN)
    Zero division: if the model predicts no positives, precision is 0.0.
    If there are no real positives, recall is 0.0.
    Returns (precision, recall) as Python floats.
    """
    raise NotImplementedError
