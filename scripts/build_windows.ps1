$ErrorActionPreference = "Stop"

pip install --upgrade pip
pip install nuitka==1.8.0
pip install -r server/requirements.txt

New-Item -ItemType Directory -Force -Path artifacts\win32-x64

python -m nuitka `
    --onefile `
    --output-dir=artifacts\win32-x64 `
    --output-filename=ymmsl-lsp.exe `
    server\main.py