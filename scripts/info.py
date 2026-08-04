from util import get_uv_binary
from config import DATA_DIR, MANAGED_BINARY, VENV_PYTHON
from pathlib import Path
import subprocess
import json

if __name__ == "__main__":
    try:
        binary = get_uv_binary()

    except Exception as e:
        binary = e

    print("Installation dir:", DATA_DIR)
    print("uv binary for installation and running of LSP server:", str(binary))
    print("LSP server launcher:", MANAGED_BINARY)
    if isinstance(binary, Path):
        command = [str(binary), "pip", "show", "ymmsl", "--python", str(VENV_PYTHON)]
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
        lines = result.stdout.splitlines()

        if len(lines) > 2 and lines[1].startswith("Version:"):
            text = lines[1]
        else:
            text = result.stderr
        print("Ymmsl", text)

