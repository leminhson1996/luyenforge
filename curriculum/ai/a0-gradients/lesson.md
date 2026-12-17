# Gradients you can trust

Training a neural network comes down to one loop: **compute the loss, compute the gradient, take a step**. Everything else (Adam, transformers, LoRA) is detail on top. If you don't trust your gradients, you can't trust anything above them.

Today you'll build the tool every ML researcher uses to check gradients, use it to verify a hand-derived gradient, and train a model with it.

> **New here, or rusty?** Do *Warm-up: slopes and derivatives* first. This lesson takes the same ideas and makes them precise.

## 1. The derivative is a limit you can approximate

This formula says what the nudge table in the warm-up showed: nudge $x$ by a tiny $h$, and divide the change in output by the change in input.

$$
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}
$$

A computer can't take the limit, but it can pick a small $h$. There are two obvious choices:

| Method | Formula | Error |
|---|---|---|
| Forward difference | $\dfrac{f(x+h) - f(x)}{h}$ | $O(h)$ |
| **Central difference** | $\dfrac{f(x+h) - f(x-h)}{2h}$ | $O(h^2)$ |

$O(h)$ means the error shrinks in step with $h$. $O(h^2)$ means it shrinks with $h$ squared, so a nudge 10 times smaller gives an error 100 times smaller.

**With numbers:** the true slope of $x^3$ at $x = 1$ is 3. With $h = 0.1$, the forward difference gives $(1.331 - 1) / 0.1 = 3.31$. The central difference gives $(1.331 - 0.729) / 0.2 = 3.01$, which is 31 times closer.

Why is the central difference so much better? A *Taylor expansion* rebuilds a function near a point from its value, its slope, how the slope changes ($f''$), and so on. Each extra term is a smaller correction. Write it out for a nudge each way:

$$
f(x \pm h) = f(x) \pm h f'(x) + \tfrac{h^2}{2} f''(x) \pm \tfrac{h^3}{6} f'''(x) + \dots
$$

When you subtract them, the $f(x)$ and $h^2$ terms cancel, so the error starts at $h^2$. With $h = 10^{-5}$ that is about $10^{-10}$ instead of $10^{-5}$.

> **Engineer's intuition:** don't make $h$ *too* small. Below roughly $10^{-8}$, floating-point cancellation in $f(x+h) - f(x-h)$ dominates. $h \approx 10^{-5}$ is the usual choice for float64.

## 2. Gradients: one partial derivative per input

For $f: \mathbb{R}^d \to \mathbb{R}$, the gradient $\nabla f$ is the vector of partial derivatives. Numerically you nudge **one coordinate at a time**:

$$
\frac{\partial f}{\partial x_i} \approx \frac{f(x + h e_i) - f(x - h e_i)}{2h}
$$

That takes $2d$ function evaluations. It's far too slow to train a model with millions of parameters, which is why backpropagation exists. It is still the gold standard for **testing** a backprop implementation. That technique is called *gradient checking*, and you'll use it in A2 when you build an autograd engine.

Three practical traps:
1. **Mutation.** If you nudge `x[i]` in place, restore it, or work on a copy. A gradient function must never change its input.
2. **Integer arrays.** `np.array([1, 2])` has an integer dtype, so `x[i] += 1e-5` silently does nothing. Convert to `float64`.
3. **Shapes.** Parameters are often matrices. `np.nditer` or iterating over `x.size` with `np.unravel_index` (or a flat view) handles any shape.

## 3. Derive a real gradient: linear regression

Model: $\hat{y} = Xw + b$, with $X \in \mathbb{R}^{n \times d}$, $w \in \mathbb{R}^d$ and scalar $b$.
Loss (mean squared error):

$$
L(w, b) = \frac{1}{n} \sum_{i=1}^{n} (x_i^\top w + b - y_i)^2 = \frac{1}{n} \lVert r \rVert^2, \quad r = Xw + b - y
$$

In words: predict, subtract the true answer to get the **residual** $r$ (how far off each prediction is), square it, and average.

**With numbers:** two examples, $x = [1, 2]$ with true answers $y = [1, 2]$. Start with $w = 0, b = 0$. Both predictions are 0, so $r = [-1, -2]$ and the loss is $(1 + 4) / 2 = 2.5$.

Now we need the slope of the loss for $w$ and for $b$. Apply the chain rule. The derivative of $r_i^2$ is $2 r_i$ times the derivative of $r_i$:

$$
\frac{\partial L}{\partial w} = \frac{2}{n} X^\top r, \qquad \frac{\partial L}{\partial b} = \frac{2}{n} \sum_i r_i
$$

Continue the example: $\frac{\partial L}{\partial w} = \frac{2}{2}(1 \times -1 + 2 \times -2) = -5$. The slope is negative, so increasing $w$ lowers the loss. That makes sense, because the right answer is $w = 1$ and we started at 0.

Notice the **shape check** that catches most bugs: $X^\top$ is $d \times n$ and $r$ is $n$, so $X^\top r$ has shape $d$, which matches $w$. Every gradient has the same shape as the parameter it belongs to.

## 4. Gradient descent

$$
w \leftarrow w - \eta \, \nabla_w L, \qquad b \leftarrow b - \eta \, \nabla_b L
$$

The learning rate $\eta$ is the knob. If it's too small, training crawls. If it's too large, the loss oscillates or diverges. *(The next two sentences are for later. Skip them on a first read: the exercise doesn't need them.)* For this loss the curvature is set by $\tfrac{2}{n} X^\top X$, and descent is stable when $\eta < 2 / \lambda_{\max}$ of that matrix. That's linear algebra (A0) feeding straight into optimisation.

## Your exercise

Implement three functions in `solution.py`, using **NumPy only**:

1. `numerical_gradient(f, x, h=1e-5)`: central difference, any shape, never mutates `x`, handles integer input.
2. `mse_loss_and_grad(X, y, w, b)`: returns `(loss, dw, db)` using the formulas above, vectorised (no Python loops over samples).
3. `gradient_descent(X, y, lr, steps)`: start from zeros and return `(w, b, losses)`, where `losses[i]` is the loss **before** step `i`.

The tests check your analytical gradient against a numerical one. That's the same workflow you'll use to debug backprop.

## Go deeper (optional)
- 3Blue1Brown, *Essence of Calculus*, ch. 1–4
- Karpathy, *Neural Networks: Zero to Hero*, lecture 1 (micrograd). You'll build this in A2.
- CS231n notes: "Optimization: Stochastic Gradient Descent", the section on gradient checking
