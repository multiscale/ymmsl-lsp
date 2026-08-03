#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

FORCE_ARGS=()

ARGS=()
for arg in "$@"; do
    if [[ "$arg" == "--force" ]]; then
        FORCE_ARGS+=(--force)
    else
        ARGS+=("$arg")
    fi
done

"$SCRIPT_DIR/run_with_uv.sh" \
    "$SCRIPT_DIR/manage_ymmsl.py" \
    "${ARGS[@]}" \
    "${FORCE_ARGS[@]}"