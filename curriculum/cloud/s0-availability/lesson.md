# Availability is arithmetic

You have run systems in the cloud. The architect's job adds one step: **before** anything is built, show with numbers that the design can meet the target, and what meeting it costs.

## 1. Turn nines into minutes

Nobody can picture 99.95%. Everybody can picture 22 minutes.

$$
\text{downtime} = (1 - A) \times \text{period}
$$

| Availability | Downtime per 30 days |
|---|---|
| 99% | 432 min (7.2 h) |
| 99.9% | 43.2 min |
| 99.95% | 21.6 min |
| 99.99% | 4.3 min |
| 99.999% | 26 s |

At 99.99%, one slow human response uses up the whole month. From there on, recovery has to be automatic.

## 2. In series: availabilities multiply

If a request needs the load balancer **and** the app **and** the database, all three must be up:

$$
A = A_1 \times A_2 \times \dots \times A_n
$$

Three parts at 99.9% give $0.999^3 \approx 99.7\%$, or about 130 minutes of downtime a month instead of 43. Every hard dependency lowers the ceiling. A service can't be more available than something it can't work without.

## 3. In parallel: failures multiply

With $n$ independent copies, where any one is enough, the layer is down only if all of them are:

$$
A = 1 - (1 - A_1)^n
$$

Two copies at 99% give $1 - 0.01^2 = 99.99\%$.

The catch is the word **independent**. Two instances in one Availability Zone share its power and network. Two zones share a region, a deployment pipeline and probably the same bug. The formula gives an upper limit, and correlated failure is why real systems fall short of it.

> **Architect's habit:** for every redundant pair, ask "what single event takes out both?" A bad deployment or config change is usually the answer, so staged rollouts often buy more availability than another replica.

## 4. Remove the dependency instead

Redundancy is not the only tool. You can also take a part out of the request path:

- **Queue it.** Accept the order, then charge the card asynchronously.
- **Cache it.** Serve slightly old data when the source is down.
- **Degrade.** Hide recommendations rather than fail the page.

Each one turns a hard dependency into a soft one, so it leaves the multiplication.

## 5. RTO and RPO

Availability covers small failures. For disasters, agree on two numbers with the business:

- **RTO** (recovery time objective): how long can it be down?
- **RPO** (recovery point objective): how much recent data can be lost, measured in time?

The four standard disaster recovery strategies trade cost against those two numbers:

| Strategy | What runs in the second region | Typical RTO | Typical RPO | Cost |
|---|---|---|---|---|
| Backup and restore | nothing, only backups | hours | hours | lowest |
| Pilot light | data is replicated, compute is off | tens of minutes | minutes | low |
| Warm standby | a small working copy | minutes | seconds to minutes | medium |
| Active-active | full capacity, taking traffic | near zero | near zero | highest |

Choose the **cheapest one that meets both numbers**. Multi-region by default is a common and expensive mistake. Also remember that replication is not backup: it copies a bad `DELETE` just as faithfully.

## Common traps

1. **Quoting the provider's SLA as your availability.** An SLA is a refund policy, and it covers one service, not your stack.
2. **Counting copies that can't carry the load.** If two instances each run at 70%, losing one overloads the other. You have no redundancy.
3. **An RPO nobody tested.** A backup you have never restored is a hope.

## Your exercise

1. `downtime_minutes(availability, days=30)`
2. `in_series(parts)`: every part is required.
3. `in_parallel(a, n)`: any one of `n` copies is enough.
4. `stack_availability(layers)`: layers are `(availability, copies)` pairs, all required.
5. `cheapest_dr(options, rto, rpo)`: the name of the cheapest strategy that meets both limits, or `None`.

## Go deeper (optional)
- AWS Well-Architected Framework, the Reliability pillar
- AWS whitepaper, *Disaster Recovery of Workloads on AWS*
- Google, *Site Reliability Engineering*, the chapters on SLOs and embracing risk
