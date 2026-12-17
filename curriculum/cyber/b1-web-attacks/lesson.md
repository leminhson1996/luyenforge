# Attack the systems you used to build

You have built login endpoints and search APIs. This track turns that knowledge around: the same features, read as an attacker, are where the holes are. Because you know how the backend is wired, you learn the attacks fast. This lesson is SQL injection, the clearest example of the one bug behind most web vulnerabilities: **data getting treated as code.** The lab is a small shop API running offline in a container.

## 1. The root cause: a string that is really a program

A query built by pasting user input into SQL text stops being one query:

```python
sql = f"SELECT username, role FROM users WHERE username = '{username}' AND password = '{password}'"
```

If `username` is `alice`, the database runs what you meant. If `username` is `' OR '1'='1' --`, the text becomes:

```sql
SELECT username, role FROM users WHERE username = '' OR '1'='1' --' AND password = '...'
```

`OR '1'='1'` is always true, and `--` comments out the rest, including the password check. The input did not fill a field; it rewrote the statement. This is the same class of bug as command injection, XSS and SSRF (next lessons): a boundary between data and code that the code failed to keep.

## 2. Reading the database out through the app

A single bypass is the start. The techniques that matter:

**UNION** appends attacker-chosen rows to a result the app already returns. It needs the same number of columns and compatible types, so an attacker first finds the column count (`ORDER BY 3`, or `UNION SELECT 1,2,...` until the error stops), then selects real data into those columns, including from other tables:

```
' UNION SELECT name, value FROM secrets --
```

**Error-based**: a database error echoed by the app leaks schema and sometimes data. Watch what the endpoint returns when the query breaks.

**Hidden rows**: a `WHERE hidden = 0` filter in the query is not a security boundary. Injection can make the condition always true and return the rows the app meant to hide.

## 3. Why this still happens, and the one real fix

It persists because string-built SQL *works* in a demo and fails only under a crafted input. Input filtering and escaping quotes are not the fix: attackers have decades of bypasses (different quotes, encodings, comment styles).

The fix is **parameterised queries** (prepared statements). The SQL text and the data travel separately, so the driver never parses user input as SQL:

```python
db.execute("SELECT username, role FROM users WHERE username = ? AND password = ?", (username, password))
```

The `?` placeholders are not string formatting. The value of `username` can be `' OR '1'='1' --` and it is compared, literally, as a username that does not exist. Use parameterisation everywhere, use an ORM that does it for you, give the app's database account only the rights it needs, and never echo raw database errors to users. That is defence in depth, but parameterisation is the one that closes the hole.

> **Engineer's note:** you have almost certainly written `?`-style queries already. The lesson is that this is not a style preference; it is the security boundary. One f-string query in a codebase is one too many.

## Your lab

A shop API on `shop:8000`, reachable from the `attacker` box in the lab. It has `POST /login` (form fields `username`, `password`) and `GET /search?q=`. Both build SQL by concatenation. A flag sits in a `secrets` table that no endpoint is meant to return.

1. From the attacker terminal, explore the API with `curl` (hit `/` first for the endpoints).
2. Confirm the injection. Make `/login` let you in without valid credentials, and make the error messages tell you about the query.
3. Use the search endpoint to read the flag out of the `secrets` table. Work out the column count first, then UNION the secret into the results.
4. Submit the flag, then write in your log the exact one-line change that would have stopped you.

## Go deeper (optional)
- PortSwigger Web Security Academy: the SQL injection labs (free, excellent)
- OWASP Top 10: A03 Injection
- `sqlmap`: the standard automation; try the lab by hand first, then see what it does
