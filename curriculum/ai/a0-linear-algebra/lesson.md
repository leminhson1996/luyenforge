# Linear algebra you can run

Every model you will meet is a pile of matrices. An embedding table is a matrix. An attention head is four matrices. A LoRA adapter is two thin matrices standing in for one fat one. You don't need a proof-based course to work with them. You need five ideas and the ability to check each one in NumPy.

Today you'll build projection, orthogonalisation, an eigenvalue solver and PCA from the dot product up.

> **New here, or rusty?** Do *Warm-up: vectors and matrices* first. This lesson has many ideas, so take it one section per sitting if you like. Each function in the exercise belongs to one section, and you can write it as soon as you finish that section.

## 1. A matrix is a function

A vector $x \in \mathbb{R}^d$ is a list of $d$ numbers. A matrix $A \in \mathbb{R}^{m \times n}$ is a function that takes a vector in $\mathbb{R}^n$ and returns one in $\mathbb{R}^m$:

$$
Ax = x_1 a_1 + x_2 a_2 + \dots + x_n a_n
$$

where $a_j$ are the **columns** of $A$. So $Ax$ is always a weighted mix of the columns, and the set of all possible outputs (the *column space*) is whatever those columns can reach. For example:

$$
\begin{bmatrix} 1 & 3 \\ 2 & 4 \end{bmatrix} \begin{bmatrix} 10 \\ 1 \end{bmatrix} = 10 \begin{bmatrix} 1 \\ 2 \end{bmatrix} + 1 \begin{bmatrix} 3 \\ 4 \end{bmatrix} = \begin{bmatrix} 13 \\ 24 \end{bmatrix}
$$

In the warm-up you got the same answer with one dot product per row. Both views are correct.

Multiplying matrices is composing functions: $ABx$ means "apply $B$, then $A$".

> **Engineer's intuition:** read `A @ x` as "call `A` on `x`", and read the shape `(m, n)` as the type signature `R^n -> R^m`. Most bugs are type errors: shapes that don't compose.

## 2. Dot product and projection

The dot product measures how much two vectors point the same way:

$$
u \cdot v = \sum_i u_i v_i = \lVert u \rVert \, \lVert v \rVert \cos\theta
$$

It is zero when the vectors are orthogonal. Cosine similarity, the score behind every vector search, is the dot product of two unit vectors.

The **projection** of $v$ onto $u$ is the part of $v$ that lies along $u$:

$$
\operatorname{proj}_u(v) = \frac{v \cdot u}{u \cdot u} \, u
$$

Think of it as the shadow $v$ casts on the line through $u$ when the sun is directly overhead.

**With numbers:** project $v = [3, 4]$ onto $u = [2, 0]$, which points along the horizontal axis. $v \cdot u = 6$ and $u \cdot u = 4$, so the projection is $\frac{6}{4}[2, 0] = [3, 0]$. That is the horizontal part of $v$, and what remains is the vertical part, $[0, 4]$.

The remainder $v - \operatorname{proj}_u(v)$ is orthogonal to $u$. Note the denominator: it is $u \cdot u = \lVert u \rVert^2$, not $\lVert u \rVert$. If $u$ is already a unit vector the denominator is 1 and the formula becomes $(v \cdot u)\,u$.

## 3. Rank and Gram-Schmidt

The **rank** of a matrix is the number of independent directions among its columns: the dimension of the column space. A $1000 \times 1000$ matrix whose columns are all multiples of one vector has rank 1. It looks like a million numbers but carries about two thousand.

**Gram-Schmidt** turns the columns into an orthonormal basis for the same space. Go left to right. From each column subtract its projection onto every basis vector found so far, then normalise what is left:

$$
r_j = a_j - \sum_{i} (a_j \cdot q_i)\, q_i, \qquad q_j = \frac{r_j}{\lVert r_j \rVert}
$$

**With numbers:** take the columns $a_1 = [2, 0]$ and $a_2 = [3, 4]$.

1. The first column has nothing to subtract. Divide by its length, 2: $q_1 = [1, 0]$.
2. From $a_2$, subtract its shadow on $q_1$: $[3, 4] - 3 \times [1, 0] = [0, 4]$. Divide by its length, 4: $q_2 = [0, 1]$.

Two vectors survived, so the rank is 2. If $a_2$ had been $[6, 0]$, step 2 would have left $[0, 0]$ and the rank would be 1.

If $r_j$ is (numerically) zero, column $j$ added nothing new, so you drop it. The number of vectors you keep is the rank. The result $Q$ satisfies $Q^\top Q = I$, and $QQ^\top$ projects onto the column space.

## 4. Eigenvectors and power iteration

Most vectors change direction when you apply $A$. An **eigenvector** does not. It is only scaled, by its **eigenvalue** $\lambda$:

$$
Av = \lambda v
$$

**With numbers:** for $A = \begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix}$ and $v = [1, 1]$, we get $Av = [3, 3] = 3v$. The direction did not change, so $[1, 1]$ is an eigenvector with eigenvalue 3. Compare $[1, 0]$: it becomes $[2, 1]$, which points somewhere else, so it is not an eigenvector.

