# Classical ML from scratch

Fraud detection, intrusion detection, spam filtering, "will this disk fail this week": most production ML you will meet as a backend engineer is a **binary classifier**. The simplest one that works is logistic regression. It is also a one-neuron neural network, so every idea here (loss, gradient, regularisation, validation, metrics) carries over unchanged to deep learning.

Today you'll build it end to end in NumPy: the model, the loss and its gradient, the training loop, feature scaling, and the metrics that tell you whether it is any good.

## 1. From a score to a probability

A linear model produces a score $z = x^\top w + b$, which can be any real number. This score is called the **logit**. To turn it into a probability, squash it with the sigmoid:

$$
\sigma(z) = \frac{1}{1 + e^{-z}}, \qquad \sigma(0) = 0.5, \qquad \sigma(-z) = 1 - \sigma(z)
$$

The model's prediction is $p = \sigma(z)$, read as "the probability that the label is 1".

> **Engineer's intuition:** the formula is exact on paper and breaks in float64. For $z = -1000$, `np.exp(1000)` overflows to `inf` and NumPy prints a warning. The fix is to only ever exponentiate a negative number. For $z \ge 0$ use $1 / (1 + e^{-z})$. For $z < 0$ use the equivalent form $e^{z} / (1 + e^{z})$. Both cases need only $e^{-|z|}$.

## 2. The loss: binary cross-entropy

In A0 you met maximum likelihood: pick the parameters that make the observed data most probable. The model gives label $y_i \in \{0, 1\}$ the probability $p_i^{y_i} (1 - p_i)^{1 - y_i}$. Take the negative log and average over the data:

$$
L(w, b) = -\frac{1}{n} \sum_{i=1}^{n} \Big[ y_i \log p_i + (1 - y_i) \log (1 - p_i) \Big]
$$

Read it one sample at a time. If $y = 1$ the loss is $-\log p$: zero when $p = 1$, and growing without bound as $p \to 0$. A confident wrong answer is punished much harder than a hesitant one. With $w = 0$ every $p$ is $0.5$ and the loss is $\ln 2 \approx 0.693$. That number is a useful sanity check: a classifier whose loss is above $0.693$ is worse than a coin.

The same float64 problem appears here: when $p$ rounds to exactly 0 or 1, $\log 0$ gives `-inf`. Either clip $p$ into $[\epsilon, 1 - \epsilon]$ before the log, or compute the loss straight from the logit with the identity $-\log \sigma(z) = \log(1 + e^{-z})$, which `np.logaddexp(0, -z)` evaluates safely.

## 3. The gradient

The sigmoid has a convenient derivative, $\sigma'(z) = \sigma(z)(1 - \sigma(z))$. Apply the chain rule to one sample and nearly everything cancels:

$$
\frac{\partial L_i}{\partial z_i} = p_i - y_i
$$

The gradient with respect to the logit is just **prediction minus label**. From there it is the same step as linear regression, because $z = Xw + b$:

$$
\frac{\partial L}{\partial w} = \frac{1}{n} X^\top (p - y), \qquad \frac{\partial L}{\partial b} = \frac{1}{n} \sum_i (p_i - y_i)
$$

Compare this with the MSE gradient from A0, $\tfrac{2}{n} X^\top r$. It has the same shape and the same structure: inputs transposed, times an error vector. The shape check still applies: $X^\top$ is $d \times n$, $(p - y)$ is $n$, and the result is $d$, like $w$.

## 4. L2 regularisation

If the classes can be separated perfectly, the loss keeps falling as the weights grow, so gradient descent pushes $\lVert w \rVert$ towards infinity. Large weights mean the model is extremely confident and extremely sensitive to small input changes. L2 regularisation adds a cost for weight size:

$$
L_{\text{reg}} = L + \frac{\lambda}{2} \lVert w \rVert^2, \qquad \frac{\partial L_{\text{reg}}}{\partial w} = \frac{1}{n} X^\top (p - y) + \lambda w
$$

The $\tfrac{1}{2}$ is there so the gradient is a clean $\lambda w$. Each step now also shrinks every weight a little, which is why deep learning calls the same idea **weight decay**. The bias is not regularised: it only shifts the decision threshold, and penalising it would stop the model matching the base rate of the data.

