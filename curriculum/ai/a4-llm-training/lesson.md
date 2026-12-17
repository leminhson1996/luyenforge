# Modern LLM training

In the last lesson you built a GPT and trained it to copy. A model like the ones you chat with has the same structure. What differs is the **training**: how text becomes tokens, what the model sees, in which order, and how anyone knows it got better.

The words sound heavy: BPE, SFT, LoRA, DPO. Each one hides a small idea, and today you'll write each in a few lines.

> **Rusty?** You need cross-entropy and log-probabilities (*Warm-up: chance*), and matrix shapes (*Warm-up: vectors*).

## 1. The whole road

| Stage | Data | What the model learns |
|---|---|---|
| 1. Tokeniser | raw text | how to cut text into pieces |
| 2. Pretraining | trillions of tokens of text and code | language, facts, patterns |
| 3. Supervised fine-tuning (SFT) | thousands of example conversations | to answer, instead of just continuing |
| 4. Preference tuning | pairs of answers: better and worse | which answers people prefer |
| 5. Evaluation | questions it has not seen | nothing: this is where *you* learn |

After stage 2 you have a **base model**. Ask it "What is the capital of France?" and it may continue with "What is the capital of Spain?", because lists of questions are common in its data. Stages 3 and 4 turn it into an assistant.

> **Engineer's intuition:** stage 2 costs millions and a few companies do it. Stages 3 to 5 can run on one rented GPU. That is where your work will be.

## 2. Tokeniser: byte pair encoding

Why not one token per letter? Sequences get long, and attention costs grow with the square of the length. Why not one per word? There are too many words, and new ones appear every day.

**Byte pair encoding (BPE)** is the compromise. Start with single bytes. Then repeat: find the most frequent pair of neighbours and glue it into a new token.

Take the text `hug hugs hugging`, which is 16 bytes:

| Step | Most frequent pair | New token | Length now |
|---|---|---|---|
| start | | | 16 |
| 1 | `h` + `u` (3 times) | `hu` = 256 | 13 |
| 2 | `hu` + `g` (3 times) | `hug` = 257 | 10 |
| 3 | space + `hug` (2 times) | `␣hug` = 258 (`␣` is a space) | 8 |

The new ids start at 256 because the 256 possible bytes already use 0 to 255. After step 3 no pair appears twice, so it stops. In step 1, `u` + `g` also appeared 3 times. Your code needs a fixed rule for ties, so take the smaller pair.

The list of merge rules **is** the tokeniser. To encode new text, apply the rules in the order they were learned.

Since everything starts from bytes, any text works, even emoji. But it is not equally efficient. Learning 500 merges from the English text of the previous lesson gives this:

| Sentence | Bytes | Tokens |
|---|---|---|
| The model learns from the next token. | 37 | 9 |
| Mô hình học từ token tiếp theo. | 39 | 30 |

The same meaning costs three times as much, because the tokeniser hardly saw any Vietnamese. Real tokenisers learn from many languages, so the gap is smaller, but it exists. You pay per token, so it is worth measuring for your own language.

## 3. Pretraining: simple idea, huge scale

The loss is the one you already wrote: predict the next token, cross-entropy, repeat. The difficulty is size.

A useful rule of thumb for the work, counted in arithmetic operations:

$$
\text{operations} \approx 6 \times \text{weights} \times \text{training tokens}
$$

For 7 billion weights and 140 billion tokens, that is about $5.9 \times 10^{21}$. A modern GPU that really delivers $4 \times 10^{14}$ per second needs about 170 days. So you would use hundreds of GPUs, and then you have a distributed systems problem.

How many tokens should you use? A well-known study (*Chinchilla*, 2022) found that about 20 tokens per weight was the best use of a fixed training budget. Many newer models use far more, because a smaller model trained for longer is cheaper to **run** afterwards.

Data quality matters as much as quantity. Much of the real work is removing duplicates, spam and broken pages.

