import math
import random

import pytest

from solution import MLP, Neuron, Value


def _numgrad(f, args, i, h=1e-6):
    """Central difference of a plain-float function f(*args) in argument i."""
    up = list(args)
    down = list(args)
    up[i] += h
    down[i] -= h
    return (f(*up) - f(*down)) / (2 * h)


# ---------- Value: forward and backward for each operation ----------

def test_add_and_mul():
    a, b = Value(2.0), Value(-3.0)
    c = a * b + a
    assert isinstance(c, Value)
    assert c.data == pytest.approx(-4.0)
    c.backward()
    assert c.grad == pytest.approx(1.0), "backward() must start by setting its own grad to 1"
    assert a.grad == pytest.approx(-2.0)  # b + 1
    assert b.grad == pytest.approx(2.0)   # a


def test_value_used_twice_accumulates():
    a = Value(3.0)
    b = a + a
    b.backward()
    assert a.grad == pytest.approx(2.0), "a is used twice: use += on grad, not ="

    x = Value(3.0)
    y = x * x * x
    y.backward()
    assert x.grad == pytest.approx(27.0), "d/dx x^3 = 3x^2 = 27: gradients must accumulate"


def test_diamond_graph_needs_topological_order():
    # x feeds two paths that meet again, and one path is longer than the other.
    x = Value(0.5)
    a = x * 2.0
    b = a + x
    c = b * a
    d = c + b * x
    d.backward()
    # d = (3x)(2x) + (3x)x = 9x^2, so dd/dx = 18x
    assert d.data == pytest.approx(2.25)
    assert x.grad == pytest.approx(9.0), "a node must be processed only after everything that uses it"
    assert a.grad == pytest.approx(3.0), "intermediate nodes get gradients too: dd/da = 2a + 2x"


def test_reflected_operators_with_plain_numbers():
    a = Value(4.0)
    exprs = [
        (lambda v: 2 + v, 6.0, 1.0),
        (lambda v: v + 2, 6.0, 1.0),
        (lambda v: 3 * v, 12.0, 3.0),
        (lambda v: v * 3, 12.0, 3.0),
        (lambda v: 1 - v, -3.0, -1.0),
        (lambda v: v - 1, 3.0, 1.0),
        (lambda v: 8 / v, 2.0, -0.5),
        (lambda v: v / 8, 0.5, 0.125),
    ]
    for i, (f, data, grad) in enumerate(exprs):
        a.grad = 0.0
        out = f(a)
        assert isinstance(out, Value), f"expression {i} did not return a Value"
        assert out.data == pytest.approx(data), f"expression {i}: wrong value"
        out.backward()
        assert a.grad == pytest.approx(grad), f"expression {i}: wrong gradient"


def test_neg_sub_and_div_between_values():
    a, b = Value(6.0), Value(-4.0)
    out = -a - b / a
    assert out.data == pytest.approx(-6.0 + 4.0 / 6.0)
    out.backward()
    assert a.grad == pytest.approx(-1.0 + (-4.0) / 36.0)  # -1 + b / a^2
    assert b.grad == pytest.approx(-1.0 / 6.0)

    c = Value(5.0)
    zero = c - c
    zero.backward()
    assert zero.data == pytest.approx(0.0)
    assert c.grad == pytest.approx(0.0, abs=1e-12), "c - c: the +1 and -1 contributions must cancel"


def test_pow():
    for x0, k in [(3.0, 2), (2.0, 3), (4.0, 0.5), (2.0, -1), (-2.0, 3)]:
        x = Value(x0)
        y = x**k
        assert y.data == pytest.approx(x0**k)
        y.backward()
        assert x.grad == pytest.approx(k * x0 ** (k - 1)), f"wrong gradient for {x0} ** {k}"


def test_tanh_exp_log_relu():
    cases = [
        (lambda v: v.tanh(), 0.7, math.tanh(0.7), 1 - math.tanh(0.7) ** 2),
        (lambda v: v.exp(), 1.3, math.exp(1.3), math.exp(1.3)),
        (lambda v: v.log(), 2.5, math.log(2.5), 1 / 2.5),
        (lambda v: v.relu(), 2.0, 2.0, 1.0),
        (lambda v: v.relu(), -2.0, 0.0, 0.0),
    ]
    for i, (f, x0, data, grad) in enumerate(cases):
        x = Value(x0)
        y = f(x)
        assert isinstance(y, Value)
        assert y.data == pytest.approx(data), f"case {i}: wrong value"
        y.backward()
        assert x.grad == pytest.approx(grad, abs=1e-12), f"case {i}: wrong gradient"


# ---------- Value: whole-graph behaviour ----------

