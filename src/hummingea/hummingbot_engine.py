"""Hummingbot Cython engine, Hummingbot API, and CCXT diagnostics."""

from __future__ import annotations

from typing import Any

import ccxt
import httpx


def check_hummingbot_runtime(hummingbot_api_url: str = "http://127.0.0.1:8001") -> dict[str, Any]:
    """Verify Hummingbot Cython bindings, CCXT, and optional Hummingbot API server."""
    hummingbot_info: dict[str, Any] = {
        "installed": False,
        "cython_orderbook_ok": False,
        "sample_order_types": [],
    }
    try:
        import hummingbot  # type: ignore[import-untyped]
        from hummingbot.core.data_type.order_book import OrderBook  # type: ignore[import-untyped]
        from hummingbot.core.event.events import OrderType, TradeType  # type: ignore[import-untyped]

        order_book = OrderBook()
        hummingbot_info = {
            "installed": True,
            "package_path": str(getattr(hummingbot, "__file__", "")),
            "cython_orderbook_ok": order_book is not None,
            "sample_order_types": [str(OrderType.LIMIT), str(OrderType.MARKET)],
            "sample_trade_types": [str(TradeType.BUY), str(TradeType.SELL)],
        }
    except Exception as exc:  # pragma: no cover - e.g. native Windows without Linux wheel
        hummingbot_info["note"] = (
            f"Native Hummingbot wheel not active here ({exc.__class__.__name__}); "
            "use docker-compose.hummingbot.yml on Windows."
        )

    api_client_installed = False
    try:
        import hummingbot_api_client  # type: ignore[import-untyped]  # noqa: F401

        api_client_installed = True
    except Exception:
        api_client_installed = False

    api_reachable = False
    try:
        resp = httpx.get(hummingbot_api_url, timeout=1.5)
        api_reachable = resp.status_code < 500
    except Exception:
        api_reachable = False

    return {
        "hummingbot": hummingbot_info,
        "hummingbot_api_client_installed": api_client_installed,
        "hummingbot_api_url": hummingbot_api_url,
        "hummingbot_api_reachable": api_reachable,
        "ccxt_version": ccxt.__version__,
        "ccxt_exchange_count": len(ccxt.exchanges),
    }


def fetch_public_ticker(symbol: str = "BTC/USDT", exchange_id: str = "binance") -> dict[str, Any]:
    """Fetch a public crypto ticker via CCXT with a safe offline fallback."""
    try:
        exchange_cls = getattr(ccxt, exchange_id)
        exchange = exchange_cls({"enableRateLimit": True, "timeout": 5000})
        ticker = exchange.fetch_ticker(symbol)
        return {
            "source": f"ccxt:{exchange_id}",
            "symbol": symbol,
            "last": ticker.get("last"),
            "bid": ticker.get("bid"),
            "ask": ticker.get("ask"),
            "percentage_24h": ticker.get("percentage"),
        }
    except Exception as exc:
        return {
            "source": "offline_fallback",
            "symbol": symbol,
            "error": str(exc),
            "last": None,
        }
