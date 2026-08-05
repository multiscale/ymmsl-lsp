#!/usr/bin/env bash
set -euxo pipefail

export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y \
    build-essential \
    patchelf \
    python3-dev

pip install --upgrade pip
pip install "Nuitka==4.1.3"
pip install -e server/

mkdir -p artifacts/linux-x64

python -m nuitka \
    --onefile \
    --output-dir=artifacts/linux-x64 \
    --output-filename=ymmsl-lsp \
    server/ymmsl_ls/main.py

test -x artifacts/linux-x64/ymmsl-lsp

ls -lah artifacts/linux-x64