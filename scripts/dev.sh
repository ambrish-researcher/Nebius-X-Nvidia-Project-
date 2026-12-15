#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .runtime
if [[ ! -x .venv/bin/python ]]; then
  echo "ARISE backend environment is missing. Run ./scripts/setup.sh first." >&2
  exit 1
fi
if [[ ! -d node_modules ]]; then
  echo "Frontend dependencies are missing. Run npm ci first." >&2
  exit 1
fi
export NEXT_TELEMETRY_DISABLED=1
.venv/bin/python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 &
backend_pid=$!
trap 'kill "$backend_pid" 2>/dev/null || true' EXIT INT TERM
npm run dev