def test_gradient_check_on_a_composite_expression():
    def f_value(a, b, c):
        h = (a * b + c).tanh()
        return (h * a - b / (c * c + 1.0)) ** 2 + (a * a + 1.0).log() * (-c).exp() + (b - a).relu()

    def f_float(a, b, c):
        h = math.tanh(a * b + c)
        return (h * a - b / (c * c + 1.0)) ** 2 + math.log(a * a + 1.0) * math.exp(-c) + max(0.0, b - a)

    point = [0.8, 1.7, -0.6]
    vals = [Value(p) for p in point]
    out = f_value(*vals)
    assert out.data == pytest.approx(f_float(*point))
    out.backward()
    for i, v in enumerate(vals):
        num = _numgrad(f_float, point, i)
        assert v.grad == pytest.approx(num, rel=1e-5, abs=1e-7), f"argument {i}: backprop and finite differences disagree"


def test_grads_accumulate_until_you_zero_them():
    a = Value(2.0)
    (a * 3.0).backward()
    (a * a).backward()
    assert a.grad == pytest.approx(7.0), "backward() must not reset the grad of its inputs (3 + 2a = 7)"
    a.grad = 0.0
    (a * a).backward()
    assert a.grad == pytest.approx(4.0)


def test_backward_survives_a_chain_of_5000_operations():
    x = Value(1.0)
    y = x
    for i in range(5000):
        y = y * 1.0001 if i % 2 else y + 0.001
    try:
        y.backward()
    except RecursionError:
        pytest.fail("backward() hit Python's recursion limit: build the topological order with an explicit stack")
    assert x.grad == pytest.approx(1.0001**2500, rel=1e-9)


# ---------- Neuron and MLP ----------

def test_neuron_and_mlp_structure():
    random.seed(0)
    n = Neuron(3)
    assert len(n.parameters()) == 4
    assert all(isinstance(p, Value) for p in n.parameters())
    out = n([1.0, -2.0, 0.5])
    assert isinstance(out, Value)
    assert -1.0 <= out.data <= 1.0, "a Neuron applies tanh by default"

    for p in n.parameters():
        p.data = 2.0
    assert n([1.0, 1.0, 1.0]).data == pytest.approx(math.tanh(8.0)), "expected tanh(w · x + b)"
    lin = Neuron(3, nonlin=False)
    for p in lin.parameters():
        p.data = 2.0
    assert lin([1.0, 1.0, 1.0]).data == pytest.approx(8.0), "nonlin=False means no activation"

    mlp = MLP(2, [4, 1])
    params = mlp.parameters()
    assert len(params) == 4 * 3 + 5, "MLP(2, [4, 1]) has 4 * (2 + 1) + 1 * (4 + 1) = 17 parameters"
    assert all(isinstance(p, Value) for p in params)
    assert all(p is q for p, q in zip(params, mlp.parameters())), "parameters() must return the same objects every call"
    assert isinstance(mlp([0.5, -0.5]), Value), "one output neuron: return a single Value"
    wide = MLP(3, [4, 2])
    out2 = wide([0.1, 0.2, 0.3])
    assert isinstance(out2, (list, tuple)) and len(out2) == 2, "two output neurons: return a list of two Values"


def test_mlp_last_layer_is_linear():
    random.seed(1)
    mlp = MLP(2, [3, 1])
    for p in mlp.parameters():
        p.data = 5.0
    # Every hidden neuron outputs tanh(15) ≈ 1, so the output is about 5 * 3 + 5 = 20.
    assert mlp([1.0, 1.0]).data == pytest.approx(20.0, abs=1e-6), "the last layer must not apply tanh"


def test_mlp_gradients_match_finite_differences():
    random.seed(2)
    mlp = MLP(3, [4, 4, 1])
    rng = random.Random(7)
    params = mlp.parameters()
    for p in params:
        p.data = rng.uniform(-1, 1)
    x = [0.3, -1.2, 0.8]

    def loss():
        return (mlp(x) - 0.5) ** 2

    for p in params:
        p.grad = 0.0
    loss().backward()
    assert len(params) == 4 * 4 + 4 * 5 + 5
    h = 1e-6
    for i, p in enumerate(params):
        old = p.data
        p.data = old + h
        up = loss().data
        p.data = old - h
        down = loss().data
        p.data = old
        num = (up - down) / (2 * h)
        assert p.grad == pytest.approx(num, rel=1e-4, abs=1e-7), f"parameter {i}: backprop and finite differences disagree"


def test_mlp_learns_xor_with_sgd():
    random.seed(3)
    xs = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]
    ys = [0.0, 1.0, 1.0, 0.0]
    mlp = MLP(2, [8, 1])
    params = mlp.parameters()
    rng = random.Random(0)  # the test sets the starting weights, so the run is deterministic
    for p in params:
        p.data = rng.uniform(-1, 1)

    def total_loss():
        loss = 0.0
        for x, y in zip(xs, ys):
            loss = loss + (mlp(x) - y) ** 2
        return loss

    first = total_loss().data
    for _ in range(600):
        for p in params:
            p.grad = 0.0
        loss = total_loss()
        loss.backward()
        for p in params:
            p.data -= 0.03 * p.grad
    final = total_loss().data
    assert final < 0.05, f"loss went from {first:.4f} to {final:.4f}: the network did not learn XOR"
    preds = [mlp(x).data for x in xs]
    assert [round(p) for p in preds] == [0, 1, 1, 0], f"predictions {preds}"
