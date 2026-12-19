#!/usr/bin/env bash
# Starts LuyenForge: API on 127.0.0.1:8710 and the web UI on http://127.0.0.1:3710
set -euo pipefail
cd "$(dirname "$0")"

API_PORT="${FORGE_API_PORT:-8710}"
WEB_PORT="${FORGE_WEB_PORT:-3710}"
# the backend accepts changes and terminal connections only from the page it serves
export FORGE_WEB_ORIGINS="${FORGE_WEB_ORIGINS:-http://127.0.0.1:$WEB_PORT,http://localhost:$WEB_PORT}"

[ -d backend/.venv ] || (cd backend && uv sync)
[ -d frontend/node_modules ] || (cd frontend && npm install)

# Build the sandbox and lab Docker images if Docker is up and they are missing.
# Without them the code runner falls back to a local process and labs are disabled.
if docker image inspect forge-runner:1 >/dev/null 2>&1; then :; else
  if docker info >/dev/null 2>&1; then
    echo "Building Docker images for the sandbox and labs…"
    ./docker/build.sh || echo "Image build failed; the code runner will use local mode and labs stay off."
  else
    echo "Docker is not running: the code runner will use local mode and labs are disabled."
    echo "Start Docker Desktop and run ./docker/build.sh to enable the sandbox and labs."
  fi
fi

(cd backend && exec uv run uvicorn forge.main:app --host 127.0.0.1 --port "$API_PORT" --reload) &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true' EXIT

echo "LuyenForge → http://127.0.0.1:$WEB_PORT"
cd frontend
FORGE_API="http://127.0.0.1:$API_PORT" npx next dev --hostname 127.0.0.1 --port "$WEB_PORT"
