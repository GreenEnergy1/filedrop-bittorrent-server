#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x venv/bin/python ]]; then
  echo "The project virtual environment is missing. Run: python3 service.py uninstall"
  exit 1
fi
venv/bin/python service.py uninstall
