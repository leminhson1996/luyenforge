# Probability that survives contact with data

A language model outputs one thing: a probability distribution over the next token. Training it means making the observed data more probable. Evaluating it means measuring how surprised it was. Both come down to a handful of formulas, and each has a numerical trap that will hand you `nan` on real inputs.

Today you'll implement those formulas so that they still work when the logits are 1000.

> **New here, or rusty?** Do *Warm-up: chance, averages and logs* first. It explains conditional probability, logs and softmax with small numbers.

## 1. Bayes' rule and base rates

Conditional probability $P(A \mid B)$ is the probability of $A$ given that $B$ happened. Bayes' rule turns it around:

$$
P(H \mid E) = \frac{P(E \mid H)\, P(H)}{P(E)}, \qquad P(E) = P(E \mid H)\,P(H) + P(E \mid \neg H)\,P(\neg H)
$$

$H$ is the *hypothesis* ("this login is malicious"), $E$ is the *evidence* ("the alert fired"), and $\neg$ means "not".

Here $P(H)$ is the **prior** (the base rate), $P(E \mid H)$ is the **sensitivity**, and $P(E \mid \neg H)$ is the **false positive rate**.

A detection rule fires on 99% of malicious logins and on 1% of benign ones. One login in a thousand is malicious. The rule fires. How likely is the login to be malicious?

$$
P(\text{malicious} \mid \text{alert}) = \frac{0.99 \times 0.001}{0.99 \times 0.001 + 0.01 \times 0.999} \approx 0.09
$$

The same thing by counting, with 100,000 logins:

- 100 are malicious, and 99 of them fire the alert.
- 99,900 are benign, and 1% of them, 999, fire it too.
- So of $99 + 999 = 1098$ alerts, 99 are real: $99 / 1098 \approx 0.09$.

About 9%. Roughly ten alerts out of eleven are noise, even though the rule is "99% accurate".

> **Engineer's intuition:** this is alert fatigue as arithmetic. When the base rate is low, the false positive rate drives precision, not the sensitivity. Cutting the false positive rate from 1% to 0.1% lifts the posterior to about 50%.

## 2. Expectation, variance and the Gaussian

The **expectation** is the probability-weighted average, and the **variance** is the expected squared distance from it:

$$
\mathbb{E}[X] = \sum_x x\, p(x), \qquad \operatorname{Var}(X) = \mathbb{E}\big[(X - \mathbb{E}[X])^2\big]
$$

The Gaussian (normal) distribution is fully described by those two numbers, $\mu$ and $\sigma^2$:

$$
p(x) = \frac{1}{\sqrt{2\pi\sigma^2}} \exp\!\left(-\frac{(x-\mu)^2}{2\sigma^2}\right)
$$

It turns up in weight initialisation, in noise for diffusion models, and wherever many small independent effects add up.

## 3. Maximum likelihood

You have data and a family of distributions with parameters $\theta$. **Maximum likelihood estimation (MLE)** picks the $\theta$ under which the data is most probable. Products of many probabilities underflow, so you take logs and get a sum:

$$
\hat\theta = \arg\max_\theta \sum_{i=1}^{n} \log p(x_i \mid \theta)
$$

The symbol $\arg\max_\theta$ means "the value of $\theta$ that makes this largest".

**With a coin:** you see 7 heads in 10 flips. Which bias $\theta$ makes that most likely? If $\theta = 0.5$, the probability of one such sequence is $0.5^{10} \approx 0.00098$. If $\theta = 0.7$, it is $0.7^7 \times 0.3^3 \approx 0.0022$, more than twice as likely. No other value does better, so the maximum likelihood estimate is 0.7. It is the value you would have guessed.

For a Gaussian, setting the derivative to zero gives

$$
\hat\mu = \frac{1}{n}\sum_i x_i, \qquad \hat\sigma^2 = \frac{1}{n}\sum_i (x_i - \hat\mu)^2
$$

Note the $1/n$. The "unbiased" sample variance divides by $n-1$, and that is a different estimator. Also notice that the log-density is $-(x-\mu)^2 / 2\sigma^2$ plus a constant, so maximising Gaussian likelihood is minimising squared error. MSE is maximum likelihood under Gaussian noise.

## 4. Softmax, log-sum-exp and numerical stability

A classifier outputs **logits** $z \in \mathbb{R}^C$, any real numbers. Softmax turns them into probabilities:

$$
p_k = \frac{e^{z_k}}{\sum_j e^{z_j}}, \qquad \log p_k = z_k - \log \sum_j e^{z_j}
$$

