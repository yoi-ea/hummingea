#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp ".env.example" ".env"
fi

if [ -x "$HOME/.venv/bin/python" ]; then
  PY="$HOME/.venv/bin/python"
elif [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  uv venv --python 3.12 .venv
  PY=".venv/bin/python"
fi

if ! "$PY" -c "import hummingea" >/dev/null 2>&1; then
  uv pip install --python "$PY" --no-deps -e .
fi

exec "$PY" -m hummingea serve "$@"
