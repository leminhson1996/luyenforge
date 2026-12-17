# Cloud privilege escalation: SSRF to instance credentials

This is the attack that turns one web bug into control of a cloud account, and it is the one your background makes you fastest at. You know how a cloud instance gets its permissions. Here you chain a server-side request forgery (SSRF) in an app to the instance metadata service, steal the instance role's credentials, and use them to read a bucket you were never granted. The whole "cloud" runs offline in containers.

## 1. SSRF: make the server fetch for you

Any feature where the server fetches a URL you supply (link previews, webhooks, PDF/image fetchers, "import from URL") is a candidate. The bug is trusting the destination:

```python
url = request.args.get("url")
upstream = requests.get(url)   # whatever URL you give it, fetched from inside the network
```

From the outside you cannot reach the instance metadata service, internal admin panels or `storage:9000`. The server can. SSRF lets you borrow the server's network position: it fetches internal URLs and hands you the response. The dangerous targets are the ones that trust the network instead of authenticating.

## 2. The instance metadata service (IMDS)

A cloud instance reads its own configuration, and crucially its role credentials, from a link-local address, `169.254.169.254`, reachable only from on the instance. The credential path on the classic (v1) service:

```
/latest/meta-data/iam/security-credentials/            -> the role name
/latest/meta-data/iam/security-credentials/<role-name> -> AccessKeyId, SecretAccessKey, Token
```

IMDSv1 answers any request from the instance with no proof of intent. So an SSRF that can hit `169.254.169.254` reads out short-lived credentials for whatever role the instance carries. This exact chain was the core of the 2019 Capital One breach.

**The defence is IMDSv2**, which requires a `PUT` to get a session token first, then that token on each read. An SSRF that can only make the app issue a plain `GET` cannot do the `PUT` handshake, so it cannot reach the credentials. Enforce IMDSv2 (`HttpTokens: required`), set the hop limit to 1, and give the instance role only the permissions it actually needs. Defence in depth: validate and pin SSRF destinations, and block link-local and private ranges on outbound fetches.

## 3. Using stolen instance credentials

Credentials in hand, you are now that role. Cloud storage and APIs accept the session token and give you whatever the role is allowed. If the role can read a secrets bucket, so can you, from the attacker box:

```
# the storage API here trusts the role's session token in a header
curl -s -H "X-Amz-Security-Token: <token>" http://storage:9000/
curl -s -H "X-Amz-Security-Token: <token>" http://storage:9000/prod-secrets/flag.txt
```

The lesson that ties back to your IAM work (the previous skill): the blast radius of this chain is exactly the instance role's permissions. An over-broad role turns one SSRF into account-wide compromise. A tight role turns it into almost nothing. Least privilege is what decides how bad the day is.

## Your lab

Four boxes on isolated networks: a `web` link-preview app with an SSRF bug (`web:8000`), an `imds` service at `169.254.169.254` that only `web` can reach, a `storage` API (`storage:9000`), and your `attacker` box. The flag is in the `prod-secrets` bucket, which needs the instance role's token.

1. From the attacker box, explore the preview app (`curl http://web:8000/`). Confirm the SSRF: make it fetch a URL you choose.
2. Point the SSRF at the metadata service and walk the credentials path until you have the role's session token.
3. Use the token against `storage:9000` to list the buckets and read the flag from `prod-secrets`.
4. Submit the flag. In your log, name the two configuration changes that would each have broken this chain.

## Go deeper (optional)
- The 2019 Capital One breach write-ups: this is the chain, in production
- AWS docs: "Use IMDSv2" and the instance metadata options
- flAWS.cloud and CloudGoat: more cloud-attack scenarios by hand
