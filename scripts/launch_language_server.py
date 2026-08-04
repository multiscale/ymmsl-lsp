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
    SERVER_PYPROJECT_PATH,
    WHEELHOUSE_DIR,
)
from util import get_uv_python_args, get_uv_binary
import tomllib


def exec_process(executable: str | Path) -> None:
    os.execv(str(executable), [str(executable), *sys.argv[1:]])


def get_venv_python(venv_dir: str | Path) -> Path:
    if os.name == "nt":
        return Path(venv_dir) / "Scripts" / "python.exe"
    return Path(venv_dir) / "bin" / "python"


def install_from_wheelhouse(
    uv_bin: str | Path, venv_dir: str | Path, wheelhouse_dir: Path
) -> bool:
    if not wheelhouse_dir.exists():
        print(
            f"[YMMSL Launcher] No bundled wheelhouse found at {wheelhouse_dir}",
            file=sys.stderr,
        )
        return False

    wheel_candidates = sorted(wheelhouse_dir.glob("*.whl"))
    server_wheel = next(
        (wheel for wheel in wheel_candidates if wheel.name.startswith("ymmsl_ls-")),
        None,
    )

    if not server_wheel:
        print(
            f"[YMMSL Launcher] No server wheel found in bundled wheelhouse {wheelhouse_dir}",
            file=sys.stderr,
        )
        return False

    print(
        f"[YMMSL Launcher] Installing from bundled wheelhouse {wheelhouse_dir} with --no-index",
        file=sys.stderr,
    )
    subprocess.run(
        [
            str(uv_bin),
            "-q",
            "pip",
            "install",
            "--python",
            str(venv_dir),
            "--no-index",
            "--find-links",
            str(wheelhouse_dir),
            str(server_wheel),
        ],
        check=True,
    )

    python_bin = get_venv_python(venv_dir)
    result = subprocess.run(
        [
            str(python_bin),
            "-c",
            "import importlib.util; raise SystemExit(0 if importlib.util.find_spec('ymmsl_ls') else 1)",
        ],
        check=False,
    )

    if result.returncode != 0:
        print(
            "[YMMSL Launcher] Bundled wheelhouse installation did not produce a usable server environment",
            file=sys.stderr,
        )
        return False

    print(
        "[YMMSL Launcher] Installed language server from bundled wheelhouse",
        file=sys.stderr,
    )
    return True


def install_from_source(uv_bin: str | Path, venv_dir: str | Path) -> None:
    print(
        "[YMMSL Launcher] Falling back to source-based installation",
        file=sys.stderr,
    )
    subprocess.run(
        [
            str(uv_bin),
            "-q",
            "pip",
            "install",
            "--python",
            str(venv_dir),
            str(SERVER_SRC_DIR),
        ],
        check=True,
    )


def bootstrap() -> None:
    uv_bin = get_uv_binary()

    if not SERVER_SRC_DIR.exists():
        raise FileNotFoundError(f"Server directory not found: {SERVER_SRC_DIR}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if VENV_DIR.exists():
        print(
            f"[YMMSL Launcher] Removing old venv: {VENV_DIR}",
            file=sys.stderr,
        )
        shutil.rmtree(VENV_DIR)

    subprocess.run(
        [str(uv_bin), "-q", "venv", str(VENV_DIR), *get_uv_python_args()],
        check=True,
    )

    if install_from_wheelhouse(uv_bin, VENV_DIR, WHEELHOUSE_DIR):
        return

    install_from_source(uv_bin, VENV_DIR)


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
        print(
            f"[YMMSL Launcher] Starting existing managed server from {MANAGED_BINARY}",
            file=sys.stderr,
        )
        exec_process(MANAGED_BINARY)

    bootstrap()

    if MANAGED_BINARY.exists():
        print(
            f"[YMMSL Launcher] Starting managed server from {MANAGED_BINARY}",
            file=sys.stderr,
        )
        exec_process(MANAGED_BINARY)

    raise RuntimeError(f"Binary missing after installation: {MANAGED_BINARY}")


if __name__ == "__main__":
    main()
