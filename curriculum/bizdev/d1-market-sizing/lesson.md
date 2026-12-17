# Market sizing: build the number, don't guess it

Every plan, pitch and strategy rests on one question: how big is this, really? "It's a huge market" is not an answer anyone funds. A credible market size is **built from a chain of assumptions you can defend**, each one a number someone can challenge. You think in systems; a market model is a system whose inputs are beliefs about customers and price.

The point is not a precise figure. It is to know which assumption the whole thing hangs on, so you can go and test that one.

## 1. TAM, SAM, SOM

Three nested circles, from the whole world down to what you can realistically win:

| Term | Meaning | Question it answers |
|---|---|---|
| **TAM** total addressable market | Everyone who has the problem, if you could serve them all | Is this worth doing at all? |
| **SAM** serviceable addressable market | The slice your product and reach can actually serve (segment, geography, channel) | Who can we actually sell to? |
| **SOM** serviceable obtainable market | The share you can win in a few years given competition and capacity | What is a real target? |

A common mistake is pitching TAM as if it were revenue. TAM is the ceiling of the room, not money on the table. SOM is the number your plan has to hit.

## 2. Two ways to size, and why you do both

**Top-down** starts from a big published figure and narrows it with percentages: "the security market is \$X, cloud security is Y% of it, our segment is Z% of that." Fast, but every analyst report hides its own assumptions, and multiplying percentages drifts far from reality.

**Bottom-up** builds from units you can defend:

$$
\text{market} = (\text{number of customers}) \times (\text{annual price per customer})
$$

For a segment: count the companies that fit your ideal customer profile, estimate what each would pay per year, multiply. Bottom-up is more work and far more credible, because every input is a number you can go and check.

Do both. When top-down and bottom-up land near each other, you have some confidence. When they diverge by 10x, one of your assumptions is wrong, and finding which is the whole value of the exercise.

## 3. The assumptions are the real output

Write the model so each assumption is explicit and separate: number of target companies, adoption rate, price, expansion over time. Then ask of each: *how sure am I, and what happens to the answer if I am wrong by 2x?* The input that swings the result the most is the one to validate first, with real customer conversations, not more spreadsheet. That is the bridge to the discovery and outreach skills: the model tells you which question to go ask.

> **Engineer's intuition:** this is sensitivity analysis. A market model with ten inputs usually has one or two that dominate the output. Find them, and you know where the risk is.

## 4. A worked frame

Selling an AI-security tool to mid-sized companies in a region:

- Target companies in the region that fit the profile: **12,000** (bottom-up count, from a business registry).
- Fraction with the budget and the problem today: **15%** → 1,800 realistic buyers (SAM in customers).
- Annual contract value: **\$20,000**.
- SAM in revenue: 1,800 × \$20,000 = **\$36M**.
- Share you can win in three years against incumbents: **8%** → SOM ≈ **\$2.9M** of annual recurring revenue.

Now the useful question: which of those four numbers are you least sure of, and how would you check it this week?

## Your exercise

You will build this model in the grid. Each input cell is given; you write the formula cells. The grader checks your formulas on the shown inputs **and** on hidden alternative inputs, so a formula that hard-codes a number instead of referencing the cells will fail. Cells to compute:

- `sam_customers` = target companies with the budget and problem
- `sam_revenue` = SAM in annual revenue
- `som_revenue` = obtainable annual revenue
- `customers_needed` = customers implied by `som_revenue` at the given price
- `tam_multiple` = how many times bigger TAM revenue is than your SOM (a sanity check on ambition)

Afterwards, in your log: which single input would you go validate first, and how?

## Go deeper (optional)
- "How to size a market" talks from Y Combinator and First Round
- The distinction between a market-sizing model and a financial forecast: this is the former
