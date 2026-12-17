#!/bin/bash
# Builds the scenario inside the container, then idles. Runs as root.
set -e
umask 077
printf '%s\n' "$FORGE_FLAG" > /root/flag.txt
unset FORGE_FLAG

# the misconfiguration: someone made find setuid root "for the backup job"
chmod u+s /usr/bin/find

# an internal notes service that only listens on loopback
useradd --create-home --shell /bin/bash svc 2>/dev/null || true
mkdir -p /srv/notes
cp /lab/notes/* /srv/notes/
chown -R svc:svc /srv/notes
chmod -R a+rX /srv/notes
su svc -c 'cd /srv/notes && nohup python3 -m http.server 8080 --bind 127.0.0.1 >/dev/null 2>&1 &'

cat > /etc/motd <<'MOTD'

  web01 · internal application server
  You are logged in as an unprivileged user. Find a way to read /root/flag.txt.

MOTD
echo 'cat /etc/motd' >> /home/hacker/.bashrc
exec sleep infinity
