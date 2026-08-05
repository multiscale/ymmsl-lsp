#!/usr/bin/env bash
set -euxo pipefail

mkdir -p vscode/bin/linux-x64
mkdir -p vscode/bin/win32-x64

cp artifacts/linux-x64/ymmsl-lsp \
   vscode/bin/linux-x64/ymmsl-lsp

cp artifacts/win32-x64/ymmsl-lsp.exe \
   vscode/bin/win32-x64/ymmsl-lsp.exe

cd vscode

npm ci --no-audit --no-fund
npm run compile

npx vsce package
