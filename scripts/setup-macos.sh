#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This setup script is for macOS. Use the README install steps for other platforms." >&2
  exit 1
fi

if [[ "$(uname -m)" != "arm64" ]]; then
  echo "This script expects Apple Silicon (arm64)." >&2
  exit 1
fi

PYTHON_BIN="${CUTSCRIPT_PYTHON:-}"
if [[ -z "$PYTHON_BIN" ]]; then
  for candidate in python3.10 python3.11 python3.12; do
    if command -v "$candidate" >/dev/null 2>&1; then
      PYTHON_BIN="$(command -v "$candidate")"
      break
    fi
  done
fi

if [[ -z "$PYTHON_BIN" ]]; then
  echo "Install a native arm64 Python 3.10, 3.11, or 3.12, then rerun this script." >&2
  echo "Homebrew example: brew install python@3.11" >&2
  exit 1
fi

"$PYTHON_BIN" - <<'PY'
import platform
import sys

if sys.version_info < (3, 10) or sys.version_info >= (3, 13):
    raise SystemExit(f"Python {sys.version_info.major}.{sys.version_info.minor} is not supported; use 3.10-3.12.")
if platform.machine() != "arm64":
    raise SystemExit(f"Python reports {platform.machine()}; use a native arm64 Python.")
PY

"$PYTHON_BIN" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools "wheel<0.46"
python -m pip install -r backend/requirements.txt

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "FFmpeg is required. Install it with: brew install ffmpeg" >&2
  exit 1
fi

npm install
npm --prefix frontend install

echo "CutScript macOS arm64 setup complete."
