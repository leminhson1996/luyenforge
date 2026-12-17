import numpy as np
import pytest

from solution import (
    accuracy_interval, decode, dpo_loss, encode, lora_forward, lora_grads, lora_merge,
    merge_pair, sequence_logprob, sft_loss, train_bpe,
)


def _rand(*shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def _softmax(x):
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


# ---------- part 1: tokeniser ----------

def test_merge_pair():
    ids = [1, 2, 3, 1, 2]
    assert merge_pair(ids, (1, 2), 9) == [9, 3, 9]
    assert ids == [1, 2, 3, 1, 2], "return a new list, don't change the input"
    assert merge_pair([1, 1, 1], (1, 1), 9) == [9, 1], "an item can only be used once"
    assert merge_pair([2, 1], (1, 2), 9) == [2, 1], "the order inside the pair matters"
    assert merge_pair([], (1, 2), 9) == []


def test_train_bpe_matches_the_worked_example():
    merges = train_bpe("hug hugs hugging", 3)
    assert list(merges.items()) == [((104, 117), 256), ((256, 103), 257), ((32, 257), 258)], (
        "expected h+u, then hu+g, then space+hug. Recount the pairs after every merge, "
        "and on a tie take the smallest pair"
    )


def test_train_bpe_stops_when_nothing_repeats():
    assert train_bpe("abcd", 10) == {}
    assert train_bpe("", 10) == {}
    assert len(train_bpe("hug hugs hugging", 100)) == 3


def test_encode():
    merges = train_bpe("hug hugs hugging", 3)
    assert encode("hug", merges) == [257]
    assert encode("a hug", merges) == [97, 258]
    assert encode("gu", merges) == [103, 117]
    assert encode("", merges) == []


def test_round_trip_on_text_the_tokeniser_never_saw():
    merges = train_bpe("the cat sat on the mat. the hat is on the cat. " * 5, 40)
    for text in ["the cat", "xin chào, tôi đang học", "🙂 mixed: the 猫", "\n\t  "]:
        ids = encode(text, merges)
        assert decode(ids, merges) == text
        assert len(ids) <= len(text.encode("utf-8"))


def test_decode_half_a_character():
    half = encode("à", {})[:1]
    assert decode(half, {}) == "\ufffd", 'use errors="replace"'
    assert decode(encode("à", {}), {}) == "à", "join all the bytes first, then decode once"


# ---------- part 2: fine-tuning loss ----------

def test_sequence_logprob():
    logits, targets = _rand(2, 4, 5), np.array([[0, 4, 2, 1], [3, 3, 0, 2]])
    mask = np.array([[0, 0, 1, 1], [0, 1, 1, 1]])
    p = _softmax(logits)
    want = [sum(np.log(p[b, t, targets[b, t]]) for t in range(4) if mask[b, t]) for b in range(2)]
    got = np.asarray(sequence_logprob(logits, targets, mask))
    assert got.shape == (2,), "one number per sequence"
    assert np.allclose(got, want), "sum over the marked tokens only"


def test_sequence_logprob_with_huge_logits():
    logits = np.array([[[1000.0, 0.0], [0.0, 0.0]]])
    got = sequence_logprob(logits, np.array([[1, 0]]), np.array([[1, 1]]))
    assert np.allclose(got, [-1000.0 + np.log(0.5)]), "work in log space: x - max - log(sum(exp(x - max)))"


def test_sft_loss_ignores_the_prompt():
    logits, targets = _rand(2, 4, 5, seed=1), np.array([[0, 4, 2, 1], [3, 3, 0, 2]])
    mask = np.array([[0, 0, 0, 1], [0, 1, 1, 1]])
    p = _softmax(logits)
    want = -np.mean([np.log(p[b, t, targets[b, t]]) for b in range(2) for t in range(4) if mask[b, t]])
    assert float(sft_loss(logits, targets, mask)) == pytest.approx(want), (
        "divide by the number of marked tokens in the batch, not by the number of sequences or all tokens"
    )
    changed = logits.copy()
    changed[0, :3] += _rand(3, 5, seed=2) * 10
    assert float(sft_loss(changed, targets, mask)) == pytest.approx(want), "prompt tokens must not affect the loss"


# ---------- part 3: LoRA ----------

def test_lora_forward_and_merge():
    x, W, A, B = _rand(3, 6), _rand(6, 4, seed=1), _rand(6, 2, seed=2), _rand(2, 4, seed=3)
    out = lora_forward(x, W, A, B, alpha=8)
    assert np.allclose(out, x @ W + 4.0 * (x @ A @ B)), "the scale is alpha / r, with r = 2 here"
    assert np.allclose(lora_forward(x, W, A, np.zeros_like(B), 8), x @ W), "B = 0 must leave the layer unchanged"
    before = W.copy()
    assert np.allclose(x @ lora_merge(W, A, B, 8), out), "merging must not change the output"
    assert np.array_equal(W, before), "lora_merge changed W"


def test_lora_grads_match_finite_differences():
    x, W, A, B = _rand(5, 6), _rand(6, 4, seed=1), _rand(6, 2, seed=2), _rand(2, 4, seed=3)
    goal = _rand(5, 4, seed=4)

    def loss():
        return 0.5 * np.sum((lora_forward(x, W, A, B, 6) - goal) ** 2)

    dA, dB = lora_grads(x, A, B, 6, lora_forward(x, W, A, B, 6) - goal)
    h = 1e-6
    for name, M, dM in [("A", A, dA), ("B", B, dB)]:
        assert dM.shape == M.shape, f"d{name} must have the shape of {name}"
        for i in np.ndindex(M.shape):
            old = M[i]
            M[i] = old + h
            up = loss()
            M[i] = old - h
            down = loss()
            M[i] = old
            assert dM[i] == pytest.approx((up - down) / (2 * h), rel=1e-4, abs=1e-5), f"d{name}[{i}] is wrong"


def test_lora_learns_a_new_task_with_few_weights():
    d, r, alpha = 64, 2, 4
    rng = np.random.default_rng(0)
    W = rng.normal(size=(d, d)) / np.sqrt(d)
    # the new task differs from the old one by a rank-2 change
    W_new = W + rng.normal(size=(d, 2)) @ rng.normal(size=(2, d)) / d
    x, x_test = rng.normal(size=(512, d)), rng.normal(size=(256, d))
    A, B = rng.normal(size=(d, r)) / np.sqrt(d), np.zeros((r, d))

    def test_error():
        return float(np.mean((lora_forward(x_test, W, A, B, alpha) - x_test @ W_new) ** 2))

    first = test_error()
    for _ in range(400):
        grad_out = (lora_forward(x, W, A, B, alpha) - x @ W_new) / len(x)
        dA, dB = lora_grads(x, A, B, alpha, grad_out)
        A, B = A - 0.1 * dA, B - 0.1 * dB
    final = test_error()
    print(f"error on new inputs: {first:.5f} -> {final:.7f}, training {A.size + B.size} of {W.size} weights")
    assert final < first / 100, f"error went from {first:.5f} to {final:.5f}: expected at least 100 times lower"


# ---------- part 4: preferences and evals ----------

def test_dpo_loss_values():
    zero = np.zeros(3)
    loss, dc, dr = dpo_loss(np.full(3, -5.0), np.full(3, -9.0), np.full(3, -5.0), np.full(3, -9.0))
    assert loss == pytest.approx(np.log(2)), "before any training the model equals the reference: the loss is log 2"
    better, _, _ = dpo_loss(zero + 10, zero, zero, zero, beta=0.1)
    worse, _, _ = dpo_loss(zero, zero + 10, zero, zero, beta=0.1)
    assert better == pytest.approx(np.log(1 + np.exp(-1))) and worse == pytest.approx(np.log(1 + np.exp(1)))
    assert np.all(dc < 0) and np.all(dr > 0), "going downhill must raise the chosen answer and lower the rejected one"


def test_dpo_gradients_match_finite_differences():
    c, r, rc, rr = (_rand(4, seed=s) * 5 for s in range(4))
    _, dc, dr = dpo_loss(c, r, rc, rr, beta=0.5)
    assert np.shape(dc) == (4,) and np.shape(dr) == (4,)
    h = 1e-6
    for name, arr, grad in [("chosen", c, dc), ("rejected", r, dr)]:
        for i in range(4):
            old = arr[i]
            arr[i] = old + h
            up = dpo_loss(c, r, rc, rr, beta=0.5)[0]
            arr[i] = old - h
            down = dpo_loss(c, r, rc, rr, beta=0.5)[0]
            arr[i] = old
            assert grad[i] == pytest.approx((up - down) / (2 * h), rel=1e-4, abs=1e-8), (
                f"d_{name}[{i}] is wrong: remember the 1/n from the mean, and beta"
            )


def test_dpo_survives_extreme_margins():
    with np.errstate(all="raise", under="ignore"):
        z = np.zeros(1)
        low, dc, _ = dpo_loss(z - 1000, z, z, z, beta=1.0)
        high, dc2, _ = dpo_loss(z + 1000, z, z, z, beta=1.0)
    assert low == pytest.approx(1000) and dc[0] == pytest.approx(-1)
    assert high == pytest.approx(0) and dc2[0] == pytest.approx(0)


def test_dpo_teaches_a_tiny_model_to_prefer_an_answer():
    # a "model" that picks one of 4 answers. People always preferred answer 2.
    start = np.array([2.0, 1.0, 0.0, 1.0])
    ref = np.log(_softmax(start))
    scores, rejected = start.copy(), np.array([0, 1, 3])
    for _ in range(300):
        p = _softmax(scores)
        logp = np.log(p)
        _, dc, dr = dpo_loss(logp[[2, 2, 2]], logp[rejected], ref[[2, 2, 2]], ref[rejected], beta=1.0)
        grad = np.zeros(4)
        for a, g in [*zip([2, 2, 2], dc), *zip(rejected, dr)]:
            grad += g * (np.eye(4)[a] - p)
        scores -= 0.5 * grad
    before, after = _softmax(start)[2], _softmax(scores)[2]
    print(f"probability of the preferred answer: {before:.2f} -> {after:.2f}")
    assert after > 0.9, f"the preferred answer went from {before:.2f} to {after:.2f}, expected above 0.9"


def test_accuracy_interval():
    assert accuracy_interval(80, 100) == pytest.approx((0.8, 0.7216, 0.8784), abs=1e-4)
    p, low, high = accuracy_interval(800, 1000)
    assert high - low == pytest.approx(0.0496, abs=1e-4), "10 times the questions, about 3 times narrower"
    assert accuracy_interval(99, 100)[2] == 1.0, "an accuracy can't be above 1"
    assert accuracy_interval(1, 100)[1] == 0.0, "an accuracy can't be below 0"
