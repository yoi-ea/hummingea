"""Command-line entry point for HummingEA (`python -m hummingea`)."""

from __future__ import annotations

import argparse
import json
import sys

import uvicorn

from hummingea.backtester import run_ema_backtest
from hummingea.config import HummingEASettings
from hummingea.hummingbot_engine import check_hummingbot_runtime
from hummingea.sessions import get_market_sessions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hummingea",
        description="HummingEA — Single-PC Hummingbot, Backtesting & MT5 EA Workstation",
    )
    sub = parser.add_subparsers(dest="command")

    serve_p = sub.add_parser("serve", help="Start the local FastAPI dashboard")
    serve_p.add_argument("--host", default=None, help="Bind host (default from config)")
    serve_p.add_argument("--port", type=int, default=None, help="Bind port (default 8000)")

    bt_p = sub.add_parser("backtest", help="Run a quick TA-Lib EMA paper backtest")
    bt_p.add_argument("--symbol", default="XAUUSD")
    bt_p.add_argument("--fast", type=int, default=12)
    bt_p.add_argument("--slow", type=int, default=26)
    bt_p.add_argument("--cash", type=float, default=1000.0)

    sub.add_parser("check", help="Print environment & Hummingbot readiness check")

    args = parser.parse_args(argv)
    settings = HummingEASettings()

    if args.command in (None, "serve"):
        host = getattr(args, "host", None) or settings.host
        port = getattr(args, "port", None) or settings.port
        uvicorn.run("hummingea.api:app", host=host, port=port, reload=False)
        return 0

    if args.command == "backtest":
        result = run_ema_backtest(
            symbol=args.symbol,
            fast_ema=args.fast,
            slow_ema=args.slow,
            initial_cash=args.cash,
        )
        summary = {k: v for k, v in result.items() if k != "equity_curve"}
        print(json.dumps(summary, indent=2))
        return 0

    if args.command == "check":
        payload = {
            "runtime": check_hummingbot_runtime(settings.hummingbot_api_url),
            "sessions": get_market_sessions(),
        }
        print(json.dumps(payload, indent=2))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
