#!/usr/bin/env bash
set -euo pipefail

# Script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXTENSION_ROOT="$(dirname "${SCRIPT_DIR}")"
BIN_DIR="${EXTENSION_ROOT}/bin"
LICENSES_DIR="${EXTENSION_ROOT}/LICENSES"

# Fetch latest release tag from GitHub API
echo "Fetching latest uv release tag..."
LATEST_TAG=$(curl -s https://api.github.com/repos/astral-sh/uv/releases/latest | grep '"tag_name":' | sed -E 's/.*"([^"]+)".*/\1/')

echo "Latest version: ${LATEST_TAG}"
BASE_URL="https://github.com/astral-sh/uv/releases/download/${LATEST_TAG}"

# Target platforms to include
PLATFORMS=(
    "x86_64-unknown-linux-gnu"
    "aarch64-unknown-linux-gnu"
    "x86_64-apple-darwin"
    "aarch64-apple-darwin"
)

# Clean and recreate bin directory
rm -rf "${BIN_DIR}"
mkdir -p "${BIN_DIR}"

for PLATFORM in "${PLATFORMS[@]}"; do
    echo "Downloading ${PLATFORM}..."
    TEMP_TAR="/tmp/uv-${PLATFORM}.tar.gz"
    
    curl -L "${BASE_URL}/uv-${PLATFORM}.tar.gz" -o "${TEMP_TAR}"
    tar -xzf "${TEMP_TAR}" -C "${BIN_DIR}/"
    rm -f "${TEMP_TAR}"
    
    # Ensure execution permissions
    chmod +x "${BIN_DIR}/uv-${PLATFORM}/uv"
done

# Fetch License for Legal Compliance
mkdir -p "${LICENSES_DIR}"
curl -sL https://raw.githubusercontent.com/astral-sh/uv/main/LICENSE-MIT -o "${LICENSES_DIR}/LICENSE-uv.txt"

echo "Done! Updated uv binaries to ${LATEST_TAG} inside ${BIN_DIR}/"