A *symmetric* matrix (one that equals its own transpose, $A = A^\top$) has a full set of orthogonal eigenvectors, so any vector can be written as a mix of them. Apply $A$ repeatedly and each part is multiplied by its own $\lambda$ every time. The part with the largest $\lvert\lambda\rvert$ wins. That is **power iteration**:

$$
v \leftarrow \frac{Av}{\lVert Av \rVert} \quad \text{(repeat)}, \qquad \lambda = v^\top A v
$$

The error shrinks by a factor $\lvert\lambda_2 / \lambda_1\rvert$ per step, so a big gap between the top two eigenvalues means fast convergence. The last formula is the *Rayleigh quotient* for a unit vector. Use it rather than $\lVert Av \rVert$, which loses the sign of a negative eigenvalue.

> **Engineer's intuition:** PageRank is power iteration on the link graph. The $\lambda_{\max}$ that limits the learning rate in the gradients lesson is what this function computes.

## 5. SVD and low-rank approximation

Eigenvectors need a square matrix. The **singular value decomposition** works for any shape:

$$
A = U \Sigma V^\top = \sum_{i} \sigma_i \, u_i v_i^\top, \qquad \sigma_1 \ge \sigma_2 \ge \dots \ge 0
$$

In plain words: any matrix can be written as a sum of simple layers, ordered from most to least important. It works like a progressive JPEG, where the first layers give you the rough picture and the rest add detail.

**With numbers:** this matrix is already one single layer, because every row is a multiple of $[1, 2, 3]$:

$$
\begin{bmatrix} 1 & 2 & 3 \\ 2 & 4 & 6 \end{bmatrix} = \begin{bmatrix} 1 \\ 2 \end{bmatrix} \begin{bmatrix} 1 & 2 & 3 \end{bmatrix}
$$

Five numbers on the right rebuild all six on the left. For a $1000 \times 1000$ matrix the saving is enormous: 2000 numbers instead of a million.

Each term $u_i v_i^\top$ is a rank-1 matrix and $\sigma_i$ says how much it matters. The number of non-zero $\sigma_i$ is the rank. Keep only the first $k$ terms and you get $A_k$, the **best possible rank-$k$ approximation** of $A$ (the Eckart-Young theorem). The error is exactly what you threw away:

$$
\lVert A - A_k \rVert_F = \sqrt{\sigma_{k+1}^2 + \sigma_{k+2}^2 + \dots}
$$

Storing $A_k$ takes $k(m + n)$ numbers instead of $mn$.

## 6. Why ML cares

**PCA** is the SVD of centred data. Subtract the mean of each column of $X$, take the SVD, and the top rows of $V^\top$ are the directions in which the data varies most. Projecting onto $k$ of them gives the best $k$-dimensional summary of the data.

**LoRA** bets that the *change* a fine-tune makes to a weight matrix is low-rank. It freezes $W \in \mathbb{R}^{m \times n}$ and trains $W + BA$ with $B \in \mathbb{R}^{m \times r}$ and $A \in \mathbb{R}^{r \times n}$. With $m = n = 4096$ and $r = 8$ that is about 65 thousand trainable numbers instead of 16.8 million.

Four practical traps:
1. **Forgetting to centre.** PCA on uncentred data mostly finds the mean, not the variation.
2. **Sign ambiguity.** If $v$ is an eigenvector, so is $-v$. Never compare eigenvectors or singular vectors with `==`. Compare up to sign, or compare what they reconstruct.
3. **Skipping normalisation.** Power iteration without renormalising overflows or underflows within a few hundred steps.
4. **Exact zero tests.** Floating-point residuals are never exactly zero. Rank decisions need a tolerance.

## Your exercise

Implement five functions in `solution.py`, using **NumPy only**. `np.linalg.norm` is fine everywhere. `np.linalg.svd` is allowed only where the docstring says so. No `np.linalg.eig`, `qr`, `matrix_rank`, `lstsq` or `pinv`.

1. `project(v, u)`: the projection of `v` onto `u`, with zeros when `u` is the zero vector.
2. `gram_schmidt(A, tol=1e-10)`: an orthonormal basis for the columns of `A`, dropping dependent columns, so the number of columns returned is the rank.
3. `power_iteration(A, steps=1000)`: returns `(eigenvalue, eigenvector)` for the eigenvalue of largest absolute value of a symmetric matrix.
4. `low_rank_approx(A, k)`: the best rank-`k` approximation of `A` (may use `np.linalg.svd`).
5. `pca(X, k)`: returns `(components, Z)`, the top `k` principal directions and the centred data projected onto them (may use `np.linalg.svd`).

The tests compare your eigenvectors up to sign and check your low-rank error against the singular values you discarded.

## Go deeper (optional)
- 3Blue1Brown, *Essence of Linear Algebra*, ch. 1–4, 9 and 14
- Gilbert Strang, *Introduction to Linear Algebra* (or his MIT 18.06 lectures), the chapters on orthogonality and the SVD
- Hu et al., *LoRA: Low-Rank Adaptation of Large Language Models*, sections 1 and 4
