#!/usr/bin/env bash
set -euxo pipefail

mkdir -p bin/linux-x64
cp artifacts/linux-x64/ymmsl-lsp bin/linux-x64/ymmsl-lsp
chmod +x bin/linux-x64/ymmsl-lsp

test -x bin/linux-x64/ymmsl-lsp

npm ci --no-audit --no-fund
npm run compile

VERSION="${VERSION:-$(node -p "require('./package.json').version")}"
npx vsce package "$VERSION" --out "ymmsl-language-support-${VERSION}.vsix"
