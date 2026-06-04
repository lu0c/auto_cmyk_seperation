#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

BACKEND_BIN="$BACKEND_DIR/venv/bin/uvicorn"

if [[ ! -x "$BACKEND_BIN" ]]; then
    echo "Backend venv not found: $BACKEND_BIN" >&2
    exit 1
fi

cleanup() {
    local exit_code=$?
    if [[ -n "${BACKEND_PID:-}" ]]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    if [[ -n "${FRONTEND_PID:-}" ]]; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
    wait 2>/dev/null || true
    exit "$exit_code"
}

trap cleanup EXIT INT TERM

(
    cd "$BACKEND_DIR"
    exec "$BACKEND_BIN" main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

(
    cd "$FRONTEND_DIR"
    exec npm run dev -- --host 127.0.0.1 --port 3000
) &
FRONTEND_PID=$!

echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:3000"
echo "Press Ctrl+C to stop both."

while true; do
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        wait "$BACKEND_PID" || true
        exit 1
    fi

    if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
        wait "$FRONTEND_PID" || true
        exit 1
    fi

    sleep 1
done
