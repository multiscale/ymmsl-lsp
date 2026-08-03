import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
WRAPPER = SCRIPTS_DIR / "manage_ymmsl.sh"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import config


def run_manage_ymmsl(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(WRAPPER), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def get_installed_version() -> str:
    python_bin = config.VENV_DIR / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )

    result = subprocess.run(
        [
            str(python_bin),
            "-c",
            "import importlib.metadata as m; print(m.version('ymmsl'))",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise AssertionError(result.stderr or result.stdout)

    return result.stdout.strip()


def main() -> None:
    downgrade_without_force = run_manage_ymmsl("0.16")
    assert downgrade_without_force.returncode != 0
    assert (
        "WARNING" in downgrade_without_force.stderr
        or "To force" in downgrade_without_force.stderr
    ), downgrade_without_force.stderr

    downgrade_with_force = run_manage_ymmsl("0.16", "--force")
    assert downgrade_with_force.returncode == 0, downgrade_with_force.stderr
    r = get_installed_version()
    assert r.startswith("0.16"), r

    project_version = run_manage_ymmsl("pyproject")
    assert project_version.returncode == 0, project_version.stderr
    r = get_installed_version()
    assert r == "0.17.0", r

    downgrade_again = run_manage_ymmsl("0.16", "--force")
    assert downgrade_again.returncode == 0, downgrade_again.stderr
    r = get_installed_version()
    assert r == "0.17.0", r

    latest = run_manage_ymmsl("latest")
    assert latest.returncode == 0, latest.stderr
    assert get_installed_version()


if __name__ == "__main__":
    main()
