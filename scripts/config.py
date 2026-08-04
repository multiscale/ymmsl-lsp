from pathlib import Path
import os

PYTHON_VERSION = (3, 14)

REPO_ROOT = Path(__file__).resolve().parent.parent

# Extension
EXTENSION_NAME = "ymmsl-language-support"
SERVER_BINARY_NAME = "ymmsl-language-server"

# Directories
SCRIPTS_DIR = REPO_ROOT / "scripts"
SERVER_SRC_DIR = REPO_ROOT / "server"
SERVER_PYPROJECT_PATH = SERVER_SRC_DIR / "pyproject.toml"

TEMPLATES_DIR = REPO_ROOT / "editors" / "templates"
GENERATED_DIR = REPO_ROOT / "editors" / "generated"

BIN_DIR = REPO_ROOT / "bin"
LICENSES_DIR = REPO_ROOT / "LICENSES"
WHEELHOUSE_DIR = BIN_DIR / "wheelhouse"

# Launcher
LAUNCHER_PATH = SCRIPTS_DIR / "launch_language_server.py"

# User environment
XDG_DATA_HOME = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))

DATA_DIR = XDG_DATA_HOME / EXTENSION_NAME
VENV_DIR = DATA_DIR / "venv"

VENV_BIN = VENV_DIR / "bin"
MANAGED_BINARY = VENV_BIN / SERVER_BINARY_NAME
VENV_PYTHON = VENV_BIN / "python"


# uv
UV_GITHUB_API = "https://api.github.com/repos/astral-sh/uv/releases/latest"
UV_LICENSE_URL = "https://raw.githubusercontent.com/astral-sh/uv/main/LICENSE-MIT"
UV_BINARY_NAME = "uv"
UV_PLATFORM_OS_MAP = {
    "linux": "unknown-linux-gnu",
    "darwin": "apple-darwin",
}
UV_PLATFORM_ARCH_MAP = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "aarch64": "aarch64",
    "arm64": "aarch64",
}
PLATFORMS = [
    "x86_64-unknown-linux-gnu",
    "aarch64-unknown-linux-gnu",
    "x86_64-apple-darwin",
    "aarch64-apple-darwin",
]
