#!/usr/bin/env bash

set -euo pipefail

# Resolve absolute path to the repository root directory
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAUNCHER_PATH="${REPO_ROOT}/scripts/launch_language_server.sh"

TEMPLATES_DIR="${REPO_ROOT}/editors/templates"
OUTPUT_DIR="${REPO_ROOT}/editors/generated"

if [ ! -f "$LAUNCHER_PATH" ]; then
    echo "Error: Launcher script not found at ${LAUNCHER_PATH}" >&2
    exit 1
fi

if [ ! -d "$TEMPLATES_DIR" ]; then
    echo "Error: Templates directory not found at ${TEMPLATES_DIR}" >&2
    exit 1
fi

# Ensure output directory exists
mkdir -p "$OUTPUT_DIR"

echo "=================================================="
echo " Generating Editor Configurations"
echo "=================================================="
echo "Launcher Path: ${LAUNCHER_PATH}"
echo ""

# Process all .template files in the templates directory
for template in "${TEMPLATES_DIR}"/*.template; do
    # Check if files matching pattern exist
    [ -e "$template" ] || { echo "No template files found in ${TEMPLATES_DIR}"; exit 1; }

    # Extract base filename and remove .template extension
    filename="$(basename "$template")"
    out_file="${filename%.template}"
    out_path="${OUTPUT_DIR}/${out_file}"

    # Replace {{LAUNCHER_PATH}} with absolute path using sed
    # Note: Using '|' as sed delimiter so forward slashes in path don't conflict
    sed "s|{{LAUNCHER_PATH}}|${LAUNCHER_PATH}|g" "$template" > "$out_path"

    echo "[✓] Generated: editors/generated/${out_file}"
done

echo ""
echo "Generation complete! Output saved to editors/generated/"
echo "=================================================="