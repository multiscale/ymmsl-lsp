#!/usr/bin/env bash
set -euxo pipefail

mkdir -p bin/linux-x64
cp artifacts/linux-x64/ymmsl-lsp bin/linux-x64/ymmsl-lsp
chmod +x bin/linux-x64/ymmsl-lsp

test -x bin/linux-x64/ymmsl-lsp

npm ci --no-audit --no-fund
npm run compile

npx vsce package
