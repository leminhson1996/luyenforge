# Warm-up: vectors and matrices

This lesson assumes you remember nothing. It covers the few operations that the rest of the AI track is built from, using numbers small enough to check by hand.

## 1. Reading the symbols

Most maths in ML is shorthand for code you could already write.

| You see | Read it as | In Python |
|---|---|---|
| $x$ | a number, or a list of numbers | `x` |
| $x_i$ | item number $i$ of the list | `x[i]` |
| $\sum_i x_i$ | add up all the items | `sum(x)` |
| $\mathbb{R}^3$ | "a list of 3 ordinary numbers" | `len(x) == 3` |
| $\mathbb{R}^{2 \times 3}$ | "a table with 2 rows and 3 columns" | `M.shape == (2, 3)` |

Maths usually counts from 1 and Python counts from 0. That is the only trap.

## 2. A vector is a list of numbers

$$
a = [2,\ 3]
$$

You can see it two ways, and both are useful:

- **As data:** a record with two fields, such as "2 bedrooms, 3 windows".
- **As an arrow:** start at zero, go 2 right and 3 up.

Adding two vectors adds them item by item: $[2, 3] + [1, 4] = [3, 7]$. Multiplying by a number scales every item: $10 \times [2, 3] = [20, 30]$.

## 3. The dot product

Multiply matching items, then add up the results. You get **one number**.

$$
[2,\ 3] \cdot [4,\ 5] = 2 \times 4 + 3 \times 5 = 8 + 15 = 23
$$

Two ways to understand it:

**A weighted total.** Suppose a house price model uses weights $[50, 10]$, meaning 50 per bedroom and 10 per window. A house with $[2, 3]$ scores $2 \times 50 + 3 \times 10 = 130$. That is a dot product, and it is also the whole of a linear model.

**A measure of agreement.** Look at the sign:

| Vectors | Dot product | Meaning |
|---|---|---|
| $[1, 0] \cdot [5, 0]$ | $5$ | same direction: positive |
| $[1, 0] \cdot [0, 5]$ | $0$ | at right angles: zero |
| $[1, 0] \cdot [-5, 0]$ | $-5$ | opposite direction: negative |

Vectors at right angles are called **orthogonal**. That word will come back often, and it only means "their dot product is 0".

## 4. Length

How long is the arrow $[3, 4]$? Use Pythagoras: square each item, add, take the square root.

$$
\lVert [3, 4] \rVert = \sqrt{3^2 + 4^2} = \sqrt{25} = 5
$$

The double bars mean "length of". Since $3^2 + 4^2$ is just $[3,4] \cdot [3,4]$, the length is the square root of a vector's dot product with itself.

Divide a vector by its length and you get a **unit vector**: same direction, length 1. Here that is $[3/5,\ 4/5] = [0.6,\ 0.8]$. Doing this is called *normalising*.

## 5. A matrix is a table

$$
M = \begin{bmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{bmatrix}
$$

This has 2 rows and 3 columns, so its **shape** is $(2, 3)$. Rows always come first. The **transpose** $M^\top$ swaps rows and columns, so its shape is $(3, 2)$.

In ML, a data table usually has one row per example and one column per feature.

## 6. Matrix × vector

Take the dot product of **each row** with the vector. Two rows give two answers.

$$
\begin{bmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{bmatrix}
\begin{bmatrix} 1 \\ 0 \\ 2 \end{bmatrix}
=
\begin{bmatrix} 1 \times 1 + 2 \times 0 + 3 \times 2 \\ 4 \times 1 + 5 \times 0 + 6 \times 2 \end{bmatrix}
=
\begin{bmatrix} 7 \\ 16 \end{bmatrix}
$$

So a matrix works like a function. This one takes a list of 3 numbers and returns a list of 2.

If each row is a house and the vector holds the weights, one matrix × vector scores **every house at once**. This is why ML code has so few loops.

## 7. Shapes must fit

Multiplying two matrices is the same thing, repeated for each column of the second one. The rule for shapes is:

$$
(m,\ \mathbf{n}) \times (\mathbf{n},\ p) \rightarrow (m,\ p)
$$

The inner numbers must match, and they disappear.

- $(2, 3) \times (3, 4)$ works and gives $(2, 4)$.
- $(2, 3) \times (2, 3)$ fails: 3 does not match 2.

> **Engineer's intuition:** it is a type check. If one function returns 3 numbers, the next must accept 3 numbers. When ML code crashes, print the shapes first.

## 8. The same thing in NumPy

```python
import numpy as np

a = np.array([2, 3])
b = np.array([4, 5])
a @ b                  # 23, the dot product
np.linalg.norm(a)      # length

M = np.array([[1, 2, 3], [4, 5, 6]])
M.shape                # (2, 3)
M @ np.array([1, 0, 2])  # [7, 16]
M.T.shape              # (3, 2)
```

`@` is matrix multiplication. `*` is different: it multiplies item by item, so `a * b` is `[8, 15]`.

## Your exercise

Write four small functions in **plain Python**, without NumPy, so that nothing is hidden. Each one is only a line or two.

1. `dot(a, b)`: multiply matching items and add them up.
2. `length(a)`: the length of the vector.
3. `mat_vec(M, x)`: one dot product per row, returned as a list.
4. `matmul_shape(shape_a, shape_b)`: the shape of the result, or `None` if they don't fit.

## Check yourself

You are ready for the next lesson if you can answer these without looking:

- What is $[1, 2] \cdot [3, 4]$? *(11)*
- What does a dot product of 0 mean? *(The vectors are at right angles.)*
- A matrix has shape $(5, 3)$. How long a vector does it accept, and how long is the result? *(3 in, 5 out.)*

## Go deeper (optional)
- 3Blue1Brown, *Essence of Linear Algebra*, ch. 1–3. About 30 minutes, and very visual.
