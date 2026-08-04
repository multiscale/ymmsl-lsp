import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import requests

from config import (
    BIN_DIR,
    LICENSES_DIR,
    PLATFORMS,
    SERVER_SRC_DIR,
    UV_GITHUB_API,
    UV_LICENSE_URL,
    WHEELHOUSE_DIR,
    PYTHON_VERSION,
)


def build_wheelhouse(wheelhouse_dir: Path) -> None:
    print(f"Building bundled language server wheels into {wheelhouse_dir}...")
    shutil.rmtree(wheelhouse_dir, ignore_errors=True)
    wheelhouse_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--wheel-dir",
            str(wheelhouse_dir),
            str(SERVER_SRC_DIR),
        ],
        check=True,
    )

    print(f"Bundled wheelhouse ready at {wheelhouse_dir}")


def main() -> None:
    if not sys.version_info.minor == PYTHON_VERSION[1]:
        raise Exception(
            f"This script MUST be ran with python {PYTHON_VERSION}, not {sys.version_info}\n"
            "The version is hard locked to ensure that uv binaries and wheels are compatible"
        )
    print("Fetching latest uv release tag...")

    release = requests.get(
        UV_GITHUB_API,
        timeout=30,
    ).json()

    latest_tag = release["tag_name"]

    print(f"Latest version: {latest_tag}")

    base_url = f"https://github.com/astral-sh/uv/releases/download/" f"{latest_tag}"

    shutil.rmtree(BIN_DIR, ignore_errors=True)
    BIN_DIR.mkdir(parents=True, exist_ok=True)

    for platform_name in PLATFORMS:
        print(f"Downloading {platform_name}...")

        url = f"{base_url}/uv-{platform_name}.tar.gz"

        with tempfile.NamedTemporaryFile(suffix=".tar.gz") as archive:
            response = requests.get(url, timeout=120)
            response.raise_for_status()

            archive.write(response.content)
            archive.flush()

            with tarfile.open(archive.name) as tar:
                tar.extractall(BIN_DIR)

    build_wheelhouse(WHEELHOUSE_DIR)

    LICENSES_DIR.mkdir(parents=True, exist_ok=True)

    license_text = requests.get(
        UV_LICENSE_URL,
        timeout=30,
    ).text

    (LICENSES_DIR / "LICENSE-uv.txt").write_text(license_text)

    print(f"Done! Updated uv binaries to " f"{latest_tag} inside {BIN_DIR}")


if __name__ == "__main__":
    main()
