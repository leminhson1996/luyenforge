# Transformer from scratch

GPT, Claude, Llama and Gemini are all built around the same part: the **transformer block**. It is smaller than its reputation. If you can do a dot product and a softmax, you already have most of it.

Today you'll build a tiny GPT and train it. It has about 13,500 weights instead of billions, but the structure is the same.

> **Rusty?** You need three things from earlier: the dot product as a measure of agreement (*Warm-up: vectors*), softmax and cross-entropy (*Warm-up: chance*), and what `backward()` does (*Build an autograd engine*).

## 1. The job: guess the next token

A language model reads some text and gives a probability to every possible next piece. Those pieces are **tokens**: words or parts of words, each with an id number.

```
input:    the  cat  sat  on   the
target:   cat  sat  on   the  mat
```

The target is the input shifted by one. So one sentence of 5 tokens gives 5 training examples at once, and nobody has to label anything.

These letters describe the shapes for the rest of the lesson:

| Letter | Meaning | In your exercise |
|---|---|---|
| $B$ | batch: sequences processed together | 32 |
| $T$ | tokens in one sequence | up to 12 |
| $D$ | width: numbers used to describe one token | 32 |
| $V$ | vocabulary: how many different tokens exist | 8 |

## 2. From ids to vectors

An id like 5 is only a label. The model needs numbers it can compute with, so it keeps a table with one row per token, called the **embedding** table, with shape $(V, D)$. Looking up token 5 means taking row 5. The rows start random and are learned like any other weight.

After the lookup, a batch of ids with shape $(B, T)$ has become $(B, T, D)$: one vector of $D$ numbers per token.

## 3. The problem attention solves

Take "the animal didn't cross the street because **it** was tired". What is "it"? To guess what comes next, the vector for "it" needs information from the vector for "animal", six words earlier.

So each token must be able to **find** useful earlier tokens and **copy** information from them. Attention is that lookup.

> **Engineer's intuition:** a Python dict compares your query with each key, finds the one that is equal, and returns its value. Attention is a *soft* dict. It scores your query against **every** key and returns a blend of all the values, weighted by how well each key matched.

Each token's vector is multiplied by three learned matrices to make three new vectors:

- **query** $q$: what am I looking for?
- **key** $k$: what can I be found by?
- **value** $v$: what do I hand over if I'm chosen?

## 4. Attention with real numbers

One token is looking at three tokens. Its query is $q = [2, 0, 1, 1]$.

**Step 1: score.** Take the dot product of the query with each key. Bigger means a better match.

| Token | Key | Score $q \cdot k$ | Value |
|---|---|---|---|
| 1 | $[0, 1, 0, 0]$ | $0$ | $[1, 0]$ |
| 2 | $[1, 0, 1, 1]$ | $2 + 1 + 1 = 4$ | $[0, 10]$ |
| 3 | $[1, 0, 0, 0]$ | $2$ | $[4, 4]$ |

**Step 2: scale.** Divide by $\sqrt{d}$, where $d$ is the length of the key. Here $d = 4$, so divide by 2: $[0, 2, 1]$.

**Step 3: softmax.** Turn the scores into weights that add up to 1: $[0.09,\ 0.67,\ 0.24]$.

**Step 4: blend the values.**

$$
0.09 \times [1, 0] + 0.67 \times [0, 10] + 0.24 \times [4, 4] \approx [1.07,\ 7.63]
$$

The result is mostly token 2's value, because token 2 matched best. (The last step uses the unrounded weights.)

Do this for all tokens at once by stacking the queries, keys and values as the rows of three matrices:

$$
\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{Q K^\top}{\sqrt{d}}\right) V
$$

That is the famous formula, and it is exactly the four steps above. $Q K^\top$ is a $(T, T)$ table: row $i$, column $j$ says how much token $i$ cares about token $j$.

## 5. Why divide by the square root of d?

A dot product adds up $d$ terms, so it tends to get bigger as vectors get longer. For random vectors, its typical size (standard deviation) is $\sqrt{d}$: about 2 when $d = 4$, 8 when $d = 64$ and 22 when $d = 512$.

Softmax reacts strongly to size. Look at the same pattern of scores, only larger:

| Scores | After softmax |
|---|---|
| $[0, 2, 1]$ | $[0.09,\ 0.67,\ 0.24]$ |
| $[0, 16, 8]$ | $[0.0000,\ 0.9997,\ 0.0003]$ |

In the second row one token takes everything. A small change in the scores now changes nothing, so the gradient is close to zero and learning stalls. Dividing by $\sqrt{d}$ keeps the scores at the same typical size for any width.

## 6. No looking ahead

In training the model sees the whole sentence at once. While predicting the word after "cat", it could simply look at the next token and copy the answer. It would score perfectly and learn nothing.

So you block the future. Before softmax, add $-\infty$ to every score where a token looks at a later one:

$$
\text{mask} = \begin{bmatrix} 0 & -\infty & -\infty \\ 0 & 0 & -\infty \\ 0 & 0 & 0 \end{bmatrix}
$$

Row 1 may only look at token 1. Row 3 may look at all three. Since $e^{-\infty} = 0$, blocked tokens get a weight of exactly 0, and the others still add up to 1. This is called a **causal mask**.

## 7. Several heads

One attention can only blend in one way. But "it" may need the noun it refers to **and** the verb nearby. So the model runs several smaller attentions side by side, called **heads**.

It doesn't cost more, because the width is split between them. With $D = 32$ and 4 heads, each head works on 8 numbers:

```
(B, T, 32)  →  reshape   →  (B, T, 4, 8)
            →  swap axes →  (B, 4, T, 8)    attention works on the last two axes
            →  attention →  (B, 4, T, 8)
            →  swap back →  (B, T, 4, 8)
            →  reshape   →  (B, T, 32)
```

