#!/usr/bin/env bash
set -euxo pipefail

mkdir -p bin/linux-x64
cp artifacts/linux-x64/ymmsl-lsp bin/linux-x64/ymmsl-lsp
chmod +x bin/linux-x64/ymmsl-lsp

test -x bin/linux-x64/ymmsl-lsp

python3 tests/test_lsp_startup.py scripts/launch_language_server.sh 