## 4. Supervised fine-tuning

Now show the model good conversations. They are flattened into one sequence, with special tokens marking who is speaking (a **chat template**):

```
<user> What is 2 + 2? <assistant> 4. <end>
```

The loss is still next-token cross-entropy, with one change: the **mask**. Count only the tokens the assistant should write.

```
tokens:  <user>  What  is  2 + 2 ?  <assistant>   4   .   <end>
mask:       0      0    0   0 0 0 0       0       1   1     1
```

Without the mask, the model is also trained to write the user's questions.

In symbols, with $m_t$ as the mask:

$$
L = -\frac{\sum_t m_t \log p(\text{token}_t)}{\sum_t m_t}
$$

In words: the average surprise over the answer tokens only. Divide by the number of *marked* tokens, otherwise a long prompt makes the loss look small.

Quality beats quantity here too. A thousand careful examples can do more than a hundred thousand sloppy ones.

## 5. LoRA: fine-tune under 1% of the weights

Training all the weights of a large model needs a lot of memory, and you must store a full copy for every task. **LoRA** (low-rank adaptation) avoids both.

Freeze the big matrix $W$. Next to it, learn a small correction made of two thin matrices:

$$
y = xW + \frac{\alpha}{r}\, x A B
$$

With $W$ of shape $(4096, 4096)$ and a rank of $r = 16$:

| | Shape | Weights |
|---|---|---|
| $W$ (frozen) | $4096 \times 4096$ | 16,777,216 |
| $A$ | $4096 \times 16$ | 65,536 |
| $B$ | $16 \times 4096$ | 65,536 |

You train 131,072 weights, which is 0.8%. It works because adapting to a new task usually needs a *simple* change to $W$, and from *Linear algebra you can run* you know that simple changes have low rank. $\alpha$ is only a volume knob for the correction.

**Two details:**

- **$B$ starts at zero**, so $AB = 0$ and the model begins exactly as it was. $A$ starts random. If both were zero, neither would get a gradient and nothing would ever move.
- **Merge at the end.** $W + \frac{\alpha}{r}AB$ is one ordinary matrix, so serving costs nothing extra. Or keep the adapters separate and swap them per customer on one shared model.

> **Engineer's intuition:** LoRA is a patch file. The original stays untouched, and you ship a small diff.

## 6. Preferences: DPO

For many questions there is no single right answer, but people can easily say which of two they prefer. **Direct preference optimisation (DPO)** learns from such pairs: one *chosen* and one *rejected* answer to the same prompt.

Let $\log p$ be the log-probability of a whole answer, which is the sum over its tokens. Keep a frozen copy of the model from before training, the **reference**. Then ask: compared with the reference, how much more do we now like the chosen answer than the rejected one?

$$
\begin{aligned}
\text{gain}(y) &= \log p(y) - \log p_{\text{ref}}(y) \\
m &= \beta \, \big[\, \text{gain}(\text{chosen}) - \text{gain}(\text{rejected}) \,\big]
\end{aligned}
$$

$m$ is called the margin. The loss turns it into something to minimise:

$$
L = -\log \sigma(m), \qquad \sigma(m) = \frac{1}{1 + e^{-m}}
$$

$\sigma$ is the sigmoid from A1: it squeezes any number into the range 0 to 1. Here is how the loss behaves:

| Margin $m$ | Loss | How hard it pushes, $\sigma(-m)$ |
|---|---|---|
| $-1$ (prefers the wrong one) | 1.31 | 0.73 |
| $0$ (start of training) | 0.69 | 0.50 |
| $1$ | 0.31 | 0.27 |
| $3$ (clearly right) | 0.05 | 0.05 |

Pairs it already gets right barely push any more. The gradients follow directly: minus $\beta\,\sigma(-m)$ for the chosen answer, plus the same for the rejected one, and divide by the number of pairs for the average.

Why the reference? Without it, the model can raise its score by drifting into strange text. $\beta$ sets how tightly it is held: a larger $\beta$ keeps it closer.