A last matrix, $W_o$, mixes what the heads found.

The swap matters. If you reshape directly to $(B, 4, T, 8)$, the shape is right but the numbers of different tokens are jumbled together. Nothing crashes. The model just learns badly.

## 8. Where am I? Positions

Attention has a surprising gap: it ignores order. It is a weighted sum, and a sum doesn't change when you reorder its items. To the last token, "dog bites man" and "man bites dog" would offer the same set of earlier words.

The simple fix is a second table with one learned vector per **position**. Add it to the token's vector at the start:

$$
x_t = \text{token vector} + \text{position vector}_t
$$

Now "dog in place 1" and "dog in place 3" are different vectors.

## 9. The rest of the block

Attention moves information **between** tokens. Three more parts complete the block.

**Feed-forward layer.** A small two-layer network applied to each token separately. It widens the vector 4 times, applies ReLU, and shrinks it back. Attention gathers the information, and this layer processes it.

**Residual path.** Each part is *added* to its input rather than replacing it: $x = x + \text{part}(x)$. From A2 you know that `+` passes a gradient through unchanged. So the gradient has a direct road from the loss to the first layer, even with 100 blocks in between.

**Layer norm.** Before each part, shift and scale each token's vector to mean 0 and variance 1. That keeps the numbers at a steady size however deep the network is. For $[1, 3]$ the mean is 2 and the variance is 1, so it becomes $[-1, 1]$. Two learned vectors, *gain* and *bias*, then let the model rescale it.

Together, the whole block is two lines:

```
x = x + attention(norm(x))
x = x + feed_forward(norm(x))
```

## 10. The whole GPT

```
token ids                     (B, T)
→ token table + positions     (B, T, D)
→ block, repeated N times     (B, T, D)
→ layer norm                  (B, T, D)
→ multiply by the head matrix (B, T, V)     one score per possible next token
```

Those final scores are the **logits**. Training uses the cross-entropy loss you know: the average of $-\log(\text{probability given to the right token})$. With 8 tokens, pure guessing gives $\log 8 \approx 2.08$.

To **generate** text, run the model, take the scores at the last position, choose a token, add it to the text, and repeat. Today you always take the highest score, which is called *greedy* decoding. Chat models usually pick at random according to the probabilities.

> **Engineer's intuition:** the score table is $T \times T$, so twice the context means four times the scores. And naive generation recomputes every old token at every step. Real servers store the old keys and values instead. That is the **KV cache**, and it is why long chats use so much GPU memory.

## 11. Proof that it works

The tests train your model to **copy**: it sees 6 random tokens and must repeat them.

```
3 1 4 1 5 2  →  3 1 4 1 5 2
```

The tokens are random, so there is nothing to memorise. The only way to win is to look back at the right place. This is the loss after 300 steps, on sequences the model has never seen:

| Model | Loss | |
|---|---|---|
| Guessing | 2.08 | |
| Without the transformer block | 2.09 | no better than guessing |
| Without positions | 1.47 | knows which tokens appeared, not their order |
| Complete | below 0.001 | copies correctly |

Inside the trained model, one head does what you would write by hand. On average it puts about 98% of its weight on the token exactly 5 places back, which is the next one to copy. Nobody programmed that. It came from the gradient.

## 12. What modern models change

The structure above is close to GPT-2. Most current open models keep it and swap some parts:

| Part | Here | Often used now | Why |
|---|---|---|---|
| Positions | learned table | RoPE (rotates queries and keys) | works with distance between tokens |
| Norm | LayerNorm | RMSNorm | simpler and faster |
| Feed-forward | ReLU | SwiGLU | better results for the same size |
| Heads | separate keys and values | grouped-query attention | smaller KV cache |

When you read about a new model, ask which of these parts it changed. It is usually a short list.

## Common traps

1. **Softmax over the wrong axis.** Each *row* of the score table must add up to 1, so use the last axis.
2. **Reshaping without swapping** when splitting or joining heads. The shape is right and the numbers are wrong.
3. **Scaling by the full width.** Divide by the square root of *one head's* width, $D / \text{heads}$.
4. **A mask that is off by one.** If a token can't see itself, the first row is all $-\infty$ and you get `nan`. If it can see one step ahead, training looks wonderful and generation is rubbish.
5. **Replacing instead of adding.** Forgetting `x +` loses the residual path.

## Your exercise

Write nine short functions in `solution.py`. Most are 1 to 6 lines, and each uses the ones before it:

1. `softmax`, `causal_mask`, `attention`: sections 4 to 6.
2. `multi_head_attention`: section 7.
3. `layer_norm`, `block`: section 9.
4. `gpt`, `cross_entropy`, `generate`: section 10.

You write only the forward pass. The file includes `Tensor`, which is your A2 engine working on whole arrays, so `backward()` is free.

It's fine to take two sessions. Stopping after `multi_head_attention` is a good halfway point. The last test trains your model on the copy task and expects a loss below 0.1.

## Check yourself

- A token's scores are $[0, 0]$. What are its weights? *(0.5 and 0.5.)*
- With 10 tokens, what is the shape of the score table? *(10 by 10, for each head.)*
- Which part lets tokens exchange information, and which works on each token alone? *(Attention; the feed-forward layer.)*

## Go deeper (optional)
- 3Blue1Brown, *Neural Networks*, the chapters on transformers and attention. The best pictures of this topic.
- Jay Alammar, *The Illustrated Transformer*
- Karpathy, "Let's build GPT: from scratch, in code, spelled out"
- Vaswani et al., *Attention Is All You Need* (2017): the original paper, readable after today
