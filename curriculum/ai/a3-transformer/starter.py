"""A3 · Transformer from scratch.

Write the nine functions below. NumPy only. Press ▶ Run tests to grade your work.

You work with `Tensor`, at the bottom of this file. It is your A2 engine with whole
arrays in place of single floats, so you write only the forward pass and backward()
does the rest. It is provided: read it, but you don't need to change it.

A Tensor supports:
  + - * / @ **      with Tensors, arrays or numbers, and with broadcasting
  .exp() .log() .relu()
  .sum(axis, keepdims)  .mean(axis, keepdims)     axis=None means "everything"
  .reshape(...)  .swapaxes(i, j)  t[index]        as in NumPy
  .shape  .data                                   .data is the plain array

Stay with these operations on Tensors. Going through .data or np.exp(...) cuts the
graph, and no gradient gets past the cut.

Shapes: B = batch, T = tokens in a sequence, D = model width, V = vocabulary size.
"""
import numpy as np


def softmax(x):
    """Softmax over the LAST axis. Returns a Tensor with the same shape.

    Subtract the maximum first, so that large scores don't overflow. The maximum
    can be a plain array: x.data.max(axis=-1, keepdims=True). (This is the one place
    where using .data is right, because shifting every score changes nothing.)
    Scores of -inf must come out as exactly 0.
    """
    raise NotImplementedError


def causal_mask(T):
    """A plain (T, T) array to ADD to the scores, so no token can look ahead.

    Entry [i, j] is 0.0 when j <= i (allowed) and -inf when j > i (the future).
    """
    raise NotImplementedError


def attention(q, k, v, mask=None):
    """Scaled dot-product attention.

    q, k, v: (..., T, d). mask: None, or an array to add to the scores.
    scores = q @ k-transposed / sqrt(d), where the transpose swaps the last two axes.
    Returns (out, weights): out is (..., T, d), weights is (..., T, T).
    """
    raise NotImplementedError


def multi_head_attention(x, wq, wk, wv, wo, n_heads, mask=None):
    """Several attentions side by side, each on its own slice of the width.

    x: (B, T, D). wq, wk, wv, wo: (D, D). D is divisible by n_heads.
      1. q = x @ wq, k = x @ wk, v = x @ wv
      2. split each: (B, T, D) -> (B, T, n_heads, D / n_heads) -> (B, n_heads, T, D / n_heads)
      3. attention on all heads at once
      4. undo the split to get (B, T, D) back, then multiply by wo
    Returns a (B, T, D) Tensor.
    """
    raise NotImplementedError


def layer_norm(x, gain, bias, eps=1e-5):
    """Give every token's vector mean 0 and variance 1, then rescale.

    Use the mean and variance over the LAST axis only:
      (x - mean) / sqrt(variance + eps) * gain + bias
    """
    raise NotImplementedError


def block(x, p, n_heads, mask):
    """One transformer block, with the norm before each part ("pre-norm").

      x = x + multi_head_attention(norm 1 of x)
      x = x + feed_forward(norm 2 of x),  feed_forward(h) = relu(h @ w1 + b1) @ w2 + b2

    p: a dict of Tensors with the keys
      wq wk wv wo, w1 b1 w2 b2, ln1_gain ln1_bias, ln2_gain ln2_bias
    """
    raise NotImplementedError


def gpt(params, tokens, n_heads):
    """Token ids in, a score for every possible next token out.

    tokens: an integer array (B, T), with T <= the number of rows in params["pos"].
      1. params["tok"][tokens] + the first T rows of params["pos"]
      2. every block in params["blocks"], with a causal mask
      3. layer_norm with params["ln_gain"] and params["ln_bias"]
      4. multiply by params["head"], shape (D, V)
    Returns logits: a (B, T, V) Tensor.
    """
    raise NotImplementedError


def cross_entropy(logits, targets):
    """Average surprise: the mean of -log(probability given to the right token).

    logits: (B, T, V) Tensor. targets: an integer array (B, T).
    Returns a Tensor holding one number.
    """
    raise NotImplementedError


def generate(params, prompt, n_new, n_heads):
    """Extend a prompt by n_new tokens, always taking the highest-scoring one.

    prompt: a list of ints. Returns a list: the prompt followed by the new tokens.
    The model accepts at most len(params["pos"].data) tokens, so when the text is
    longer than that, feed it only the most recent ones.
    """
    raise NotImplementedError


# ------------------------------------------------------------------ provided

