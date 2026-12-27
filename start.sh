#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/.venv/bin:$PATH"
env_args=()
if [[ -f .env ]]; then env_args=(--env-file .env); fi
uvicorn main:app "${env_args[@]}" --app-dir backend-ai --host 127.0.0.1 --port 8100 &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
npm --prefix frontend-dashboard start -- --hostname "${HOST:-127.0.0.1}"
