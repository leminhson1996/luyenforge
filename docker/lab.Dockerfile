# Base image for every hands-on lab container (targets and the attacker box).
# Labs run on internal-only Docker networks: nothing here can reach the internet.
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      curl netcat-openbsd iproute2 iputils-ping procps less nano sqlite3 jq findutils dnsutils \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir flask requests \
 && useradd --create-home --shell /bin/bash --uid 1000 hacker
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TERM=xterm-256color