def init_params(vocab, context, width, n_layers, seed=0):
    """Random starting weights, in the layout that gpt() expects."""
    rng = np.random.default_rng(seed)

    def weight(*shape, scale=None):
        return Tensor(rng.normal(0, scale or shape[0] ** -0.5, shape))

    def const(value, n=width):
        return Tensor(np.full(n, float(value)))

    blocks = [
        {
            "wq": weight(width, width), "wk": weight(width, width),
            "wv": weight(width, width), "wo": weight(width, width),
            "w1": weight(width, 4 * width), "b1": const(0, 4 * width),
            "w2": weight(4 * width, width), "b2": const(0),
            "ln1_gain": const(1), "ln1_bias": const(0),
            "ln2_gain": const(1), "ln2_bias": const(0),
        }
        for _ in range(n_layers)
    ]
    return {
        "tok": weight(vocab, width, scale=0.1), "pos": weight(context, width, scale=0.1),
        "blocks": blocks, "ln_gain": const(1), "ln_bias": const(0),
        "head": weight(width, vocab),
    }


def _match(grad, shape):
    """Undo broadcasting: sum a gradient down to the shape of the value it belongs to."""
    grad = grad.sum(axis=tuple(range(grad.ndim - len(shape))))
    axes = tuple(i for i, n in enumerate(shape) if n == 1 and grad.shape[i] != 1)
    return grad.sum(axis=axes, keepdims=True) if axes else grad


class Tensor:
    """An array that remembers how it was computed. Same design as Value in A2."""

    __array_ufunc__ = None  # lets `array + tensor` reach __radd__ below

    def __init__(self, data, _prev=(), _push=None):
        self.data = np.asarray(data, dtype=np.float64)
        self.grad = np.zeros_like(self.data)
        self._prev = _prev
        self._push = _push  # given this node's grad, returns one grad per input

    @property
    def shape(self):
        return self.data.shape

    def __repr__(self):
        return f"Tensor(shape={self.shape})"

    def __add__(self, other):
        other = _wrap(other)
        return Tensor(self.data + other.data, (self, other), lambda g: (g, g))

    def __mul__(self, other):
        other = _wrap(other)
        return Tensor(self.data * other.data, (self, other),
                      lambda g: (g * other.data, g * self.data))

    def __matmul__(self, other):
        other = _wrap(other)
        return Tensor(self.data @ other.data, (self, other),
                      lambda g: (g @ other.data.swapaxes(-1, -2), self.data.swapaxes(-1, -2) @ g))

    def __pow__(self, k):
        return Tensor(self.data ** k, (self,), lambda g: (g * k * self.data ** (k - 1),))

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + -_wrap(other)

    def __truediv__(self, other):
        return self * _wrap(other) ** -1

    def __rsub__(self, other):
        return _wrap(other) - self

    def __rtruediv__(self, other):
        return _wrap(other) / self

    def __rmatmul__(self, other):
        return _wrap(other) @ self

    __radd__ = __add__
    __rmul__ = __mul__

    def exp(self):
        out = np.exp(self.data)
        return Tensor(out, (self,), lambda g: (g * out,))

    def log(self):
        return Tensor(np.log(self.data), (self,), lambda g: (g / self.data,))

    def relu(self):
        return Tensor(np.maximum(self.data, 0), (self,), lambda g: (g * (self.data > 0),))

    def sum(self, axis=None, keepdims=False):
        def push(g):
            if axis is not None and not keepdims:
                g = np.expand_dims(g, axis)
            return (np.broadcast_to(g, self.shape),)
        return Tensor(self.data.sum(axis=axis, keepdims=keepdims), (self,), push)

    def mean(self, axis=None, keepdims=False):
        total = self.sum(axis, keepdims)
        return total * (total.data.size / self.data.size)

    def reshape(self, *shape):
        return Tensor(self.data.reshape(*shape), (self,), lambda g: (g.reshape(self.shape),))

    def swapaxes(self, i, j):
        return Tensor(self.data.swapaxes(i, j), (self,), lambda g: (g.swapaxes(i, j),))

    def __getitem__(self, index):
        def push(g):
            full = np.zeros_like(self.data)
            np.add.at(full, index, g)  # += that also works when a row is picked twice
            return (full,)
        return Tensor(self.data[index], (self,), push)

    def backward(self):
        order, seen, stack = [], set(), [(self, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
            elif id(node) not in seen:
                seen.add(id(node))
                stack.append((node, True))
                stack.extend((child, False) for child in node._prev)
        self.grad = np.ones_like(self.data)
        for node in reversed(order):
            if node._push:
                for child, grad in zip(node._prev, node._push(node.grad)):
                    child.grad = child.grad + _match(grad, child.shape)


def _wrap(x):
    return x if isinstance(x, Tensor) else Tensor(x)
