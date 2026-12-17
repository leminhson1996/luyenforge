# Build an autograd engine

In A0 and A1 you derived gradients by hand. That works for one linear layer. It does not work for a transformer with a hundred layers that someone edits every week. Every deep learning framework solves this the same way: record the computation as a graph while it runs, then walk the graph backwards applying the chain rule. That is **automatic differentiation**, and `loss.backward()` in PyTorch is exactly this.

Today you'll write that engine yourself for scalars, in about 100 lines of plain Python, and train a small neural network with it.

## 1. A computation is a graph

Take $L = (a \cdot b + c)^2$. A program does not evaluate it in one go. It runs one primitive operation at a time:

```
d = a * b
e = d + c
L = e ** 2
```

Each line creates a new value from earlier ones. Draw each value as a node and each "was computed from" as an edge, and you have a **computational graph**: a DAG, the same structure as a build system's dependency graph. The inputs ($a$, $b$, $c$) are the leaves and the loss is the root.

Your `Value` class wraps one float and records two things when an operation creates it: which Values it was computed from, and how to pass a gradient back to them.

## 2. The chain rule on a graph

Every primitive knows its own **local derivative**. For $d = a \cdot b$ that is $\partial d / \partial a = b$. For $L = e^2$ it is $2e$. The chain rule says the gradient of the final output with respect to any node is the local derivative times the gradient of whatever consumed it:

$$
\frac{\partial L}{\partial a} = \frac{\partial L}{\partial d} \cdot \frac{\partial d}{\partial a}
$$

So each node needs one number from above, its own `grad` $= \partial L / \partial \text{node}$, and it can then compute the `grad` of its inputs without knowing anything else about the graph. Start with $\partial L / \partial L = 1$ at the root and push gradients down edge by edge.

In code, each operation stores a small closure that does this push:

```python
def __add__(self, other):
    other = other if isinstance(other, Value) else Value(other)
    out = Value(self.data + other.data, (self, other))

    def _backward():              # d(out)/d(self) = 1, d(out)/d(other) = 1
        self.grad += out.grad
        other.grad += out.grad

    out._backward = _backward
    return out
```

Every other operation follows this pattern with a different local derivative. You only need to implement `+`, `*`, `**`, `tanh`, `relu`, `exp` and `log` this way. Negation, subtraction and division can be built from them: $a - b = a + (-1) \cdot b$ and $a / b = a \cdot b^{-1}$.

## 3. Forward mode vs reverse mode

There are two directions in which to apply the chain rule.

- **Forward mode** starts at one input and carries $\partial(\text{everything}) / \partial(\text{that input})$ forwards. One pass gives the derivative of every output with respect to **one input**.
- **Reverse mode** starts at one output and carries $\partial(\text{that output}) / \partial(\text{everything})$ backwards. One pass gives the derivative of **one output** with respect to every input.

A neural network has millions of inputs (the parameters) and one output (the loss). Forward mode would need one pass per parameter, which is the same cost problem as the numerical gradient from A0. Reverse mode needs one backward pass in total, at roughly the cost of the forward pass. That asymmetry is the reason deep learning is practical. The price is memory: the whole graph must be kept alive until the backward pass has run.

## 4. Topological order

A node's `grad` is only complete once **every** node that uses it has pushed its contribution. So the backward pass must process a node before any of its inputs. That is a reverse **topological order** of the DAG, the same order a build tool uses, reversed.

Build it with a depth-first search from the root: a node is appended to the list after all of its inputs have been appended. Then walk the list backwards and call each node's `_backward`.

> **Engineer's intuition:** the textbook DFS is recursive, and Python's recursion limit is 1,000 frames. A training loss easily sits on a chain of thousands of operations, so a recursive `backward()` crashes with `RecursionError` on real graphs. Use an explicit stack, as you would for any deep tree walk in production code.

## 5. Accumulate, then zero

When a value is used more than once, the multivariable chain rule says its gradient is the **sum over every path** to the output:

