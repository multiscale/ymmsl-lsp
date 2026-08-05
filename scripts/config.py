from pathlib import Path
import os


REPO_ROOT = Path(__file__).resolve().parent.parent

# Name of the native server binary produced by CI (Nuitka).
SERVER_BINARY_NAME = "ymmsl-lsp"
SERVER_PATH_ENV_VAR = "YMMSL_LSP_PATH"

TEMPLATES_DIR = REPO_ROOT / "editors" / "templates"
GENERATED_DIR = REPO_ROOT / "editors" / "generated"

BIN_DIR = REPO_ROOT / "bin"
LICENSES_DIR = REPO_ROOT / "LICENSES"

# Launcher
LAUNCHER_PATH = REPO_ROOT / "scripts" / "launch_language_server.sh"

