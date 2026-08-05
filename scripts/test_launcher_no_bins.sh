#!/usr/bin/env bash
set -euxo pipefail

rm -rf bin

bash scripts/launch_language_server.sh &
sleep 2

python tests/test_manage_ymmsl.py