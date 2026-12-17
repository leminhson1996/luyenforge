# Unit economics: model the business like a system

You already know how to reason about a system from its per-request numbers: latency, cost per call, error rate. **Unit economics is the same idea applied to a business.** Ignore the totals and ask: *for one customer, how much does it cost to get them, and how much do they give back?*

If that single-customer equation doesn't work, growth makes the company die faster. If it does work, growth is mostly a financing problem. Every investor, acquirer and good head of sales runs this calculation in their head within the first five minutes.

## 1. The four numbers

| Metric | Formula | Meaning |
|---|---|---|
| **CAC** (customer acquisition cost) | sales & marketing spend ÷ new customers won | What one new customer costs you |
| **ARPU** (average revenue per user) | revenue ÷ customers, per month | What one customer pays you monthly |
| **Gross margin** | (revenue − cost of goods sold) ÷ revenue | The share of revenue left after the direct cost of serving them (hosting, support, payment fees) |
| **Churn** | customers lost in a month ÷ customers at the start of it | How fast the bucket leaks |

Always write gross margin and churn as **fractions** (0.8, 0.02). Mixing "80" and "0.8" is the most common spreadsheet bug in startup finance, so your code today will refuse the wrong unit.

## 2. Lifetime value (LTV)

If a fraction $c$ of customers leaves every month, the average customer stays $1/c$ months. This is the mean of a geometric distribution, the same maths as "expected retries until success".

$$
\text{LTV} = \frac{\text{ARPU} \times \text{gross margin}}{\text{monthly churn}}
$$

Example: \$100 a month, 80% margin, 2% churn gives $100 \times 0.8 / 0.02 = 4{,}000$ dollars.

Use gross margin, not revenue. Revenue you immediately pay out to AWS isn't value. This matters a lot for AI products, where inference costs can push gross margin down to 30–50% compared with about 80% for classic SaaS.

## 3. The two ratios that decide everything

**LTV : CAC** tells you whether the customer is worth more than they cost.

$$
\text{ratio} = \frac{\text{LTV}}{\text{CAC}}
$$

**CAC payback** tells you how many months it takes to earn the acquisition cost back.

$$
\text{payback} = \frac{\text{CAC}}{\text{ARPU} \times \text{gross margin}}
$$

Rules of thumb for subscription businesses:

| Verdict | Condition | Read as |
|---|---|---|
| **healthy** | ratio ≥ 3 **and** payback ≤ 12 months | Spend more on growth |
| **unprofitable** | ratio < 1 | Each new customer destroys value; stop and fix |
| **watch** | everything else | It works on paper but is fragile or cash-hungry |

Why both? The ratio measures *value* and payback measures *cash*. A ratio of 5 with a 30-month payback means you run out of money long before the value arrives. A startup that looks great on LTV:CAC can still die of cash flow.

## 4. Churn is the lever

Because churn is in the denominator, LTV is very sensitive to it:

| Monthly churn | Average lifetime | LTV (\$100 ARPU, 80% margin) |
|---|---|---|
| 5% | 20 months | \$1,600 |
| 2% | 50 months | \$4,000 |
| 1% | 100 months | \$8,000 |

Halving churn doubles LTV, and it usually costs less than doubling sales. You can also run the formula backwards: *given my CAC, what is the highest churn I can survive?*

$$
\text{max churn} = \frac{\text{ARPU} \times \text{gross margin}}{\text{target ratio} \times \text{CAC}}
$$

## 5. Cohorts: the truth behind the average

The LTV formula assumes churn is constant forever. In reality it isn't, so operators track **cohorts**: take the customers who joined in one month and follow their revenue over time.

With constant churn $c$, a cohort of $N$ customers pays $N \cdot \text{ARPU}$ in month 1, $N(1-c)\cdot\text{ARPU}$ in month 2, and so on. This is a geometric series whose sum converges to $N \cdot \text{ARPU} / c$, which is exactly the formula above. Your code will confirm that.

## 6. How these numbers lie (know this for every pitch you hear)

- **Blended CAC.** Dividing total spend by *all* new customers, including free organic ones, hides how expensive the paid channel really is.
- **Missing costs.** A CAC that leaves out sales salaries, tools or free-trial infrastructure.
- **Revenue-based LTV.** Leaving out the gross-margin term inflates LTV.
- **Young churn data.** Three good months extrapolated into a 100-month lifetime.
- **Averages hiding segments.** Enterprise customers at 0.5% churn and small customers at 8% are two different businesses.

## Your exercise

Implement the model in `solution.py` (plain Python):

1. `cac`, `ltv`, `payback_months`, `ltv_to_cac`: the formulas, with input validation.
2. `evaluate(...)` returns a dict with all four numbers and a `verdict`.
3. `cohort_revenue(...)`: month-by-month revenue of one cohort.
4. `max_churn_for_ratio(...)`: the formula from section 4.

**Then use it on something real:** pick a product you've built or worked on, estimate its four numbers and run `evaluate`. Write the verdict in today's log, including which number you trust least.

## Go deeper (optional)
- David Skok, *SaaS Metrics 2.0* (forEntrepreneurs.com)
- a16z, *16 Startup Metrics*
- Y Combinator Startup School: "Unit economics" and "Pricing" talks
