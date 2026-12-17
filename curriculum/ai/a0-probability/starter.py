"""A0 · Probability that survives contact with data.

Use NumPy only. Press ▶ Run tests to grade your work.
"""
import numpy as np


def bayes_posterior(prior, sensitivity, false_positive_rate):
    """P(H | E) from Bayes' rule.

    prior: P(H), sensitivity: P(E | H), false_positive_rate: P(E | not H).
    All three are floats in [0, 1]. Return a float.
    If the evidence is impossible (P(E) == 0), return 0.0.
    """
    raise NotImplementedError


def gaussian_mle(x):
    """Maximum likelihood estimate of a Gaussian's parameters.

    x: (n,) samples, and may be an integer array.
    Returns (mu, sigma2) as floats. sigma2 is the MLE variance, which
    divides by n (not n - 1).
    """
    raise NotImplementedError


def logsumexp(z, axis=-1):
    """log(sum(exp(z))) along `axis`, computed without overflow or underflow.

    z: any shape. Return a float64 array with `axis` removed
    (a scalar for 1-D input). Must be finite and accurate for values
    like 1000 and -1000. z must be unchanged when you return.
    """
    raise NotImplementedError


def log_softmax(z):
    """Log of the softmax of z over the last axis.

    z: (..., C). Return a float64 array with the same shape as z.
    Must be stable for logits like 1000: no inf, no nan.
    """
    raise NotImplementedError


def cross_entropy(logits, labels):
    """Mean cross-entropy loss and its gradient with respect to the logits.

    logits: (n, C) floats. labels: (n,) integer class indices in [0, C).
    Returns (loss, dlogits):
      loss: float, the mean over the batch of -log softmax(logits)[i, labels[i]].
      dlogits: (n, C), the gradient of that mean loss with respect to logits.
    Must be stable for logits like 1000, including when the model is confidently wrong.
    logits must be unchanged when you return.
    """
    raise NotImplementedError


def kl_divergence(p, q):
    """KL(p || q) = sum(p * log(p / q)), in nats.

    p, q: (C,) probability distributions (non-negative, each sums to 1).
    Terms where p == 0 contribute 0.
    If q == 0 anywhere that p > 0, return float("inf").
    Return a float.
    """
    raise NotImplementedError
