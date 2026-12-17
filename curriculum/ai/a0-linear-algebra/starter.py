"""A0 · Linear algebra you can run.

Use NumPy only. np.linalg.norm is fine everywhere. np.linalg.svd is allowed only
where a docstring says so. Do not use np.linalg.eig, eigh, qr, matrix_rank, lstsq or pinv.
Press ▶ Run tests to grade your work.
"""
import numpy as np


def project(v, u):
    """Projection of v onto u: the part of v that lies along u.

    v, u: (d,), and either may be an integer array.
    Return a float64 array of shape (d,).
    If u is the zero vector, return zeros (there is no direction to project onto).
    v and u must be unchanged when you return.
    """
    raise NotImplementedError


def gram_schmidt(A, tol=1e-10):
    """Orthonormal basis for the column space of A.

    A: (n, k), and may be an integer array. Process the columns left to right.
    From each column subtract its projection onto every basis vector kept so far.
    If the norm of what is left is <= tol, the column is dependent: drop it.
    Otherwise normalise it and keep it.
    Return Q: float64, shape (n, r), where r <= k is the rank of A, so Q.T @ Q = I.
    A must be unchanged when you return.
    """
    raise NotImplementedError


def power_iteration(A, steps=1000):
    """Dominant eigenpair of a symmetric matrix by power iteration.

    A: (n, n), symmetric. Start from any non-zero vector, then repeat `steps`
    times: v = A @ v, then rescale v to unit length.
    Returns (eigenvalue, eigenvector):
      eigenvalue: float, the eigenvalue with the largest absolute value,
                  with its correct sign (it can be negative).
      eigenvector: (n,), unit length. Either sign is accepted.
    """
    raise NotImplementedError


def low_rank_approx(A, k):
    """Best rank-k approximation of A in the Frobenius norm.

    A: (m, n). You may use np.linalg.svd here.
    Return a float64 array of shape (m, n) with rank at most k.
    k = 0 gives all zeros. k >= min(m, n) gives A back.
    """
    raise NotImplementedError


def pca(X, k):
    """Principal component analysis. You may use np.linalg.svd here.

    X: (n, d), one sample per row. Centre the data first (subtract each column's mean).
    Returns (components, Z):
      components: (k, d). Row i is the unit vector along which the centred data has
                  the i-th largest variance. Either sign is accepted.
      Z: (n, k), the centred data projected onto the components:
         Z = (X - mean) @ components.T
    X must be unchanged when you return.
    """
    raise NotImplementedError