$$
\frac{\partial L}{\partial a} = \sum_{\text{consumers } u} \frac{\partial L}{\partial u} \cdot \frac{\partial u}{\partial a}
$$

Take $b = a + a$. The answer is $\partial b / \partial a = 2$. If `_backward` writes `self.grad = out.grad`, the second write overwrites the first and you get 1. It has to be `+=`. This is the classic autograd bug, and it stays hidden in simple tests because most small expressions use each value once. In a network every weight in an early layer reaches the loss through many paths.

Accumulating has a consequence. Gradients from the **previous** training step are still sitting in `.grad` when the next one starts. If you do not reset them, each step uses the sum of all gradients so far. That is why every PyTorch training loop calls `optimizer.zero_grad()`. The loop is always the same:

```python
for p in params: p.grad = 0.0      # 1. zero
loss = compute_loss()              # 2. forward (builds a fresh graph)
loss.backward()                    # 3. backward
for p in params: p.data -= lr * p.grad   # 4. step
```

## 6. Gradient checking

How do you know the engine is right? Use the tool you built in A0. For each input, nudge it by $\pm h$, recompute the output, and compare the central difference with `.grad`:

$$
\frac{f(x + h) - f(x - h)}{2h} \approx \texttt{x.grad}
$$

They should agree to about 6 significant digits with $h = 10^{-6}$. Numerical gradients are too slow to train with, but they need no derivation, so they cannot share a bug with your backward code. Every serious framework tests its operations this way.

## 7. From Value to a neural network

A neuron computes $\tanh(w \cdot x + b)$, where each $w_i$ and $b$ is a `Value`. A layer is a list of neurons and an MLP is a list of layers. Because they are built only from `Value` operations, calling the network builds a graph, and `backward()` on the loss fills in `.grad` for every weight. You write no gradient code for the network at all.

The non-linearity matters. Without `tanh`, stacked layers collapse into a single linear map, and a linear model cannot represent XOR. The last layer is left linear so the output can take any value.

## Common traps

1. **`=` instead of `+=`** in a `_backward`. Test with `a + a` and `a * a`.
2. **Missing reflected operators.** `2 * a` calls `int.__mul__`, which fails, then Python tries `a.__rmul__(2)`. Without `__radd__`, `__rmul__`, `__rsub__` and `__rtruediv__`, expressions with a number on the left raise `TypeError`. Note that `2 - a` is not `a - 2`.
3. **No topological order.** Walking the graph in plain DFS or BFS order processes some node before its `grad` is complete. Simple chains pass and diamond-shaped graphs fail.
4. **Forgetting to zero gradients** between steps. The loss often still goes down for a while, which makes this hard to spot.
5. **Using the output value where the input is needed**, or the reverse. The derivative of `tanh` uses the output ($1 - t^2$). The derivative of `log` uses the input ($1/x$).

## Your exercise

Implement three classes in `solution.py`, in **plain Python** (`math` and `random` only):

1. `Value`: `+`, `-`, `*`, `/`, `**` with Values or plain numbers on either side, unary minus, `tanh()`, `relu()`, `exp()`, `log()`, and `backward()`. Gradients accumulate, and `backward()` must not recurse: a chain of 5,000 operations has to work.
2. `Neuron(n_in, nonlin=True)`: `tanh(w · x + b)` with `parameters()`.
3. `MLP(n_in, layer_sizes)`: tanh hidden layers and a linear last layer, with `parameters()`.

The tests gradient-check your engine against finite differences, then train an `MLP(2, [8, 1])` on XOR with plain SGD and expect the loss to drop below 0.05.

## Go deeper (optional)
- Karpathy, *Neural Networks: Zero to Hero*, lecture 1 ("The spelled-out intro to neural networks and backpropagation: building micrograd")
- Karpathy's `micrograd` repository: the whole engine is about 100 lines
- CS231n notes: "Backpropagation, Intuitions"
- Baydin et al., *Automatic Differentiation in Machine Learning: a Survey*, for forward vs reverse mode in depth
