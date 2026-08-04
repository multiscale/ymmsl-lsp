#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys
from pathlib import Path
import json
from config import (
    DATA_DIR,
    MANAGED_BINARY,
    SERVER_BINARY_NAME,
    SERVER_SRC_DIR,
    VENV_DIR,
    SERVER_PYPROJECT_PATH
)
from util import get_uv_binary
import tomllib


def exec_process(executable: str | Path) -> None:
    os.execv(str(executable), [str(executable), *sys.argv[1:]])


def bootstrap() -> None:
    uv_bin = get_uv_binary()

    if not SERVER_SRC_DIR.exists():
        raise FileNotFoundError(f"Server directory not found: {SERVER_SRC_DIR}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if VENV_DIR.exists():
        print(
            f"[YMMSL Launcher[1:_os] Removing old venv: {VENV_DIR}",
            file=sys.stderr,
        )
        shutil.rmtree(VENV_DIR)

    subprocess.run(
        [str(uv_bin), "-q", "venv", str(VENV_DIR)],
        check=True,
    )

    subprocess.run(
        [
            str(uv_bin),
            "-q",
            "pip",
            "install",
            "--python",
            str(VENV_DIR),
            str(SERVER_SRC_DIR),
        ],
        check=True,
    )


def get_source_server_version() -> str:
    data = tomllib.loads(SERVER_PYPROJECT_PATH.read_text(encoding="utf-8"))
    return data["project"]["version"]






def main() -> None:
    override = os.environ.get("YMMSL_LSP_PATH")

    if override and os.access(override, os.X_OK):
        exec_process(override)

    system_bin = shutil.which(SERVER_BINARY_NAME)

    if system_bin and Path(system_bin).resolve() != MANAGED_BINARY.resolve():
        exec_process(system_bin)

    if MANAGED_BINARY.exists():
        exec_process(MANAGED_BINARY)
    else:
        bootstrap()

    if MANAGED_BINARY.exists():
        exec_process(MANAGED_BINARY)

    raise RuntimeError(f"Binary missing after installation: {MANAGED_BINARY}")


if __name__ == "__main__":
    main()
