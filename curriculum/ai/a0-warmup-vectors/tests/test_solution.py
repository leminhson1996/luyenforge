import pytest

from solution import dot, length, mat_vec, matmul_shape


def test_dot_example():
    assert dot([2, 3], [4, 5]) == 23, "2*4 + 3*5 = 23"


def test_dot_sign_and_right_angle():
    assert dot([1, 0], [0, 5]) == 0, "vectors at right angles have dot product 0"
    assert dot([1, 0], [-5, 0]) == -5
    assert dot([1.5, -2, 3], [2, 1, 4]) == pytest.approx(13.0)


def test_length():
    assert length([3, 4]) == pytest.approx(5.0), "did you take the square root?"
    assert length([1, 2, 2]) == pytest.approx(3.0)
    assert length([0, 0]) == 0


def test_mat_vec():
    assert list(mat_vec([[1, 2, 3], [4, 5, 6]], [1, 0, 2])) == [7, 16], "one dot product per row"
    assert list(mat_vec([[2, 0], [0, 2], [1, 1]], [3, 4])) == [6, 8, 7], "3 rows should give 3 numbers"


def test_matmul_shape():
    assert matmul_shape((2, 3), (3, 4)) == (2, 4)
    assert matmul_shape((5, 3), (3, 1)) == (5, 1)
    assert matmul_shape((2, 3), (2, 3)) is None, "the inner numbers, 3 and 2, don't match"
