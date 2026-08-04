import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import launch_language_server


def test_install_from_wheelhouse_uses_local_wheels(tmp_path, monkeypatch):
    wheelhouse = tmp_path / "wheelhouse"
    wheelhouse.mkdir()
    (wheelhouse / "ymmsl_ls-0.0.2-py3-none-any.whl").write_text(
        "dummy", encoding="utf-8"
    )

    venv_dir = tmp_path / "venv"
    venv_dir.mkdir()

    calls = []

    def fake_run(cmd, *args, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(launch_language_server.subprocess, "run", fake_run)

    installed = launch_language_server.install_from_wheelhouse(
        uv_bin=Path("/tmp/uv"),
        venv_dir=venv_dir,
        wheelhouse_dir=wheelhouse,
    )

    assert installed is True
    assert any("--no-index" in cmd for cmd in calls)
    assert any(str(wheelhouse) in cmd for cmd in calls)
    assert any(str(venv_dir) in cmd for cmd in calls)
