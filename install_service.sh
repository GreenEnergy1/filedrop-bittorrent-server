#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
OS="$(uname -s)"
if [[ "$OS" != "Linux" && "$OS" != "Darwin" ]]; then
  echo "This installer supports Linux and macOS. On Windows, run install_service.bat."
  exit 1
fi
PYTHON=python3
command -v "$PYTHON" >/dev/null 2>&1 || { echo "Python 3.10+ is required."; exit 1; }
[[ -d venv ]] || "$PYTHON" -m venv venv
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt
if [[ ! -f settings.json ]]; then venv/bin/python setup.py; fi
venv/bin/python service.py install
echo "FileDrop service installed. Open http://localhost:1080 (or your configured port)."
