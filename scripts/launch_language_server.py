#!/usr/bin/env python3
"""
Lightweight launcher for the packaged native YMMSL LSP server.

Lookup order:

1. --server-path
2. YMMSL_LSP_PATH
3. Bundled platform-specific executable

The selected executable replaces this process via os.execv().
"""

from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path

from config import BIN_DIR, SERVER_BINARY_NAME, SERVER_PATH_ENV_VAR


def parse_args() -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "--server-path",
        default="",
        help="Optional path to a custom YMMSL LSP executable.",
    )

    return parser.parse_known_args()


def is_executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def exec_process(executable: Path, args: list[str]) -> None:
    try:
        os.execv(str(executable), [str(executable), *args])
    except OSError as exc:
        print(
            f"ERROR: Failed to launch '{executable}': {exc}",
            file=sys.stderr,
        )
        raise SystemExit(1)


def current_platform_dir() -> str | None:
    system = platform.system().lower()
    machine = platform.machine().lower()

    if system == "windows":
        platform_name = "win32"
    elif system == "linux":
        platform_name = "linux"
    elif system == "darwin":
        platform_name = "darwin"
    else:
        return None

    if machine in {"x86_64", "amd64"}:
        arch = "x64"
    elif machine in {"aarch64", "arm64"}:
        arch = "arm64"
    else:
        return None

    return f"{platform_name}-{arch}"


def bundled_binary_name() -> str:
    if platform.system().lower() == "windows":
        return f"{SERVER_BINARY_NAME}.exe"
    return SERVER_BINARY_NAME


def find_bundled_binary() -> Path | None:
    platform_dir = current_platform_dir()
    if platform_dir is None:
        return None

    candidate = BIN_DIR / platform_dir / bundled_binary_name()

    return candidate if is_executable(candidate) else None


def main() -> int:
    args, forwarded_args = parse_args()

    if args.server_path:
        custom = Path(args.server_path)
        if is_executable(custom):
            exec_process(custom, forwarded_args)

        print(
            f"WARNING: Configured server path is not executable: {custom}",
            file=sys.stderr,
        )

    override = os.environ.get(SERVER_PATH_ENV_VAR)
    if override:
        override_path = Path(override)

        if is_executable(override_path):
            exec_process(override_path, forwarded_args)

        print(
            f"WARNING: {SERVER_PATH_ENV_VAR} is set but not executable: {override_path}",
            file=sys.stderr,
        )

    bundled = find_bundled_binary()
    if bundled:
        exec_process(bundled, forwarded_args)

    print(
        "ERROR: No compatible YMMSL LSP server executable found.\n"
        "Either:\n"
        "  - install a release containing bundled binaries, or\n"
        "  - provide --server-path, or\n"
        f"  - set {SERVER_PATH_ENV_VAR}.\n",
        file=sys.stderr,
    )

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
