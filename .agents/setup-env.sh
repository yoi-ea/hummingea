#!/usr/bin/env bash
set -euo pipefail

# 1. Configure ~/.bashrc so non-interactive shells load PATH and VIRTUAL_ENV.
touch "$HOME/.bashrc"
sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true

VENV_EXPORT='export VIRTUAL_ENV="$HOME/.venv"'
PATH_EXPORT='export PATH="$HOME/.venv/bin:$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"'

grep -qxF "$VENV_EXPORT" "$HOME/.bashrc" || echo "$VENV_EXPORT" >> "$HOME/.bashrc"
grep -qxF "$PATH_EXPORT" "$HOME/.bashrc" || echo "$PATH_EXPORT" >> "$HOME/.bashrc"

export VIRTUAL_ENV="$HOME/.venv"
export PATH="$HOME/.venv/bin:$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"

# 2. Install MT5/MQL5 Linux system tooling (Wine64 + clang-format) idempotently.
if command -v dpkg >/dev/null 2>&1; then
  missing_pkgs=()
  for pkg in wine64 wine clang-format; do
    dpkg -s "$pkg" >/dev/null 2>&1 || missing_pkgs+=("$pkg")
  done
  if [ "${#missing_pkgs[@]}" -gt 0 ]; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing_pkgs[@]}"
  fi
fi

# 3. Create Python 3.12 virtualenv and install Hummingbot + trading/backend stack.
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi

uv venv --python 3.12 --allow-existing "$HOME/.venv"
uv pip install --python "$HOME/.venv/bin/python" \
  "hummingbot==20261118" \
  "hummingbot-api-client>=1.5.10" \
  "ccxt>=4.5.0" \
  "fastapi>=0.115.0" \
  "uvicorn[standard]>=0.30.0" \
  "pydantic-settings>=2.0.0" \
  "sqlalchemy>=2.0.0" \
  "httpx>=0.27.0" \
  "python-dotenv>=1.0.0" \
  "aiohttp>=3.8.5,<3.14" \
  "pandas>=2.3.2" \
  "numpy>=2.2.6,<2.3" \
  "scipy>=1.11.1" \
  "numba>=0.61.2" \
  "TA-Lib>=0.6.4" \
  "pandas-ta>=0.4.71b0" \
  "backtesting>=0.6.0" \
  "pytest>=7.4.0" \
  "pytest-asyncio>=0.23.0" \
  "pytest-timeout>=2.1.0" \
  "ruff>=0.8.0" \
  "tzdata" \
  "watchdog>=4.0.0" \
  "plotly>=5.0.0" \
  "matplotlib>=3.8.0" \
  "websockets>=12.0"

if [ -f "pyproject.toml" ]; then
  uv pip install --python "$HOME/.venv/bin/python" --no-deps -e .
fi

# 4. Install global Node.js / TypeScript & Firebase CLI tools into ~/.npm-global.
mkdir -p "$HOME/.npm-global"
npm config set prefix "$HOME/.npm-global"
missing_npm=()
[ -x "$HOME/.npm-global/bin/tsc" ] || missing_npm+=("typescript")
[ -x "$HOME/.npm-global/bin/tsx" ] || missing_npm+=("tsx")
[ -x "$HOME/.npm-global/bin/eslint" ] || missing_npm+=("eslint")
[ -x "$HOME/.npm-global/bin/prettier" ] || missing_npm+=("prettier")
[ -x "$HOME/.npm-global/bin/firebase" ] || missing_npm+=("firebase-tools")
if [ "${#missing_npm[@]}" -gt 0 ]; then
  npm install -g --no-audit --no-fund "${missing_npm[@]}"
fi
