# Run the architecture conversation

The gap between a strong cloud engineer and a solution architect is mostly this conversation. The customer describes a solution ("we want Kubernetes, multi-region"). Your job is to find the problem, put numbers on it, and recommend the simplest design that solves it.

## 1. Ask before you draw

The first box on the whiteboard anchors everyone. Cover these first:

| Area | Ask | Why it changes the design |
|---|---|---|
| **Outcome** | What happens for the business if this works? By when? | reveals the real deadline and priority |
| **Load** | Users, requests per second, peak versus normal? | provisioned or per-use, scaling |
| **Availability** | What does an hour of downtime cost? | zones, regions, and the budget for them |
| **Data** | How much can be lost? Where may it live? | RPO, region, encryption |
| **Constraints** | Contracts, compliance, existing systems? | rules out options early |
| **Team** | Who runs this at 3 a.m.? What do they know? | managed or self-run |
| **Money** | What does it cost now? What is the ceiling? | everything |

The team question is the one most often skipped. A design the team can't operate is a bad design, however elegant it is.

## 2. Turn adjectives into numbers

| They say | You ask | You write down |
|---|---|---|
| "It can never go down" | "What did the last outage cost?" | 99.9%, RTO 1 hour |
| "It must be real time" | "What breaks if it takes 5 seconds?" | p95 under 2 seconds |
| "It needs to scale massively" | "What was your biggest day?" | 400 rps peak, 10x in two years |

Then read it back: "So 99.9% with an hour to recover is acceptable. Did I get that right?" You now have a requirement someone has agreed to.

## 3. Offer options, then recommend

Bring two or three options with their trade-offs, and say which one **you** would choose and why. One option looks like a sales pitch. Four with no recommendation hands your job back to the customer.

> "Option A is one region with three zones, about 4k a month, and meets your target. Option B adds a second region for about 9k, and covers a regional outage. I recommend A now, with backups copied to a second region. Moving to B makes sense if an hour of downtime starts to cost more than about 50k."

Note the last sentence. Say **what would change your mind**, and the decision stays useful when the facts change.

## 4. Write down the decision

An **architecture decision record** (ADR) is one page: context, decision, options rejected, consequences. In a year someone will ask "why on earth did they do it like this?", and the answer will be there.

## 5. Push back politely

When a request doesn't fit, ask for the need behind it: "Multi-region is possible. Which failure are you most worried about?" Often a smaller answer covers it, and sometimes you learn there is a contract that really does require it.

## Your practice

Open the simulator and run a 45-minute workshop with Daniel Okafor, CTO of a logistics company who has already decided on the solution. Find out what he actually needs before you recommend anything.

## Go deeper (optional)
- Gregor Hohpe, *The Software Architect Elevator*
- Michael Nygard, *Documenting Architecture Decisions*
