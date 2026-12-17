"""Warm-up · Vectors and matrices.

Plain Python only, no NumPy. Vectors are lists, and a matrix is a list of rows.
Press ▶ Run tests to grade your work.
"""
import math


def dot(a, b):
    """Multiply matching items and add up the results.

    dot([2, 3], [4, 5]) -> 2*4 + 3*5 = 23
    """
    raise NotImplementedError


def length(a):
    """Length of the vector: the square root of a's dot product with itself.

    length([3, 4]) -> 5.0
    """
    raise NotImplementedError


def mat_vec(M, x):
    """Matrix times vector: one dot product per row of M, as a list.

    mat_vec([[1, 2, 3], [4, 5, 6]], [1, 0, 2]) -> [7, 16]
    """
    raise NotImplementedError


def matmul_shape(shape_a, shape_b):
    """Shape of A @ B, or None if the shapes don't fit.

    matmul_shape((2, 3), (3, 4)) -> (2, 4)
    matmul_shape((2, 3), (2, 3)) -> None
    """
    raise NotImplementedError
