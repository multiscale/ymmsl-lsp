import platform
from pathlib import Path

from config import (
    BIN_DIR,
    UV_BINARY_NAME,
    UV_PLATFORM_ARCH_MAP,
    UV_PLATFORM_OS_MAP,
)


def get_uv_binary() -> Path:
    system = platform.system().lower()
    machine = platform.machine().lower()

    try:
        platform_os = UV_PLATFORM_OS_MAP[system]
    except KeyError as exc:
        raise RuntimeError(f"Unsupported OS: {system}") from exc

    try:
        platform_arch = UV_PLATFORM_ARCH_MAP[machine]
    except KeyError as exc:
        raise RuntimeError(f"Unsupported architecture: {machine}") from exc

    uv_bin = BIN_DIR / f"uv-{platform_arch}-{platform_os}" / UV_BINARY_NAME
    if not uv_bin.exists():
        raise FileNotFoundError(f"Bundled uv executable not found: {uv_bin}")

    return uv_bin
