import numpy as np
import pytest

from solution import gram_schmidt, low_rank_approx, pca, power_iteration, project


def _symmetric(eigenvalues, seed=0):
    """Symmetric matrix with the given eigenvalues and random orthogonal eigenvectors."""
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.normal(size=(len(eigenvalues), len(eigenvalues))))
    return Q @ np.diag(eigenvalues) @ Q.T, Q


def _line_data(seed=0, n=200):
    """Points spread along one direction, far from the origin."""
    rng = np.random.default_rng(seed)
    direction = np.array([3.0, 4.0, 0.0]) / 5.0
    mean = np.array([50.0, -20.0, 10.0])
    X = mean + np.outer(rng.normal(scale=5.0, size=n), direction) + rng.normal(scale=0.1, size=(n, 3))
    return X, direction


# ---------- project ----------

def test_project_hand_computed():
    p = project(np.array([3.0, 4.0]), np.array([2.0, 0.0]))
    np.testing.assert_allclose(
        p, [3.0, 0.0], atol=1e-12,
        err_msg="divide by u·u (the squared length of u), not by the length of u",
    )


def test_project_residual_is_orthogonal_and_inputs_untouched():
    rng = np.random.default_rng(0)
    v, u = rng.normal(size=5), rng.normal(size=5)
    v0, u0 = v.copy(), u.copy()
    p = project(v, u)
    assert np.shape(p) == (5,)
    assert abs((v0 - p) @ u0) < 1e-10, "v - project(v, u) must be orthogonal to u"
    assert abs(p @ u0) == pytest.approx(np.linalg.norm(p) * np.linalg.norm(u0), rel=1e-10), "the projection must be parallel to u"
    np.testing.assert_array_equal(v, v0, err_msg="project mutated v")
    np.testing.assert_array_equal(u, u0, err_msg="project mutated u")


def test_project_zero_vector_and_integer_input():
    p = project(np.array([1.0, 2.0, 3.0]), np.zeros(3))
    np.testing.assert_array_equal(p, np.zeros(3), err_msg="projecting onto the zero vector should give zeros, not nan")
    q = project(np.array([1, 1]), np.array([1, 2]))
    assert np.asarray(q).dtype == np.float64
    np.testing.assert_allclose(q, [0.6, 1.2], rtol=1e-12)


# ---------- gram_schmidt ----------

def test_gram_schmidt_orthonormal_and_same_span():
    rng = np.random.default_rng(1)
    A = rng.normal(size=(6, 4))
    A0 = A.copy()
    Q = gram_schmidt(A)
    assert Q.shape == (6, 4)
    np.testing.assert_allclose(Q.T @ Q, np.eye(4), atol=1e-10, err_msg="columns of Q must be orthonormal")
    np.testing.assert_allclose(Q @ (Q.T @ A0), A0, atol=1e-9, err_msg="Q must span the same space as the columns of A")
    np.testing.assert_array_equal(A, A0, err_msg="gram_schmidt mutated its input")


def test_gram_schmidt_keeps_column_order():
    rng = np.random.default_rng(2)
    A = rng.normal(size=(5, 3))
    Q = gram_schmidt(A)
    np.testing.assert_allclose(
        np.abs(Q[:, 0] @ A[:, 0]), np.linalg.norm(A[:, 0]), rtol=1e-10,
        err_msg="the first basis vector must be the first column of A, normalised",
    )
    R = Q.T @ A
    np.testing.assert_allclose(
        np.tril(R, -1), 0.0, atol=1e-9,
        err_msg="column j of A must be a mix of the first j basis vectors only (process columns left to right)",
    )


def test_gram_schmidt_drops_dependent_columns():
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=5), rng.normal(size=5)
    A = np.stack([a, 2.0 * a, b, a - 3.0 * b], axis=1)  # rank 2
    Q = gram_schmidt(A)
    assert Q.shape == (5, 2), f"A has rank 2, so Q should have 2 columns, got shape {Q.shape}"
    assert np.all(np.isfinite(Q)), "a dependent column was normalised (division by ~0) instead of dropped"
    np.testing.assert_allclose(Q.T @ Q, np.eye(2), atol=1e-10)
    np.testing.assert_allclose(Q @ (Q.T @ A), A, atol=1e-9)


def test_gram_schmidt_integer_input():
    Q = gram_schmidt(np.array([[1, 1], [0, 1]]))
    assert Q.dtype == np.float64
    np.testing.assert_allclose(np.abs(Q), np.eye(2), atol=1e-12)


# ---------- power_iteration ----------

def test_power_iteration_hand_computed():
    lam, v = power_iteration(np.array([[2.0, 1.0], [1.0, 2.0]]))
    assert float(lam) == pytest.approx(3.0, abs=1e-8)
    assert np.linalg.norm(v) == pytest.approx(1.0, abs=1e-10), "return a unit-length eigenvector"
    np.testing.assert_allclose(np.abs(v), [np.sqrt(0.5), np.sqrt(0.5)], atol=1e-6)


