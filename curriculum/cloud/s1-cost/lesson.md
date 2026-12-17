# Model the bill before you build

A design without a cost estimate is half a design. You don't need precision. You need to know which two or three lines will dominate the bill, and what makes them grow.

## 1. Three kinds of cost

| Kind | Examples | Grows with |
|---|---|---|
| **Provisioned** | instances, database nodes, NAT hours | time, even when idle |
| **Per use** | function calls, queue requests | traffic |
| **Data movement** | internet egress, cross-zone traffic, NAT processing | bytes, and often a surprise |

Engineers estimate the first kind well and forget the third. A chatty service that crosses zones or pulls large files from S3 through a NAT gateway can spend more on moving data than on computing with it.

## 2. Unit cost is the number that matters

"The bill went up 40%" may be good news if traffic doubled. Divide by something the business cares about:

$$
\text{cost per million requests} = \frac{\text{monthly cost}}{\text{requests in millions}}
$$

A flat or falling unit cost means the design scales. A rising one means something in it doesn't. This number also feeds straight into gross margin, in the unit economics lesson.

## 3. Commit to the floor, not the average

A commitment gives a discount in exchange for paying whether you use it or not. If a share $s$ of your usage is covered at a discount $d$, the blended bill is

$$
\text{on-demand cost} \times (1 - s \times d)
$$

Covering 70% of usage with a 30% discount saves 21% overall. Cover the **always-on baseline** and leave peaks on demand or on Spot. **Right-size first**, or you lock in the waste for a year.

## 4. Serverless or servers?

Per-use pricing wins when traffic is low or spiky, because idle time is free. Always-on wins when traffic is high and steady. The break-even point is where the two cost the same:

$$
\text{break-even requests (millions)} = \frac{\text{monthly server cost}}{\text{serverless price per million}}
$$

Include people in the comparison. A few hundred dollars saved each month doesn't pay for a cluster that someone has to look after.

## 5. Where to look first

1. **Idle and oversized resources.** Non-production environments that run all night are the easiest win.
2. **NAT to S3 or DynamoDB.** Gateway endpoints are free.
3. **Cross-zone chatter.** Keep traffic within a zone where your availability target allows it.
4. **Storage nobody reads.** Lifecycle rules, old snapshots and logs kept forever.
5. **Then** commitments.

> **Architect's habit:** put the estimate and its assumptions in the design document. When the bill disagrees, you'll know which assumption was wrong.

## Your exercise

Build the cost model on the right. Each cell is checked against the visible inputs and against hidden ones, so write formulas, not numbers. When it passes, look at the result: how much of the total is NAT, and how much would one free endpoint save?

## Go deeper (optional)
- AWS Well-Architected Framework, the Cost Optimization pillar
- FinOps Foundation, the *FinOps Framework*
