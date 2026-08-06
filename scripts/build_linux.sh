#!/usr/bin/env bash
set -euxo pipefail

echo "=== OS ==="
cat /etc/os-release

echo "=== Install build dependencies ==="
dnf install -y epel-release

dnf install -y \
    python3.11 \
    python3.11-devel \
    python3.11-pip \
    gcc \
    gcc-c++ \
    make \
    patchelf \
    findutils \
    binutils

echo "=== Verify versions ==="
python3.11 --version
ldd --version

echo "=== Use Python 3.11 ==="
export PYTHON=python3.11

$PYTHON -m pip install --upgrade pip
$PYTHON -m pip install "Nuitka==4.1.3"
$PYTHON -m pip install -e server/

mkdir -p artifacts/linux-x64

echo "=== Build ==="
$PYTHON -m nuitka \
    --onefile \
    --output-dir=artifacts/linux-x64 \
    --output-filename=ymmsl-lsp \
    server/run_lsp.py

echo "=== Verify artifact ==="
test -x artifacts/linux-x64/ymmsl-lsp
ls -lah artifacts/linux-x64

echo "=== Check glibc requirements ==="
objdump -T artifacts/linux-x64/ymmsl-lsp \
    | grep GLIBC_ \
    | sort -Vu || true