The term $\log\sum_j e^{z_j}$ is **log-sum-exp**. Computed naively it fails: `np.exp(1000)` is `inf` in float64, and `inf / inf` is `nan`. The fix is to factor out the maximum $m = \max_j z_j$:

$$
\log \sum_j e^{z_j} = m + \log \sum_j e^{z_j - m}
$$

**With numbers:** for $z = [1000, 999]$, take out $m = 1000$. What is left is $[0, -1]$, so the answer is $1000 + \log(e^0 + e^{-1}) = 1000 + \log(1.37) \approx 1000.31$. You never had to compute $e^{1000}$.

Now every exponent is at most 0, the largest term is exactly $e^0 = 1$, and nothing can overflow. Always work in log space and compute `log_softmax` directly. Taking `np.log(softmax(z))` fails the other way: a probability underflows to 0 and its log is `-inf`.

## 5. Cross-entropy is negative log-likelihood

For a batch of $n$ examples with true classes $y_i$, the MLE objective from section 3 with softmax probabilities, sign flipped and averaged, is the **cross-entropy loss**:

$$
L = -\frac{1}{n} \sum_{i=1}^{n} \log p_{i, y_i}
$$

So "minimise cross-entropy" and "maximise likelihood" are the same instruction. The gradient with respect to the logits is the cleanest result in deep learning:

$$
\frac{\partial L}{\partial z_{i,k}} = \frac{1}{n}\left(p_{i,k} - \mathbb{1}[k = y_i]\right)
$$

The symbol $\mathbb{1}[k = y_i]$ is 1 for the correct class and 0 for the others. Such a list, for example $[0, 1, 0]$, is called **one-hot**.

**With numbers:** for one example, the model says $[0.7, 0.2, 0.1]$ and the right answer is class 2, so the target is $[0, 1, 0]$. The gradient is $[0.7, -0.8, 0.1]$. Walking downhill means subtracting it, so the score of the right class goes up and the others go down.

Predicted probabilities minus the one-hot target. Each row sums to zero, and the gradient has the same shape as the logits.

## 6. KL divergence

The **KL divergence** measures the extra surprise from using $q$ when the truth is $p$:

$$
D_{\mathrm{KL}}(p \,\Vert\, q) = \sum_k p_k \log \frac{p_k}{q_k}
$$

**With numbers:** the truth is a fair coin, $p = [0.5, 0.5]$, but you believe $q = [0.9, 0.1]$. Then $D_{\mathrm{KL}} = 0.5 \log\frac{0.5}{0.9} + 0.5 \log\frac{0.5}{0.1} = -0.29 + 0.80 = 0.51$. That is the price of your wrong belief.

It is zero when $p = q$ and positive otherwise. It is **not symmetric**. Terms with $p_k = 0$ contribute 0, but if $q_k = 0$ somewhere that $p_k > 0$ the divergence is infinite: $q$ called something impossible that actually happens. Cross-entropy equals the entropy of $p$ plus this KL term, so with fixed labels, minimising one minimises the other. You'll meet KL again in distillation, in VAEs, and in the PPO and RLHF objectives.

Four practical traps:
1. **Ignoring the base rate.** $P(E \mid H)$ is not $P(H \mid E)$.
2. **Exponentiating raw logits.** Subtract the maximum first, every time.
3. **Log of zero.** `0 * np.log(0)` is `nan` in NumPy, not 0. Mask those terms out.
4. **Forgetting the batch average.** If the loss is a mean, its gradient carries the $1/n$ too.

## Your exercise

Implement six functions in `solution.py`, using **NumPy only**:

1. `bayes_posterior(prior, sensitivity, false_positive_rate)`: $P(H \mid E)$ as a float, returning 0.0 when the evidence has probability zero.
2. `gaussian_mle(x)`: returns `(mu, sigma2)` using the $1/n$ variance.
3. `logsumexp(z, axis=-1)`: stable for values like 1000 and -1000, removing the given axis.
4. `log_softmax(z)`: over the last axis, same shape as `z`, stable.
5. `cross_entropy(logits, labels)`: returns `(loss, dlogits)`, the mean negative log-likelihood and its gradient with respect to the logits.
6. `kl_divergence(p, q)`: in nats, handling zeros as described above.

The tests check your cross-entropy gradient against a numerical one, the same gradient check you built in the gradients lesson.

## Go deeper (optional)
- 3Blue1Brown, *Bayes theorem, the geometry of changing beliefs*
- Chris Olah, *Visual Information Theory*
- Goodfellow, Bengio and Courville, *Deep Learning*, ch. 3 (probability) and section 4.1 (overflow and underflow)
