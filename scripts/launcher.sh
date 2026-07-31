#!/usr/bin/env bash
set -euo pipefail

# --- CONFIGURATION ---
SERVER_BINARY_NAME="ymmsl-language-server"
EXTENSION_NAME="ymmsl-language-support"

# Resolve absolute paths relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXTENSION_ROOT="$(dirname "${SCRIPT_DIR}")"
SERVER_SRC_DIR="${EXTENSION_ROOT}/server"

# Isolated User Data Directory for the managed virtualenv
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/${EXTENSION_NAME}"
VENV_DIR="${DATA_DIR}/venv"
MANAGED_BINARY="${VENV_DIR}/bin/${SERVER_BINARY_NAME}"



# ==============================================================================
# LAYER 1: MANUAL OVERRIDE (Power Users)
# Check explicit environment variable first, then standard system PATH
# ==============================================================================
if [[ -n "${YMMSL_LSP_PATH:-}" ]] && [[ -x "${YMMSL_LSP_PATH}" ]]; then
    exec "${YMMSL_LSP_PATH}" "$@"
fi

if command -v "${SERVER_BINARY_NAME}" >/dev/null 2>&1; then
    SYSTEM_BIN=$(command -v "${SERVER_BINARY_NAME}")
    # Ensure system binary isn't pointing back to our own managed venv
    if [[ "${SYSTEM_BIN}" != "${MANAGED_BINARY}"* ]]; then
        exec "${SYSTEM_BIN}" "$@"
    fi
fi

# ==============================================================================
# LAYER 2: MANAGED LOCAL ENVIRONMENT
# If already installed, run instantly without checking uv
# ==============================================================================
if [[ -x "${MANAGED_BINARY}" ]]; then
    exec "${MANAGED_BINARY}" "$@"
fi

# ==============================================================================
# LAYER 3: LOCAL BOOTSTRAP
# Uses bundled uv binary to create venv and install dependencies from PyPI
# ==============================================================================


# 1. Detect Host OS
OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
case "$OS" in
    linux*)   PLATFORM_OS="unknown-linux-gnu" ;;
    darwin*)  PLATFORM_OS="apple-darwin" ;;
    *)
        echo "[YMMSL Launcher] Error: Unsupported OS '$OS'." >&2
        echo "Please set YMMSL_LSP_PATH or install '${SERVER_BINARY_NAME}' manually." >&2
        exit 1
        ;;
esac

# 2. Detect CPU Architecture
ARCH="$(uname -m)"
case "$ARCH" in
    x86_64)         PLATFORM_ARCH="x86_64" ;;
    arm64|aarch64)  PLATFORM_ARCH="aarch64" ;;
    *)
        echo "[YMMSL Launcher] Error: Unsupported CPU architecture '$ARCH'." >&2
        echo "Please set YMMSL_LSP_PATH or install '${SERVER_BINARY_NAME}' manually." >&2
        exit 1
        ;;
esac


# 3. Locate the correct bundled `uv` binary
UV_BIN="${EXTENSION_ROOT}/bin/uv-${PLATFORM_ARCH}-${PLATFORM_OS}/uv"


if [[ ! -x "${UV_BIN}" ]]; then
    echo "[YMMSL Launcher] Error: Bundled uv executable not found at ${UV_BIN}" >&2
    exit 1
fi

if [[ ! -d "${SERVER_SRC_DIR}" ]]; then
    echo "[YMMSL Launcher] Error: Python server source directory not found at ${SERVER_SRC_DIR}" >&2
    exit 1
fi

# 4. Create venv & install the Python server package along with PyPI dependencies

mkdir -p "${DATA_DIR}"

# Clean up partial or broken virtual environments before building
if [[ -d "${VENV_DIR}" ]]; then
    echo "[YMMSL Launcher] Cleaning up existing/incomplete venv at: ${VENV_DIR}" >&2
    rm -rf "${VENV_DIR}"
fi


"${UV_BIN}" -q venv "${VENV_DIR}"

"${UV_BIN}" -q pip install --python "${VENV_DIR}" "${SERVER_SRC_DIR}"

# 5. Launch the newly installed binary
if [[ -x "${MANAGED_BINARY}" ]]; then
    exec "${MANAGED_BINARY}" "$@"
else
    echo "[YMMSL Launcher] Error: Installation completed, but binary not found at ${MANAGED_BINARY}" >&2
    exit 1
fi