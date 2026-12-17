"""A4 · Modern LLM training: the small functions behind the big words.

Eleven short functions, in four independent parts. Plain Python and NumPy only.
Press ▶ Run tests to grade your work. You can do the parts in any order.
"""
import numpy as np


# ---------------------------------------------------------------- part 1: tokeniser

def merge_pair(ids, pair, new_id):
    """Replace every occurrence of `pair` in the list `ids` with `new_id`.

    Go left to right, and don't reuse an item: merging (1, 1) in [1, 1, 1] gives
    [new_id, 1]. Returns a new list and leaves `ids` unchanged.
    """
    raise NotImplementedError


def train_bpe(text, n_merges):
    """Learn merge rules from a text (byte pair encoding).

    Start from list(text.encode("utf-8")), so the first 256 ids are the plain bytes.
    Repeat up to n_merges times:
      1. count every pair of neighbours, with zip(ids, ids[1:])
      2. take the most frequent pair. On a tie take the smallest pair, as Python
         compares tuples: (97, 98) before (98, 97).
      3. stop early if there is no pair, or the best one appears only once
      4. give it the next free id (256, 257, ...) and merge it everywhere
    Returns the rules as a dict {(left, right): new_id}, in the order learned.
    """
    raise NotImplementedError


def encode(text, merges):
    """Text to token ids: start from the UTF-8 bytes, apply every rule in the order learned."""
    raise NotImplementedError


def decode(ids, merges):
    """Token ids back to text.

    Expand each id into its bytes, join them all, and only then decode as UTF-8 with
    errors="replace" (one token can hold half a character).
    """
    raise NotImplementedError


# ---------------------------------------------------------------- part 2: fine-tuning loss

def sequence_logprob(logits, targets, mask):
    """Log-probability the model gives to the marked tokens of each sequence.

    logits: (B, T, V) array. targets: (B, T) ints.
    mask: (B, T), 1 for tokens that count (the answer), 0 for the rest (the prompt).
    For each sequence, SUM log p(target) over the marked tokens. Returns shape (B,).
    Must be exact for logits as large as 1000, so don't take the log of a softmax
    that has rounded to 0: log softmax(x) = x - max - log(sum(exp(x - max))).
    """
    raise NotImplementedError


def sft_loss(logits, targets, mask):
    """Supervised fine-tuning loss: minus the average log-probability per MARKED token.

    The average is over all marked tokens in the batch together. Returns a float.
    """
    raise NotImplementedError


# ---------------------------------------------------------------- part 3: LoRA

def lora_forward(x, W, A, B, alpha):
    """A frozen layer plus a small trainable correction.

    x: (n, d_in). W: (d_in, d_out), frozen. A: (d_in, r). B: (r, d_out).
    Returns x @ W + (alpha / r) * x @ A @ B, where r is the number of columns of A.
    """
    raise NotImplementedError


def lora_grads(x, A, B, alpha, grad_out):
    """Gradients for the two small matrices only. W is frozen, so it gets none.

    grad_out: (n, d_out), the gradient of the loss with respect to the layer's output.
    Returns (dA, dB), with the shapes of A and B.
    Reminder from A3: for y = p @ q, the gradients are dp = dy @ q.T and dq = p.T @ dy.
    """
    raise NotImplementedError


def lora_merge(W, A, B, alpha):
    """One ordinary (d_in, d_out) matrix that behaves like W plus the correction.

    Used after training, so that serving costs nothing extra. Don't change W.
    """
    raise NotImplementedError


# ---------------------------------------------------------------- part 4: preferences and evals

def dpo_loss(chosen, rejected, ref_chosen, ref_rejected, beta=0.1):
    """Direct Preference Optimisation.

    Four arrays of shape (n,), one entry per pair of answers. Each entry is a sequence
    log-probability. chosen / rejected come from the model in training, ref_* from the
    frozen copy made before training started.
      margin = beta * ((chosen - ref_chosen) - (rejected - ref_rejected))
      loss   = mean of -log(sigmoid(margin))
    Returns (loss, d_chosen, d_rejected): a float, and the gradients of the loss with
    respect to `chosen` and `rejected`, each of shape (n,).
    Must not overflow for margins of +1000 or -1000: np.logaddexp(0, z) is log(1 + e^z).
    """
    raise NotImplementedError


def accuracy_interval(n_correct, n_total):
    """Accuracy on an eval set, with its 95% interval.

    p = n_correct / n_total, margin = 1.96 * sqrt(p * (1 - p) / n_total)
    Returns (p, low, high) as floats, with low and high kept between 0 and 1.
    """
    raise NotImplementedError