## 5. Train, validation and overfitting

Loss on the data you trained on tells you how well the model memorised. It does not tell you how it will do on new data. Hold some data back:

- **Training set**: used to compute gradients.
- **Validation set**: never used for gradients. Used to choose $\lambda$, the learning rate and when to stop.

If training loss keeps falling while validation loss rises, the model is **overfitting**: it is fitting noise. More regularisation, more data or a simpler model are the cures. If both losses are high, it is **underfitting**. This is the same discipline as keeping staging separate from production: a test only means something if the system under test has not seen the answers.

## 6. Standardise features

Suppose one feature is "bytes transferred" (millions) and another is "failed logins" (0 to 5). The loss surface is then a long, narrow valley. A learning rate small enough for the big feature is far too slow for the small one. L2 also becomes unfair, because it penalises all weights equally whatever units they are in. Rescale each column:

$$
x' = \frac{x - \mu}{s}
$$

Here $\mu$ and $s$ are that column's mean and standard deviation, **computed on the training set only**. Then apply the same $\mu$ and $s$ to validation and production data. If you compute them on the validation set, or on everything together, information about held-out data leaks into training and your validation score becomes too optimistic. This is called **data leakage**.

## 7. Accuracy lies on imbalanced data

Say 1 transaction in 100 is fraud. A model that always answers "not fraud" is 99% accurate and catches nothing. Accuracy is dominated by the majority class, so count the four outcomes separately:

| | Predicted 1 | Predicted 0 |
|---|---|---|
| **Actually 1** | true positive (TP) | false negative (FN) |
| **Actually 0** | false positive (FP) | true negative (TN) |

$$
\text{precision} = \frac{TP}{TP + FP}, \qquad \text{recall} = \frac{TP}{TP + FN}
$$

**Precision** answers "when the alert fires, how often is it real?". Low precision means alert fatigue. **Recall** answers "of the real attacks, how many did we catch?". Low recall means missed incidents. The two trade off through the decision threshold: predicting 1 when $p > 0.5$ is only a default. Lower the threshold and recall goes up while precision goes down. An intrusion detector usually wants high recall. A system that blocks customer payments automatically needs high precision.

## Common traps

1. **Overflow in the sigmoid.** `1 / (1 + np.exp(-z))` warns for large negative $z$. Branch on the sign of $z$.
2. **$\log 0$ in the loss.** One confidently wrong sample turns the whole loss into `inf` or `nan`.
3. **Regularising the bias**, or forgetting the $\tfrac{1}{2}$, so the loss and gradient no longer match. A numerical gradient check catches both.
4. **Leaking statistics.** Fit the scaler on the training set only. Also guard against a constant column, whose standard deviation is 0.
5. **Zero division in metrics.** If the model predicts no positives, $TP + FP = 0$. Decide what precision means in that case and document it.

## Your exercise

Implement five functions in `solution.py`, using **NumPy only**:

1. `sigmoid(z)`: element-wise, any shape, no overflow warnings for $|z|$ up to 1000.
2. `bce_loss_and_grad(X, y, w, b, l2=0.0)`: returns `(loss, dw, db)` with the L2 term on `w` only. The loss must stay finite when the model is confidently wrong.
3. `fit_logistic(X, y, lr, steps, l2)`: gradient descent from zeros. Returns `(w, b, losses)`, where `losses[i]` is the loss **before** step `i`.
4. `standardize(X_train, X_other)`: fit the mean and standard deviation on `X_train` only, apply them to both, and handle a constant column.
5. `precision_recall(y_true, y_pred)`: returns `(precision, recall)`, with 0.0 for the zero-division cases.

The tests check your gradient against a numerical one, exactly as in A0.

## Go deeper (optional)
- Andrew Ng, *Machine Learning* (Coursera), the logistic regression and regularisation weeks
- *An Introduction to Statistical Learning*, ch. 4 (classification) and ch. 5 (resampling)
- Google's *Machine Learning Crash Course*, the sections on classification metrics and thresholds