def test_power_iteration_random_symmetric():
    A, Q = _symmetric([5.0, 3.0, 1.0, 0.5, -2.0], seed=4)
    lam, v = power_iteration(A, steps=1000)
    assert np.all(np.isfinite(v)), "v overflowed: rescale to unit length on every step"
    assert float(lam) == pytest.approx(5.0, abs=1e-8)
    assert np.linalg.norm(v) == pytest.approx(1.0, abs=1e-10)
    assert abs(v @ Q[:, 0]) == pytest.approx(1.0, abs=1e-6), "eigenvector should match up to sign"
    np.testing.assert_allclose(A @ v, lam * v, atol=1e-6, err_msg="A v should equal lambda v")


def test_power_iteration_negative_dominant_eigenvalue():
    A, Q = _symmetric([-4.0, 2.0, 1.0], seed=5)
    lam, v = power_iteration(A, steps=1000)
    assert float(lam) == pytest.approx(-4.0, abs=1e-8), (
        f"got {float(lam):.6f}: use the Rayleigh quotient v·(A v), the norm of A v loses the sign"
    )
    assert abs(v @ Q[:, 0]) == pytest.approx(1.0, abs=1e-6)


# ---------- low_rank_approx ----------

def test_low_rank_error_matches_discarded_singular_values():
    rng = np.random.default_rng(6)
    A = rng.normal(size=(8, 5))
    A0 = A.copy()
    s = np.linalg.svd(A, compute_uv=False)
    for k in (1, 2, 4):
        Ak = low_rank_approx(A, k)
        assert Ak.shape == A.shape, "return the full (m, n) matrix, not its factors"
        assert np.linalg.matrix_rank(Ak, tol=1e-8) == k, f"low_rank_approx(A, {k}) should have rank {k}"
        assert np.linalg.norm(A0 - Ak) == pytest.approx(np.sqrt(np.sum(s[k:] ** 2)), rel=1e-8), (
            f"k={k}: the Frobenius error must equal sqrt(sum of discarded sigma^2). Did you keep the singular values?"
        )
    np.testing.assert_array_equal(A, A0, err_msg="low_rank_approx mutated its input")


def test_low_rank_edge_cases():
    rng = np.random.default_rng(7)
    A = rng.normal(size=(4, 6))
    np.testing.assert_allclose(low_rank_approx(A, 4), A, atol=1e-10, err_msg="k = min(m, n) should give A back")
    np.testing.assert_allclose(low_rank_approx(A, 10), A, atol=1e-10, err_msg="k > min(m, n) should give A back")
    Z = low_rank_approx(A, 0)
    assert Z.shape == (4, 6)
    np.testing.assert_array_equal(Z, np.zeros((4, 6)), err_msg="k = 0 should give all zeros")
    B = np.outer(rng.normal(size=4), rng.normal(size=6))  # exactly rank 1
    np.testing.assert_allclose(low_rank_approx(B, 1), B, atol=1e-10)


# ---------- pca ----------

def test_pca_finds_direction_of_variance_not_the_mean():
    X, direction = _line_data()
    X0 = X.copy()
    components, Z = pca(X, 1)
    assert components.shape == (1, 3) and Z.shape == (200, 1)
    assert np.linalg.norm(components[0]) == pytest.approx(1.0, abs=1e-10)
    assert abs(components[0] @ direction) > 0.999, (
        "the first component should lie along the direction the data varies in. "
        "If it points at the mean instead, you forgot to centre X"
    )
    np.testing.assert_array_equal(X, X0, err_msg="pca mutated its input")


def test_pca_projection_and_variance_order():
    rng = np.random.default_rng(8)
    X = rng.normal(size=(300, 4)) @ np.diag([4.0, 2.0, 1.0, 0.3]) @ _symmetric([1.0] * 4, seed=9)[1] + 7.0
    components, Z = pca(X, 3)
    Xc = X - X.mean(axis=0)
    assert components.shape == (3, 4) and Z.shape == (300, 3)
    np.testing.assert_allclose(components @ components.T, np.eye(3), atol=1e-10, err_msg="components must be orthonormal rows")
    np.testing.assert_allclose(Z, Xc @ components.T, atol=1e-9, err_msg="Z must be the centred data projected onto the components")
    top = np.sort(np.linalg.eigvalsh(Xc.T @ Xc / len(X)))[::-1][:3]
    np.testing.assert_allclose(
        Z.var(axis=0), top, rtol=1e-8,
        err_msg="the variance of column i of Z must be the i-th largest eigenvalue of the covariance matrix",
    )
    full_components, full_Z = pca(X, 4)
    np.testing.assert_allclose(full_Z @ full_components + X.mean(axis=0), X, atol=1e-9, err_msg="with k = d nothing should be lost")
