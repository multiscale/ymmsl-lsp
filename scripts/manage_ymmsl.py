#!/usr/bin/env python3
"""Manage the ymmsl dependency inside the managed uv virtual environment."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version

from config import MANAGED_BINARY, SERVER_PYPROJECT_PATH, VENV_DIR
from util import get_uv_binary

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11 fallback
    tomllib = None


def parse_pyproject_spec(pyproject_path: Path | None = None) -> str:
    pyproject_path = pyproject_path or SERVER_PYPROJECT_PATH
    if not pyproject_path.exists():
        raise FileNotFoundError(f"Pyproject not found: {pyproject_path}")

    text = pyproject_path.read_text(encoding="utf-8")

    if tomllib is not None:
        try:
            data = tomllib.loads(text)
            dependencies = data.get("project", {}).get("dependencies", [])

            for dependency in dependencies:
                if dependency.startswith("ymmsl"):
                    return dependency
        except (TypeError, ValueError):
            pass

    return "ymmsl"


def resolve_install_spec(
    mode: str,
    custom_spec: str | None = None,
    pyproject_path: Path | None = None,
) -> str:
    if mode == "latest":
        return "ymmsl"

    if mode == "pyproject":
        return parse_pyproject_spec(pyproject_path)

    if mode == "custom":
        if not custom_spec or not custom_spec.strip():
            raise ValueError("A custom install spec is required")
        return custom_spec.strip()

    raise ValueError(f"Unsupported mode: {mode}")


def ensure_venv(
    uv_bin: Path,
    venv_dir: Path,
    dry_run: bool,
) -> None:
    if venv_dir.exists():
        print(f"Using existing managed environment: {venv_dir}")
    else:
        if dry_run:
            print(f"Would create managed environment: {venv_dir}")
            return

        subprocess.run(
            [str(uv_bin), "-q", "venv", str(venv_dir)],
            check=True,
        )

    if dry_run:
        return

    subprocess.run(
        [
            str(uv_bin),
            "-q",
            "pip",
            "install",
            "--python",
            str(venv_dir),
            "packaging",
        ],
        check=True,
    )


def warn_if_unsupported(
    install_spec: str,
    force: bool,
) -> None:
    if not install_spec.startswith("ymmsl=="):
        return

    server_spec = parse_pyproject_spec()

    try:
        server_req = Requirement(server_spec)
        requested_version = Version(install_spec.removeprefix("ymmsl=="))
    except Exception:
        return

    if requested_version in server_req.specifier:
        return

    print(
        "\nWARNING: Requested YMMSL version is outside the "
        "supported range of the language server.\n",
        file=sys.stderr,
    )

    print(
        f"  Requested : {install_spec}\n" f"  Supported : {server_spec}\n",
        file=sys.stderr,
    )

    print(
        "This install may appear to do nothing because the "
        "language server package dependency constraints can "
        "cause the resolver to keep a supported version of "
        "YMMSL.\n",
        file=sys.stderr,
    )

    if not force:
        cmd = " ".join(sys.argv[1:])
        print(
            "To force installation anyway, rerun with:\n\n" f"--force\n",
            file=sys.stderr,
        )
        raise SystemExit(1)

    print(
        "Continuing because --force was specified.\n",
        file=sys.stderr,
    )


def install_ymmsl(
    uv_bin: Path,
    venv_dir: Path,
    install_spec: str,
    dry_run: bool = False,
    force: bool = False,
) -> None:
    ensure_venv(uv_bin, venv_dir, dry_run)

    command = [
        str(uv_bin),
        "-q",
        "pip",
        "install",
        "--python",
        str(venv_dir),
        "--upgrade",
        install_spec,
    ]

    if force:
        command.insert(-1, "--reinstall")

    # print("Running:", " ".join(str(part) for part in command))

    if dry_run:
        return

    subprocess.run(command, check=True)

    if MANAGED_BINARY.exists():
        # print(f"Managed binary is available at: {MANAGED_BINARY}")
        pass
    else:
        print(
            "The managed binary was not created yet; "
            "you may need to reinstall the server package.",
            file=sys.stderr,
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage the ymmsl package in the managed uv virtual environment"
    )

    parser.add_argument(
        "target",
        nargs="?",
        help=(
            "'latest', 'pyproject', or a custom install spec "
            "such as 'ymmsl==1.2.3' or './path/to/repo'"
        ),
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Allow installation of YMMSL versions outside the "
            "language server's supported dependency range"
        ),
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the uv command without executing it",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.target is None:
        mode = "latest"
        custom_spec = None
    else:
        target = args.target.strip()

        if target in {"latest", "pyproject"}:
            mode = target
            custom_spec = None
        else:
            version_parts = target.split(".")

            if version_parts and all(part.isdigit() for part in version_parts):
                target = f"ymmsl=={target}"

            mode = "custom"
            custom_spec = target

    try:
        install_spec = resolve_install_spec(mode, custom_spec)
    except ValueError as exc:
        parser.error(str(exc))

    warn_if_unsupported(
        install_spec=install_spec,
        force=args.force,
    )

    uv_bin = get_uv_binary()

    install_ymmsl(
        uv_bin=uv_bin,
        venv_dir=VENV_DIR,
        install_spec=install_spec,
        dry_run=args.dry_run,
        force=args.force,
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
