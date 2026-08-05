#!/usr/bin/env bash
set -euxo pipefail

bash scripts/launch_language_server.sh &
SERVER_PID=$!

cleanup() {
    kill "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT

sleep 2

if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "ERROR: Language server exited during startup."
    exit 1
fi

python tests/test_manage_ymmsl.py

if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "ERROR: Language server exited during testing."
    exit 1
fi
