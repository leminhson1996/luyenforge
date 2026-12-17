import numpy as np
import pytest

from solution import (
    Tensor, attention, block, causal_mask, cross_entropy, generate, gpt, init_params,
    layer_norm, multi_head_attention, softmax,
)


def _rand(*shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def _np_softmax(x):
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def _all_params(params):
    flat = {k: v for k, v in params.items() if k != "blocks"}
    for i, b in enumerate(params["blocks"]):
        flat.update({f"blocks[{i}].{k}": v for k, v in b.items()})
    return flat


def _is_tensor(x, shape, what):
    assert isinstance(x, Tensor), f"{what} must return a Tensor, not {type(x).__name__}"
    assert x.shape == shape, f"{what}: expected shape {shape}, got {x.shape}"


# ---------- the pieces ----------

def test_softmax():
    out = softmax(Tensor([[0.0, 2.0, 1.0], [5.0, 5.0, 5.0]]))
    _is_tensor(out, (2, 3), "softmax")
    assert np.allclose(out.data, [[0.0900, 0.6652, 0.2447], [1 / 3] * 3], atol=1e-4)


def test_softmax_survives_huge_and_masked_scores():
    out = softmax(Tensor([1000.0, 999.0, -np.inf])).data
    assert np.allclose(out, [0.7311, 0.2689, 0.0], atol=1e-4), "subtract the maximum before exp"
    assert out[2] == 0.0


def test_causal_mask():
    m = causal_mask(3)
    assert isinstance(m, np.ndarray), "the mask is a plain array"
    inf = np.inf
    assert np.array_equal(m, [[0, -inf, -inf], [0, 0, -inf], [0, 0, 0]]), (
        "row i is the token that looks, column j is the token it looks at: -inf only where j > i"
    )


def test_attention_matches_the_worked_example():
    q = Tensor([[2.0, 0.0, 1.0, 1.0]])
    k = Tensor([[0.0, 1.0, 0.0, 0.0], [1.0, 0.0, 1.0, 1.0], [1.0, 0.0, 0.0, 0.0]])
    v = Tensor([[1.0, 0.0], [0.0, 10.0], [4.0, 4.0]])
    out, w = attention(q, k, v)
    _is_tensor(out, (1, 2), "attention (out)")
    _is_tensor(w, (1, 3), "attention (weights)")
    assert np.allclose(w.data, [[0.0900, 0.6652, 0.2447]], atol=1e-4), "did you divide by sqrt(d)?"
    assert np.allclose(out.data, [[1.0689, 7.6312]], atol=1e-3)


def test_attention_with_batches_and_a_mask():
    q, k, v = (_rand(2, 3, 5, 4, seed=s) for s in (1, 2, 3))
    out, w = attention(Tensor(q), Tensor(k), Tensor(v), causal_mask(5))
    _is_tensor(w, (2, 3, 5, 5), "attention (weights)")
    assert np.allclose(w.data.sum(-1), 1.0), "each row of weights must add up to 1"
    assert np.all(w.data[..., np.triu_indices(5, 1)[0], np.triu_indices(5, 1)[1]] == 0), "the future must get weight 0"
    scores = q @ k.swapaxes(-1, -2) / 2 + np.triu(np.full((5, 5), -np.inf), 1)
    assert np.allclose(out.data, _np_softmax(scores) @ v)


def test_multi_head_attention():
    B, T, D, H = 2, 4, 6, 3
    x = _rand(B, T, D)
    ws = [_rand(D, D, seed=s) for s in range(1, 5)]
    out = multi_head_attention(Tensor(x), *map(Tensor, ws), H, causal_mask(T))
    _is_tensor(out, (B, T, D), "multi_head_attention")
    # the slow way: one head at a time
    d, heads = D // H, []
    for h in range(H):
        q, k, v = ((x @ w)[..., h * d:(h + 1) * d] for w in ws[:3])
        s = q @ k.swapaxes(-1, -2) / np.sqrt(d) + np.triu(np.full((T, T), -np.inf), 1)
        heads.append(_np_softmax(s) @ v)
    assert np.allclose(out.data, np.concatenate(heads, axis=-1) @ ws[3]), (
        "right shape, wrong numbers: swap the T and heads axes after the reshape, and swap them back "
        "before joining. Scale by the width of ONE head."
    )


def test_layer_norm():
    x = _rand(2, 3, 8) * 50 + 7
    out = layer_norm(Tensor(x), Tensor(np.ones(8)), Tensor(np.zeros(8)))
    _is_tensor(out, (2, 3, 8), "layer_norm")
    assert np.allclose(out.data.mean(-1), 0, atol=1e-9), "use the mean of each token's own vector (last axis)"
    assert np.allclose(out.data.var(-1), 1, atol=1e-3)
    gain, bias = np.arange(1.0, 9.0), np.full(8, 3.0)
    scaled = layer_norm(Tensor(x), Tensor(gain), Tensor(bias))
    assert np.allclose(scaled.data, out.data * gain + bias)
    assert np.allclose(layer_norm(Tensor(np.full((1, 1, 8), 4.0)), Tensor(np.ones(8)), Tensor(np.zeros(8))).data, 0), (
        "eps goes inside the square root, so a constant vector gives 0, not nan"
    )


# ---------- the model ----------

def test_block_keeps_the_residual_path():
    p = init_params(5, 4, 8, 1)["blocks"][0]
    x = Tensor(_rand(2, 4, 8))
    out = block(x, p, 2, causal_mask(4))
    _is_tensor(out, (2, 4, 8), "block")
    assert not np.allclose(out.data, x.data)
    p["wo"].data[:] = 0
    p["w2"].data[:] = 0
    assert np.allclose(block(x, p, 2, causal_mask(4)).data, x.data), (
        "when both parts output 0 the block must return x unchanged: x = x + part(norm(x))"
    )
    p["b2"].data[:] = 1.5
    assert np.allclose(block(x, p, 2, causal_mask(4)).data, x.data + 1.5), "the feed-forward part must add b2"


def test_gpt_shape_and_no_looking_ahead():
    params = init_params(vocab=7, context=10, width=16, n_layers=2, seed=1)
    tokens = np.random.default_rng(0).integers(0, 7, (3, 6))
    logits = gpt(params, tokens, 4)
    _is_tensor(logits, (3, 6, 7), "gpt")
    changed = tokens.copy()
    changed[:, 4] = (changed[:, 4] + 1) % 7
    after = gpt(params, changed, 4).data
    assert np.allclose(after[:, :4], logits.data[:, :4]), "changing token 4 changed an earlier prediction: the mask leaks"
    assert not np.allclose(after[:, 5], logits.data[:, 5]), "a later position should react to token 4"


def test_gpt_uses_positions():
    params = init_params(vocab=7, context=10, width=16, n_layers=1, seed=1)
    a = gpt(params, np.array([[1, 2, 3]]), 2).data[0, -1]
    b = gpt(params, np.array([[2, 1, 3]]), 2).data[0, -1]
    assert not np.allclose(a, b), "swapping two earlier tokens changed nothing: add the position vectors"


def test_cross_entropy():
    loss = cross_entropy(Tensor(np.zeros((2, 3, 8))), np.zeros((2, 3), dtype=int))
    assert isinstance(loss, Tensor) and loss.data.size == 1
    assert float(loss.data.sum()) == pytest.approx(np.log(8)), "equal scores over 8 tokens: the loss is log(8)"
    logits, targets = _rand(2, 3, 5), np.array([[0, 4, 2], [1, 1, 3]])
    p = _np_softmax(logits)
    want = -np.mean([np.log(p[b, t, targets[b, t]]) for b in range(2) for t in range(3)])
    assert float(cross_entropy(Tensor(logits), targets).data.sum()) == pytest.approx(want)


def test_gradients_reach_every_weight():
    params = init_params(vocab=5, context=6, width=8, n_layers=2, seed=2)
    rng = np.random.default_rng(3)
    x, y = rng.integers(0, 5, (2, 6)), rng.integers(0, 5, (2, 6))

    def loss():
        return cross_entropy(gpt(params, x, 2), y)

    loss().backward()
    h = 1e-5
    for name, p in _all_params(params).items():
        assert np.any(p.grad != 0), f"{name} got no gradient: is it used, and did you go through .data somewhere?"
        i = np.unravel_index(np.abs(p.grad).argmax(), p.shape)
        old = p.data[i]
        p.data[i] = old + h
        up = float(loss().data.sum())
        p.data[i] = old - h
        down = float(loss().data.sum())
        p.data[i] = old
        assert p.grad[i] == pytest.approx((up - down) / (2 * h), rel=1e-3, abs=1e-7), (
            f"{name}: the gradient disagrees with finite differences, so part of the graph is cut"
        )


def test_generate_takes_the_best_token_and_crops_the_context():
    params = init_params(vocab=6, context=4, width=8, n_layers=1, seed=5)
    prompt = [1, 2, 3]
    out = generate(params, prompt, 5, 2)
    assert prompt == [1, 2, 3], "don't change the caller's prompt"
    assert list(out[:3]) == [1, 2, 3] and len(out) == 8, "return the prompt followed by the new tokens"
    for n in range(3, 8):
        window = np.array([out[max(0, n - 4):n]])
        assert out[n] == gpt(params, window, 2).data[0, -1].argmax(), f"token {n} is not the highest-scoring one"


# ---------- training ----------

HALF, VOCAB = 6, 8


def _repeats(rng, n):
    """n sequences: 6 random tokens, then the same 6 again."""
    first = rng.integers(0, VOCAB, (n, HALF))
    return np.concatenate([first, first], axis=1)


def test_tiny_gpt_learns_to_copy():
    rng = np.random.default_rng(0)
    params = init_params(VOCAB, 2 * HALF, width=32, n_layers=1, seed=0)
    flat = list(_all_params(params).values())
    m = [np.zeros_like(p.data) for p in flat]
    v = [np.zeros_like(p.data) for p in flat]

    def loss_on(seqs):
        # the first half is random, so only score the predictions of the second half
        logits = gpt(params, seqs[:, :-1], 4)
        return cross_entropy(logits[:, HALF - 1:], seqs[:, HALF:])

    held_out = _repeats(np.random.default_rng(99), 200)
    first = float(loss_on(held_out).data.sum())
    for step in range(1, 301):
        for p in flat:
            p.grad = np.zeros_like(p.data)
        loss_on(_repeats(rng, 32)).backward()
        for i, p in enumerate(flat):  # Adam
            m[i] = 0.9 * m[i] + 0.1 * p.grad
            v[i] = 0.99 * v[i] + 0.01 * p.grad ** 2
            p.data -= 0.005 * (m[i] / (1 - 0.9 ** step)) / (np.sqrt(v[i] / (1 - 0.99 ** step)) + 1e-8)
    final = float(loss_on(held_out).data.sum())
    print(f"held-out loss: {first:.3f} -> {final:.3f}")
    assert final < 0.1, f"loss on new sequences went from {first:.3f} to {final:.3f}, target 0.1 (guessing is {np.log(VOCAB):.3f})"

    prompt = [3, 1, 4, 1, 5, 2]
    assert list(generate(params, prompt, HALF, 4)) == prompt * 2, "the trained model should repeat the prompt"
