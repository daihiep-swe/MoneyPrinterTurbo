#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

VENV_DIR="${VENV_DIR:-.venv}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8080}"

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment: $VENV_DIR"
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

if ! python -m pip --version >/dev/null 2>&1; then
  echo "pip not found in $VENV_DIR, bootstrapping pip..."
  python -m ensurepip --upgrade || {
    echo "ensurepip failed, recreating virtual environment: $VENV_DIR"
    deactivate || true
    rm -rf "$VENV_DIR"
    "$PYTHON_BIN" -m venv "$VENV_DIR"
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    python -m ensurepip --upgrade
  }
fi

python -m pip install --upgrade pip

if [ -f requirements.txt ]; then
  python -m pip install -r requirements.txt
fi

if python -c "import playwright" >/dev/null 2>&1; then
  PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-}"
  if [ -z "$PLAYWRIGHT_BROWSERS_PATH" ]; then
    echo "Ensuring Playwright Chromium browser is installed..."
    python -m playwright install chromium
  else
    echo "Ensuring Playwright Chromium browser is installed at PLAYWRIGHT_BROWSERS_PATH=$PLAYWRIGHT_BROWSERS_PATH..."
    PLAYWRIGHT_BROWSERS_PATH="$PLAYWRIGHT_BROWSERS_PATH" python -m playwright install chromium
  fi
fi

export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export HOST
export PORT

echo "Starting MoneyPrinterTurbo main.py on ${HOST}:${PORT}"
python main.py
