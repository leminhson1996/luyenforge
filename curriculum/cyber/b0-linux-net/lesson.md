# Linux & networking, the attacker's view

You already run Linux servers. This lesson looks at the same machine from the other side: someone has a shell as an unprivileged user, and wants to reach files they should not. Seeing how that happens is what lets you shut it down. Everything here runs in a local container with no network out, so it is a safe place to try it.

## 1. "It only listens on localhost" is not access control

Binding a service to `127.0.0.1` keeps it off the network. It does nothing against someone who already has a shell on the box: to them loopback is local. Internal admin panels, debug endpoints, databases with no password "because they're only on localhost", and metadata services all fall to this. The first thing an attacker does after landing is look inward:

```
ss -tlnp        # what is listening, and as which process
ps aux          # what is running, and as whom
```

A service on `127.0.0.1:8080` is a target, not a wall. The real control is authentication and least privilege on the service itself.

## 2. Enumeration beats cleverness

Most escalation is reading, not exploiting. Before reaching for anything, an attacker reads what the box already tells them:

| Look at | Why |
|---|---|
| `/home/*`, your own shell history, `/var/www`, `/srv`, config files | Credentials and notes get left in them constantly |
| `sudo -l` | Commands you can run as root, sometimes without a password |
| World-readable files, group memberships (`id`) | Over-broad permissions |
| Cron jobs, scripts run by root, writable `$PATH` entries | Code root runs that you can influence |
| `find / -perm -4000 -type f 2>/dev/null` | **setuid** binaries, the subject of the next section |

Handover notes and TODO files are gold: they often describe the very shortcut that is the way in.

## 3. setuid: the one bit that gives away the machine

Normally a process runs with your privileges. A file with the **setuid** bit runs with its *owner's* privileges instead, regardless of who starts it. You can see it in the permissions as an `s` where the owner's execute bit would be:

```
-rwsr-xr-x 1 root root ...   # the s: runs as root, whoever launches it
```

setuid-root exists for good reasons (`passwd` has to edit `/etc/shadow`). The danger is a setuid-root program that can be made to do something general, because it does that something *as root*:

- Any tool that can run another command (an editor's shell escape, a pager, `find -exec`, `awk`, `vim`, `nmap --interactive`).
- Any tool that reads or writes an arbitrary file (`cat`, `cp`, `tee`, `dd`).

Give one of those the owner's rights and you have not sped up a backup job; you have handed every user the owner's power. GTFOBins is the public catalogue of which ordinary binaries turn into privilege escalation when they are setuid or runnable via sudo.

**The defender's lesson:** treat `chmod u+s` as a security change, not a convenience. Audit the setuid set (`find / -perm -4000 -type f`) and keep it to the short list a distro ships with. The fix for a job that fails on permissions is a dedicated service account or capabilities, never making a general-purpose tool setuid root.

## Your lab

A single box, `web01`. You have a shell as `hacker`. Root's flag is in `/root/flag.txt`, which you cannot read directly.

1. Enumerate. What is listening, and what does it serve? Read everything you can reach, including the internal service and any notes.
2. Find the misconfiguration the notes hint at.
3. Use it to read the flag, and submit it.

Start the lab, open the terminal, and work in it. When you have the flag, paste it into the flag box. Then write, in your log, the one-line change that would have prevented it.

## Go deeper (optional)
- GTFOBins (gtfobins.github.io): what each binary does when setuid or sudo-allowed
- `linpeas.sh`: the standard local-enumeration script; read its output to see what it checks
- OverTheWire *Bandit* and *Narnia* for more of this by hand
