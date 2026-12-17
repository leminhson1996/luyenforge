#!/usr/bin/env bash
# Builds the two Docker images LuyenForge uses. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
docker build -q -t forge-runner:1 -f runner.Dockerfile . 
docker build -q -t forge-lab:1 -f lab.Dockerfile .
echo "images ready: forge-runner:1 forge-lab:1"