DPO is the simplest member of a family. **RLHF** trains a separate model to score answers, then uses reinforcement learning. Models that "reason" are often trained with reinforcement learning on tasks with checkable answers, such as maths and code with tests.

## 7. Evaluation: did it get better?

This is the part teams skip, and the one that decides whether the rest was worth it.

Suppose your model gets 80 of 100 questions right. How sure is that 80%? A good estimate of the 95% interval is:

$$
p \pm 1.96 \sqrt{\frac{p(1-p)}{n}}
$$

| Result | Accuracy | 95% interval |
|---|---|---|
| 80 of 100 | 80% | 72% to 88% |
| 83 of 100 | 83% | 76% to 90% |
| 800 of 1000 | 80% | 77.5% to 82.5% |

The first two overlap almost completely, so "our new model is 3 points better" means nothing yet. To halve the interval you need 4 times as many questions. A cheaper way is to run both models on the *same* questions and look only at the ones where they differ.

Three rules that prevent most mistakes:

1. **Write the eval before you train.** Otherwise you'll choose the questions that flatter your result.
2. **Keep eval questions out of the training data.** If they leak in (*contamination*), the score is worthless. It is the data leakage problem from A1.
3. **If a model is the judge, check the judge.** Model judges tend to favour longer answers and can favour whichever comes first. Swap the order, and compare with human ratings on a sample.

## 8. What should you actually do?

Go down this list and stop as soon as the result is good enough:

1. **Better prompt**, with a few examples in it. Takes minutes.
2. **Retrieval**: put the relevant documents in the prompt. Best for *knowledge*, above all if it changes.
3. **LoRA fine-tuning** with SFT. Best for *behaviour*: a fixed format, a style, one narrow task, or making a small cheap model do the job of a big one.
4. **DPO**, if you have real preference pairs, for example from users choosing between answers.
5. **Pretraining.** Almost never.

A common and expensive mistake is fine-tuning to teach facts. The model may pick them up poorly, you can't see where an answer came from, and you must retrain whenever something changes.

## Common traps

1. **Encoding with the rules in the wrong order.** Rule 257 uses token 256, so 256 must be made first.
2. **Decoding token by token.** One token can hold half of `à`. Join all the bytes first.
3. **Averaging the SFT loss over all tokens**, prompt included.
4. **Forgetting $\alpha / r$** in the gradient or when merging. The merged model then behaves differently from the one you tested.
5. **Computing $\log(1 + e^{z})$ directly.** It overflows for large $z$. Use `np.logaddexp(0, z)`.

## Your exercise

Eleven short functions in four **independent** parts, so you can do one part per session:

1. **Tokeniser:** `merge_pair`, `train_bpe`, `encode`, `decode` (section 2).
2. **Fine-tuning loss:** `sequence_logprob`, `sft_loss` (section 4).
3. **LoRA:** `lora_forward`, `lora_grads`, `lora_merge` (section 5).
4. **Preferences and evals:** `dpo_loss`, `accuracy_interval` (sections 6 and 7).

The tests then use your code. Your LoRA adapts a frozen layer to a new task by training 256 weights instead of 4,096, and your DPO teaches a tiny model to prefer an answer it used to give 7% of the time.

## Check yourself

- A model has not been trained with DPO yet. What is its DPO loss? *($\log 2 \approx 0.69$, because the margin is 0.)*
- Why does LoRA cost nothing extra when serving? *(You can merge the correction into $W$.)*
- Prices change every week and the assistant must know them. What do you use? *(Retrieval.)*

## Go deeper (optional)
- Karpathy, "Let's build the GPT Tokenizer"
- Hu et al., *LoRA: Low-Rank Adaptation of Large Language Models*
- Rafailov et al., *Direct Preference Optimization*
- Hoffmann et al., *Training Compute-Optimal Large Language Models* (the Chinchilla study)
