#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

"$SCRIPT_DIR/run_with_uv.sh" \
    "$SCRIPT_DIR/info.py" \
    "${ARGS[@]}" \
    "${FORCE_ARGS[@]}"
