#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "${PYTHONPATH:-}" ]]; then
  export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"
else
  export PYTHONPATH="$SCRIPT_DIR"
fi

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Python 3 is required to run this wrapper." >&2
  exit 1
fi

UV_BIN="$(
"$PYTHON_BIN" - <<'PY'
import os
import sys

sys.path.insert(0, os.environ["PYTHONPATH"])

from util import get_uv_binary

print(get_uv_binary())
PY
)"

VENV_DIR="$(
"$PYTHON_BIN" - <<'PY'
import os
import sys

sys.path.insert(0, os.environ["PYTHONPATH"])

from config import VENV_DIR

print(VENV_DIR)
PY
)"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  "$UV_BIN" -q venv "$VENV_DIR"
fi

"$UV_BIN" -q pip install --python "$VENV_DIR/bin/python" packaging
"$UV_BIN" -q pip install --python "$VENV_DIR/bin/python" requests

if [[ $# -eq 0 ]]; then
  echo "Usage: $0 <python-script> [args...]" >&2
  exit 2
fi

exec "$VENV_DIR/bin/python3.14" "$@"