#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys
from pathlib import Path

from config import (
    DATA_DIR,
    MANAGED_BINARY,
    SERVER_BINARY_NAME,
    SERVER_SRC_DIR,
    VENV_DIR,
    SERVER_PYPROJECT_PATH,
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


def get_installed_server_version() -> str | None:
    if not MANAGED_BINARY.exists():
        return None

    python_bin = VENV_DIR / "bin" / "python"

    if not python_bin.exists():
        return None

    try:
        result = subprocess.run(
            [
                str(python_bin),
                "-c",
                (
                    "from importlib.metadata import version;"
                    "print(version('ymmsl-language-server'))"
                ),
            ],
            capture_output=True,
            text=True,
            check=True,
        )

        return result.stdout.strip()

    except Exception:
        return None


def managed_install_is_stale() -> bool:
    installed_version = get_installed_server_version()

    if installed_version is None:
        return True

    source_version = get_source_server_version()

    if installed_version != source_version:
        print(
            f"[YMMSL Launcher] Installed server version "
            f"{installed_version} does not match source version "
            f"{source_version}. Reinstalling...",
            file=sys.stderr,
        )
        return True

    return False


def main() -> None:
    override = os.environ.get("YMMSL_LSP_PATH")

    if override and os.access(override, os.X_OK):
        exec_process(override)

    system_bin = shutil.which(SERVER_BINARY_NAME)

    if system_bin and Path(system_bin).resolve() != MANAGED_BINARY.resolve():
        exec_process(system_bin)

    if MANAGED_BINARY.exists():
        if managed_install_is_stale():
            bootstrap()
        else:
            exec_process(MANAGED_BINARY)

    else:
        bootstrap()

    if MANAGED_BINARY.exists():
        exec_process(MANAGED_BINARY)

    raise RuntimeError(f"Binary missing after installation: {MANAGED_BINARY}")


if __name__ == "__main__":
    main()
