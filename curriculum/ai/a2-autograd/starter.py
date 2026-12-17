"""A2 · Build an autograd engine.

Plain Python only (math and random are enough). Press ▶ Run tests to grade your work.
"""
import math
import random


class Value:
    """A scalar that remembers how it was computed, so it can backpropagate.

    Public API used by the tests:
      Value(data)       data is a Python int or float
      .data             the number, as a float
      .grad             d(output) / d(this value), 0.0 until backward() runs
      + - * / **        with another Value or a plain number on EITHER side
                        (a + 2, 2 + a, 2 - a, 2 / a, -a). The exponent of **
                        is always a plain int or float, never a Value.
      .tanh() .relu() .exp() .log()
      .backward()

    Every operation returns a NEW Value. The underscore attributes below
    are a suggested design (the one micrograd uses). You may change them.
    """

    def __init__(self, data, _children=()):
        self.data = float(data)
        self.grad = 0.0
        self._prev = tuple(_children)      # the Values this one was computed from
        self._backward = lambda: None      # pushes self.grad into each child's .grad

    def __repr__(self):
        return f"Value(data={self.data}, grad={self.grad})"

    def __add__(self, other):
        raise NotImplementedError

    def __radd__(self, other):  # other + self, where other is a plain number
        raise NotImplementedError

    def __mul__(self, other):
        raise NotImplementedError

    def __rmul__(self, other):
        raise NotImplementedError

    def __neg__(self):
        raise NotImplementedError

    def __sub__(self, other):
        raise NotImplementedError

    def __rsub__(self, other):  # other - self
        raise NotImplementedError

    def __truediv__(self, other):
        raise NotImplementedError

    def __rtruediv__(self, other):  # other / self
        raise NotImplementedError

    def __pow__(self, k):
        """self ** k for a plain int or float k. d/dx x^k = k * x^(k - 1)."""
        raise NotImplementedError

    def tanh(self):
        """d/dx tanh(x) = 1 - tanh(x)^2."""
        raise NotImplementedError

    def relu(self):
        """max(0, x). The gradient is 1 where x > 0 and 0 elsewhere."""
        raise NotImplementedError

    def exp(self):
        raise NotImplementedError

    def log(self):
        """Natural logarithm. d/dx log(x) = 1 / x."""
        raise NotImplementedError

    def backward(self):
        """Fill in .grad for every Value this one depends on.

        Set self.grad to 1.0, then visit the graph in reverse topological
        order, so a node is processed only after everything that uses it.
        Gradients ACCUMULATE with +=. A Value that is used twice gets the sum
        of both contributions. backward() never resets the .grad of the
        inputs. Zeroing them between training steps is the caller's job.
        Must not use recursion: a chain of 5,000 operations has to work
        (Python's default recursion limit is 1,000).
        """
        raise NotImplementedError


class Neuron:
    """One neuron: tanh(w · x + b), or just w · x + b when nonlin is False.

    Neuron(n_in, nonlin=True) creates n_in weights, each a Value drawn from
    random.uniform(-1, 1), and one bias, a Value starting at 0.0.
    neuron(x) takes a list of n_in numbers or Values and returns one Value.
    neuron.parameters() returns the list of its n_in + 1 Values.
    """

    def __init__(self, n_in, nonlin=True):
        raise NotImplementedError

    def __call__(self, x):
        raise NotImplementedError

    def parameters(self):
        raise NotImplementedError


class MLP:
    """A fully connected network built from Neurons.

    MLP(2, [8, 1]) has 2 inputs, a hidden layer of 8 tanh neurons and an
    output layer of 1 neuron. The LAST layer is linear (nonlin=False),
    every other layer uses tanh.
    mlp(x) takes a list of n_in numbers or Values. It returns a single Value
    when the last layer has one neuron, otherwise a list of Values.
    mlp.parameters() returns a flat list of every weight and bias. It must
    return the same Value objects on every call, so that an optimiser can
    update them in place through .data.
    """

    def __init__(self, n_in, layer_sizes):
        raise NotImplementedError

    def __call__(self, x):
        raise NotImplementedError

    def parameters(self):
        raise NotImplementedError
