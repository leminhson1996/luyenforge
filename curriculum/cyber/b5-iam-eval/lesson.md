# Think like the IAM policy engine

You've written IAM policies for years. Today you switch sides. An attacker who lands in your AWS account, through a leaked key, an SSRF to the metadata service or a compromised CI job, asks one question:

> **"With the permissions I have, how do I get the permissions I want?"**

To answer it you have to evaluate policies exactly the way AWS does, and then recognise the permissions that are *admin in disguise*. You'll build both today: a small policy evaluator and a privilege-escalation scanner. It's a simplified version of what tools like Pacu and PMapper do.

## 1. How AWS decides (identity-policy core)

For each request (principal, action, resource), AWS gathers every applicable statement and applies three rules **in this order**:

1. **Default: implicit deny.** With no matching statement, the request is denied.
2. **An explicit `Deny` always wins.** One matching Deny beats any number of Allows, in any policy, in any order.
3. **Otherwise, any matching `Allow` allows.**

```
            any statement matches with Effect=Deny?  ── yes ──▶  ExplicitDeny
                          │ no
            any statement matches with Effect=Allow? ── yes ──▶  Allow
                          │ no
                          ▼
                     ImplicitDeny
```

The difference between the two denies matters to an attacker. An *implicit* deny can be fixed by gaining one more Allow. An *explicit* deny cannot, unless you can remove the Deny itself.

(The real engine also considers SCPs, permission boundaries, session policies, resource policies and `Condition` blocks. Those are layers around the same core, and you'll meet them in the next lab.)

## 2. Statement matching: the details people get wrong

A statement matches when **both** its `Action` and its `Resource` match.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:Get*", "s3:List*"], "Resource": "arn:aws:s3:::data/*" },
    { "Effect": "Deny",  "Action": "s3:*", "Resource": "arn:aws:s3:::data/secret/*" }
  ]
}
```

| Rule | Detail |
|---|---|
| Shapes vary | `Statement` can be one object or a list. `Action` and `Resource` can each be a string or a list. |
| Wildcards | `*` matches any run of characters (including none). `?` matches exactly one character. Nothing else is special. |
| Actions are **case-insensitive** | `S3:getobject` matches `s3:GetObject`. |
| Resources (ARNs) are **case-sensitive** | `arn:aws:s3:::Data/x` does not match `arn:aws:s3:::data/*`. |
| Whole-string match | `s3:Get` does **not** match `s3:GetObject`. Only a wildcard widens a pattern. |
| Bucket ≠ objects | `arn:aws:s3:::data/*` matches objects in the bucket, not the bucket ARN `arn:aws:s3:::data` itself. This is the classic cause of "ListBucket is denied but GetObject works". |

> **Implementation trap:** Python's `fnmatch` looks like the right tool, but it treats `[abc]` as a character class and AWS doesn't. If you translate to a regex yourself, remember to escape everything except `*` and `?`. A `.` in a pattern must only match a literal dot.

## 3. Permissions that are admin in disguise

Some permissions don't look dangerous, but each one lets a principal **grant itself more permissions**. This is the catalogue you'll scan for. It's a subset of the well-known list published by Rhino Security Labs.

| Path | Required permissions | Why it escalates |
|---|---|---|
| `CreatePolicyVersion` | `iam:CreatePolicyVersion` | Write a new version of a policy attached to you, with `"Action": "*"`, and set it as default. |
| `SetDefaultPolicyVersion` | `iam:SetDefaultPolicyVersion` | Roll back to an older, more permissive version. |
| `AttachUserPolicy` | `iam:AttachUserPolicy` | Attach `AdministratorAccess` to yourself. |
| `PutUserPolicy` | `iam:PutUserPolicy` | Write an inline admin policy onto yourself. |
| `AddUserToGroup` | `iam:AddUserToGroup` | Join the admins group. |
| `CreateAccessKey` | `iam:CreateAccessKey` | Mint keys for a more privileged user. |
| `UpdateLoginProfile` | `iam:UpdateLoginProfile` | Reset another user's console password. |
| `PassRole+Lambda` | `iam:PassRole`, `lambda:CreateFunction`, `lambda:InvokeFunction` | Create a function that runs as a powerful role, and invoke it. |
| `PassRole+EC2` | `iam:PassRole`, `ec2:RunInstances` | Launch an instance with a powerful instance profile and read its credentials. |
| `UpdateAssumeRolePolicy` | `iam:UpdateAssumeRolePolicy`, `sts:AssumeRole` | Rewrite a role's trust policy to trust you, then assume it. |

Look at the multi-permission paths. `iam:PassRole` alone is harmless and so is `lambda:CreateFunction` alone. **Together they are admin.** Reviewing permissions one line at a time misses this. Attackers think in combinations, and your scanner has to as well.

## Your exercise

In `solution.py`, implement:

1. `action_matches(pattern, action)` and `resource_matches(pattern, resource)`: wildcard matching with the right case rules.
2. `is_allowed(policies, action, resource)` returns `"Allow"`, `"ExplicitDeny"` or `"ImplicitDeny"`.
3. `find_privesc_paths(policies)` returns the set of path names from `PRIVESC_PATHS` where **every** required `(action, probe_resource)` pair evaluates to `"Allow"`.

`PRIVESC_PATHS` is provided. Each action comes with a *probe resource*, a representative ARN to test against. (A real scanner enumerates the account's actual resources. We use probes to keep the exercise self-contained.) Ignore `Condition`, `NotAction` and `NotResource` for now.

**Then use it on something real:** when the tests pass, export one of your own non-production IAM policies and run it through your scanner in a scratch file. Did it find anything?

## Go deeper (optional)
- AWS docs: "Policy evaluation logic"
- Rhino Security Labs: "AWS IAM Privilege Escalation – Methods and Mitigation"
- Tools to read later: PMapper (graph-based privesc analysis), Pacu (`iam__privesc_scan`), CloudGoat (vulnerable-by-design AWS lab)
