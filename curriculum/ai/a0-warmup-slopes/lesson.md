# Warm-up: slopes and derivatives

Training any AI model means asking one question many times: **"if I change this number a little, does the error go up or down?"** The answer is a derivative. You don't need to remember calculus rules to understand it.

## 1. Slope: how fast the output changes

You drive at a steady speed. After 1 hour you are at 60 km, after 3 hours at 180 km.

$$
\text{slope} = \frac{\text{change in output}}{\text{change in input}} = \frac{180 - 60}{3 - 1} = 60 \text{ km per hour}
$$

A straight line has the same slope everywhere. Most functions are curves, so their slope depends on where you stand.

## 2. The derivative is the slope at one point

Take $f(x) = x^2$ and stand at $x = 3$, where $f(3) = 9$. Nudge $x$ a little and watch the output:

| Nudge | New output | Change in output ÷ nudge |
|---|---|---|
| $1$ | $4^2 = 16$ | $7 / 1 = 7$ |
| $0.1$ | $3.1^2 = 9.61$ | $0.61 / 0.1 = 6.1$ |
| $0.01$ | $3.01^2 = 9.0601$ | $0.0601 / 0.01 = 6.01$ |

The smaller the nudge, the closer you get to **6**. That is the derivative of $x^2$ at $x = 3$, written $f'(3) = 6$.

In plain words: near $x = 3$, the output changes about 6 times as much as the input.

> **Notation:** $f'(x)$ and $\frac{df}{dx}$ mean the same thing. Read $\frac{df}{dx}$ as "how much $f$ changes per small change in $x$".

## 3. What the sign tells you

| Derivative | If you increase $x$ a little |
|---|---|
| positive | the output goes **up** |
| negative | the output goes **down** |
| zero | flat: you may be at the bottom (or the top) |

For $x^2$: at $x = 3$ the slope is $6$, at $x = -2$ it is $-4$, and at the bottom, $x = 0$, it is $0$.

## 4. The few rules you need

You can always measure a slope with a nudge. These shortcuts give the exact answer:

| Function | Derivative | Example |
|---|---|---|
| a constant, $5$ | $0$ | it never changes |
| $ax$ | $a$ | $3x \rightarrow 3$ |
| $x^2$ | $2x$ | at $x = 3$: $6$ |
| $f + g$ | $f' + g'$ | $x^2 + 3x \rightarrow 2x + 3$ |

## 5. Chain rule: multiply the effects

Suppose one thing feeds another:

- Raising $x$ by 1 raises $u$ by **3**.
- Raising $u$ by 1 raises $y$ by **2**.

Then raising $x$ by 1 raises $y$ by $3 \times 2 = 6$. That is the whole **chain rule**: along a chain, multiply the slopes.

$$
\frac{dy}{dx} = \frac{dy}{du} \times \frac{du}{dx}
$$

A worked example: $y = (3x + 1)^2$ at $x = 1$. Call the inside $u = 3x + 1 = 4$.

- The outside is $u^2$, with slope $2u = 8$.
- The inside is $3x + 1$, with slope $3$.
- Multiply: $8 \times 3 = 24$.

A neural network is a long chain of simple steps. Training one, with *backpropagation*, is this rule applied many times.

## 6. Many inputs: the gradient

If a function has several inputs, nudge one at a time and keep the others still. Each slope is a **partial derivative**, written with a curly $\partial$.

For $f(a, b) = a^2 + 3b$ at $a = 2, b = 5$:

- Nudge only $a$: $\frac{\partial f}{\partial a} = 2a = 4$
- Nudge only $b$: $\frac{\partial f}{\partial b} = 3$

Put them in a list and you have the **gradient**: $\nabla f = [4, 3]$. It is nothing more than a list of slopes, one per input.

## 7. Walking downhill

You are on a hill in fog and want the bottom. Feel the slope under your feet, take a small step down, repeat. That is **gradient descent**:

$$
x_{\text{new}} = x - \text{learning rate} \times \text{slope}
$$

Why minus? A positive slope means "up is to the right", so you go left. A negative slope means "up is to the left", so you go right. Subtracting handles both.

With $f(x) = x^2$, a start at $x = 3$ and a learning rate of $0.1$:

| Step | $x$ | Slope $2x$ | New $x$ |
|---|---|---|---|
| 1 | $3$ | $6$ | $3 - 0.1 \times 6 = 2.4$ |
| 2 | $2.4$ | $4.8$ | $2.4 - 0.48 = 1.92$ |
| 3 | $1.92$ | $3.84$ | $1.92 - 0.384 = 1.536$ |

It closes in on 0, the bottom. Steps get smaller on their own because the slope gets smaller.

The **learning rate** is the step size. Too small, and it takes forever. Too large, and you jump over the bottom and can end up further away each time.

> **In ML terms:** $x$ is the model's weights, and $f$ is the *loss*, a number that says how wrong the model is. Walking downhill on the loss is training.

## Your exercise

Write three short functions in plain Python:

1. `slope(f, x, h=1e-5)`: measure the slope by nudging both ways: $\dfrac{f(x + h) - f(x - h)}{2h}$. Nudging both ways is more accurate than one way, and the next lesson shows why.
2. `step_downhill(x, slope_at_x, lr)`: take one step of gradient descent.
3. `minimise(f, start, lr=0.1, steps=100)`: repeat the two functions above and return the final `x`.

The last one is a real optimiser. It will find the bottom of functions it has never seen.

## Check yourself

- The slope of $x^2$ at $x = 5$? *(10)*
- The slope is $-4$. Should you increase or decrease $x$ to go downhill? *(Increase.)*
- If $u$ changes 2 times as fast as $x$, and $y$ changes 5 times as fast as $u$, how fast does $y$ change with $x$? *(10 times.)*

## Go deeper (optional)
- 3Blue1Brown, *Essence of Calculus*, ch. 1–2
