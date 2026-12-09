# HummingEA

A single-PC trading workstation combining **Hummingbot**, **CCXT**, **TA-Lib + Backtesting.py**, a **FastAPI web dashboard**, and a **MetaTrader 5 (MT5) 2-way JSON EA bridge**.

> **You only need 1 PC.** Everything runs on your single Windows PC (and runs automatically in cloud dev sessions via `.agents/environment.json`).

---

## Quick Start on Windows (3 Steps)

1. **Install Python 3.12** (if you don't already have it) and download/clone this repo:
   ```powershell
   git clone https://github.com/yoi-ea/hummingea.git
   cd hummingea
   ```
2. **Double-click `start.bat`** (or run `.\start.bat` in PowerShell).
   - It automatically creates `.venv`, installs dependencies, starts the dashboard at `http://127.0.0.1:8088` (separate from port `8000` so other local dashboards never conflict), and opens your browser.
3. **Use the web dashboard** — no terminal commands required:
   - View **5-Timezone Market Sessions** (MYT, Tokyo, Sydney, London, New York — reference only, never blocks trades).
   - Run **1-click TA-Lib EMA + RSI Paper Backtests** with equity curve charts and SQLite history.
   - Send/inspect **MT5 EA Commands & ACKs** via `FILE_COMMON` JSON.

---

## Optional Add-Ons (Same PC)

### Link Live MetaTrader 5 EAs
1. Copy `.env.example` to `.env` (automatically done by `start.bat`) and set `HUMMINGEA_MT5_COMMON_DIR` to your MT5 `Common\Files` folder:
   ```ini
   HUMMINGEA_MT5_COMMON_DIR=C:\Users\<YourWindowsUser>\AppData\Roaming\MetaQuotes\Terminal\Common\Files
   ```
2. Copy `mql5/Include/HummingEABridge.mqh` into your MT5 `MQL5/Include/` folder and call `HummingEA_ReadCommandsJson()` / `HummingEA_WriteAck(...)` inside your EA.

### Run a Full Hummingbot Bot Container (Crypto CEX/DEX)
With **Docker Desktop** installed on your same Windows PC:
```powershell
docker compose -f docker-compose.hummingbot.yml up -d
docker attach hummingbot-hummingea
```

---

## CLI Commands (Optional)

```bash
python -m hummingea serve       # Start the web dashboard (default port 8088)
python -m hummingea backtest    # Run a paper backtest from the terminal
python -m hummingea check       # Verify Hummingbot, CCXT, TA-Lib, and sessions
pytest                          # Run automated test suite
ruff check .                    # Lint Python source
```
