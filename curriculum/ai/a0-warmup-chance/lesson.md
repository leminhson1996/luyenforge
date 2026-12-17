# Warm-up: chance, averages and logs

A language model does one thing: it gives every possible next word a probability. This lesson brings back the small amount of probability you need to understand that, mostly by counting.

## 1. A probability is a fraction

Out of 100 logins, 20 come from a new device. So the probability that a login comes from a new device is

$$
P(\text{new device}) = \frac{20}{100} = 0.2
$$

A probability is always between 0 (never) and 1 (always). The probabilities of all possible outcomes add up to 1, so here $P(\text{known device}) = 0.8$.

A full list of outcomes with their probabilities, such as $[0.2, 0.8]$, is called a **distribution**.

## 2. Conditional probability: only count some rows

$P(A \mid B)$ is read "the probability of $A$ **given** $B$". The bar means: you already know $B$ is true, so throw away every other row.

Here are 1000 logins:

| | Alert fired | No alert | Total |
|---|---|---|---|
| **Attack** | 9 | 1 | 10 |
| **Normal** | 99 | 891 | 990 |
| **Total** | 108 | 892 | 1000 |

Two questions that sound alike:

- *Given an attack, did the alert fire?* Look only at the attack row: $9 / 10 = 90\%$.
- *Given an alert, was it an attack?* Look only at the alert column: $9 / 108 \approx 8\%$.

> **Engineer's intuition:** it is a `WHERE` clause. `P(attack | alert)` is the share of attacks in `SELECT * FROM logins WHERE alert`.

The second number is small because normal logins are so common that even a few mistakes on them outnumber the real attacks. **Bayes' rule**, in the next lesson, is a formula for getting from one answer to the other. The table above is all it does.

## 3. Average and spread

Take the numbers $[2, 4, 6]$.

**Mean** (also called *expectation*, $\mathbb{E}$, or $\mu$): add them up and divide by how many there are: $12 / 3 = 4$.

**Variance** ($\sigma^2$): how spread out they are. Take each distance from the mean, square it, then average:

$$
\frac{(2-4)^2 + (4-4)^2 + (6-4)^2}{3} = \frac{4 + 0 + 4}{3} \approx 2.67
$$

Squaring stops $-2$ and $+2$ from cancelling out. The **standard deviation** $\sigma$ is the square root of the variance, about $1.63$, which brings it back to the original units.

The **Gaussian**, or normal distribution, is the familiar bell curve. The mean says where the middle is, and the standard deviation says how wide it is.

## 4. Exponentials: $e^x$

$e$ is just a number, about $2.718$, and $e^x$ is `math.exp(x)`. You need two facts:

- $e^x$ is **always positive**, even when $x$ is negative.
- It **grows very fast**.

| $x$ | $-2$ | $0$ | $1$ | $2$ | $10$ |
|---|---|---|---|---|---|
| $e^x$ | $0.14$ | $1$ | $2.72$ | $7.39$ | $22026$ |

## 5. Logs: the undo button

$\log$ reverses $e^x$. In ML, $\log$ means the natural log, `math.log`. Since $e^2 = 7.39$, we have $\log 7.39 = 2$.

The log of a probability is never positive:

| $p$ | $1$ | $0.5$ | $0.1$ | $0.01$ |
|---|---|---|---|---|
| $\log p$ | $0$ | $-0.69$ | $-2.30$ | $-4.61$ |

ML uses logs everywhere for one practical reason: **they turn multiplication into addition**.

$$
\log(a \times b) = \log a + \log b
$$

The chance of 1000 independent events is 1000 small numbers multiplied together. A computer rounds that to 0. Adding 1000 logs works fine.

## 6. Softmax: turning scores into probabilities

A model produces raw scores, called **logits**, such as $[2, 1, 0]$ for the words "cat", "dog" and "car". They can be any numbers, so they are not probabilities yet. Softmax fixes that in two steps:

1. **Make them positive** with $e^x$: $[7.39,\ 2.72,\ 1]$. The total is $11.11$.
2. **Divide by the total** so they add up to 1: $[0.67,\ 0.24,\ 0.09]$.

The highest score gets the highest probability. That is all softmax is.

## 7. Surprise: how wrong was the model?

The model gave "cat" a probability of $0.67$, and the real next word was "cat". How should we score it? Use **minus the log** of the probability it gave to the right answer:

| Probability given to the right answer | $-\log p$ | Meaning |
|---|---|---|
| $1.0$ | $0$ | certain and right: no penalty |
| $0.67$ | $0.40$ | small penalty |
| $0.1$ | $2.30$ | large penalty |
| $0.01$ | $4.61$ | confidently wrong: very large penalty |

Average this over all the examples and you get **cross-entropy loss**, the number that goes down while ChatGPT-style models train. You now know what it means: how surprised the model is by the right answers.

## Your exercise

Write four short functions in plain Python, using only `math`:

1. `conditional(both, b_total)`: $P(A \mid B)$ from counts.
2. `mean_and_variance(xs)`: return both, dividing by $n$.
3. `softmax(scores)`: the two steps from section 6.
4. `surprise(p)`: $-\log p$.

## Check yourself

- 50 alerts fired and 5 were attacks. What is $P(\text{attack} \mid \text{alert})$? *(0.1)*
- Do two equal scores give equal probabilities after softmax? *(Yes, 0.5 each.)*
- A model gives the right answer a probability of 1. What is the loss? *(0)*

## Go deeper (optional)
- 3Blue1Brown, *Bayes theorem, the geometry of changing beliefs*
- StatQuest (YouTube), the videos on mean and variance, and on softmax
