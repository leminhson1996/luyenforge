# Network design you won't regret

Most cloud choices can be changed later. IP ranges mostly can't: once instances, peers and firewall rules depend on them, renumbering is a migration project. This is the part to get right on day one.

## 1. CIDR in one minute

`10.0.0.0/16` means the first 16 bits are fixed and the other $32 - 16 = 16$ are free, giving $2^{16} = 65536$ addresses. Each step up in the prefix halves the range: a `/24` has 256 addresses and a `/25` has 128.

AWS reserves **5 addresses in every subnet**, so a `/24` has 251 you can use and a `/28` has only 11.

## 2. Never overlap

Two networks with overlapping ranges can't be peered or routed to each other in the normal way, because an address would mean two different machines. The classic story: every team accepts the default `10.0.0.0/16`, and a year later two of them need to connect.

Give each VPC its own block from a central plan, and leave gaps. Include the office, the on-premises network and any company you might acquire or connect to.

## 3. Tiers × zones

A common layout has one subnet per tier per Availability Zone:

| | Zone a | Zone b | Zone c |
|---|---|---|---|
| **public**: load balancers, NAT | `10.0.0.0/20` | `10.0.16.0/20` | `10.0.32.0/20` |
| **app** | `10.0.48.0/20` | `10.0.64.0/20` | `10.0.80.0/20` |
| **data** | `10.0.96.0/20` | `10.0.112.0/20` | `10.0.128.0/20` |

That uses 9 of the 16 `/20` blocks in a `/16`, so there is room to grow. Size the app tier generously. With the AWS VPC CNI on Kubernetes, **every pod takes a VPC address**, and running out of them is a well-known way to block a scale-up.

## 4. Public and private are about routes

A subnet has no "public" property in the network itself. The route table decides:

- **Public:** `0.0.0.0/0` goes to an internet gateway.
- **Private:** `0.0.0.0/0` goes to a NAT gateway, so connections can go out but not come in.
- **Isolated:** there is no default route.

When several routes match, the **longest prefix wins**, meaning the most specific one. For `10.1.2.3`, a route for `10.1.0.0/16` beats `10.0.0.0/8`, which beats `0.0.0.0/0`.

## 5. Connecting networks

| Option | Use it when | Watch out for |
|---|---|---|
| VPC peering | a few VPCs need to talk | not transitive: A–B and B–C does not give you A–C |
| Transit gateway | many VPCs, or on-premises too | a charge per attachment and per GB |
| PrivateLink | you expose one service, not a network | works even when ranges overlap |
| Gateway endpoint | reaching S3 or DynamoDB privately | free, and it avoids NAT data charges |

> **Architect's habit:** connect the smallest thing that works. Exposing one service through PrivateLink is easier to secure than joining two networks and then filtering.

## Common traps

1. **One NAT gateway for three zones.** It is a single point of failure and adds cross-zone charges. It can still be the right choice for a dev environment.
2. **Tiny subnets.** A `/28` feels tidy until a load balancer or cluster needs to scale.
3. **Sending S3 traffic through NAT.** You pay per GB for something a free gateway endpoint does.

## Your exercise

Use Python's standard `ipaddress` module.

1. `usable(cidr)`: addresses you can use in an AWS subnet.
2. `find_overlaps(vpcs)`: which pairs of named networks collide.
3. `plan_subnets(vpc, tiers, zones, prefix)`: hand out subnets in order, or raise `ValueError` if they don't fit.
4. `next_hop(routes, ip)`: longest-prefix match.

## Go deeper (optional)
- AWS whitepaper, *Building a Scalable and Secure Multi-VPC AWS Network Infrastructure*
- AWS VPC user guide, the pages on route tables and subnet sizing
