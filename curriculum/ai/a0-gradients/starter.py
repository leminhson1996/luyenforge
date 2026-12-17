"""A0 · Gradients you can trust.

Use NumPy only. Press ▶ Run tests to grade your work.
"""
import numpy as np


def numerical_gradient(f, x, h=1e-5):
    """Central-difference gradient of a scalar function f at x.

    x can have any shape, and may be an integer array.
    Return a float64 array with the same shape as x.
    x must be unchanged when you return.
    """
    raise NotImplementedError


def mse_loss_and_grad(X, y, w, b):
    """Mean squared error for a linear model, plus its gradients.

    X: (n, d), y: (n,), w: (d,), b: float
    Returns (loss, dw, db), where loss = mean((X @ w + b - y) ** 2).
    Vectorise: no Python loop over samples.
    """
    raise NotImplementedError


def gradient_descent(X, y, lr=0.1, steps=500):
    """Fit w and b by gradient descent, starting from w = 0 and b = 0.

    Returns (w, b, losses): losses[i] is the loss *before* step i,
    so len(losses) == steps.
    """
    raise NotImplementedError
