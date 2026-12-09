"""FastAPI application serving the HummingEA REST API and web dashboard."""

from __future__ import annotations

import platform
from pathlib import Path
from typing import Any

import talib
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from hummingea import __version__
from hummingea.backtester import run_ema_backtest
from hummingea.config import HummingEASettings
from hummingea.db import HummingEADatabase
from hummingea.hummingbot_engine import check_hummingbot_runtime
from hummingea.mt5_bridge import MT5FileBridge
from hummingea.sessions import get_market_sessions

STATIC_INDEX = Path(__file__).parent / "static" / "index.html"


class BacktestRequest(BaseModel):
    symbol: str = Field(default="XAUUSD", min_length=2, max_length=20)
    fast_ema: int = Field(default=12, ge=2, le=100)
    slow_ema: int = Field(default=26, ge=3, le=300)
    initial_cash: float = Field(default=1000.0, gt=0, le=10_000_000)
    bars: int = Field(default=360, ge=60, le=2000)


class MT5CommandRequest(BaseModel):
    ea_id: str = Field(default="xau_ea_01", min_length=2, max_length=48)
    action: str = Field(default="PING")
    note: str = Field(default="", max_length=200)
    daily_profit_cap_usd: float | None = Field(default=None, ge=0)
    simulate_ack: bool = Field(default=False)


def create_app(settings: HummingEASettings | None = None) -> FastAPI:
    cfg = settings or HummingEASettings()
    db = HummingEADatabase(cfg.resolved_db_path())
    bridge = MT5FileBridge(cfg.resolved_mt5_common_dir())

    app = FastAPI(
        title="HummingEA Workstation",
        version=__version__,
        description="Single-PC Hummingbot, TA-Lib Backtesting, and MT5 EA Control Dashboard",
    )

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> HTMLResponse:
        if not STATIC_INDEX.exists():
            return HTMLResponse("<h1>HummingEA API Running</h1>")
        return HTMLResponse(STATIC_INDEX.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        hb = check_hummingbot_runtime(cfg.hummingbot_api_url)
        return {
            "status": "ok",
            "version": __version__,
            "trading_mode": cfg.trading_mode,
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "talib_version": getattr(talib, "__ta_version__", "installed"),
            "db_path": str(cfg.resolved_db_path()),
            "mt5_common_dir": str(cfg.resolved_mt5_common_dir()),
            **hb,
        }

    @app.get("/api/sessions")
    def sessions() -> dict[str, Any]:
        return get_market_sessions()

    @app.post("/api/backtest/run")
    def run_backtest(req: BacktestRequest) -> dict[str, Any]:
        try:
            result = run_ema_backtest(
                symbol=req.symbol,
                fast_ema=req.fast_ema,
                slow_ema=req.slow_ema,
                initial_cash=req.initial_cash,
                bars=req.bars,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        run_id = db.save_backtest_run(result)
        return {"id": run_id, **result}

    @app.get("/api/backtest/history")
    def backtest_history(limit: int = 15) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        return {"runs": db.list_backtest_runs(limit=safe_limit)}

    @app.get("/api/mt5/status")
    def mt5_status() -> dict[str, Any]:
        return {
            **bridge.get_status(),
            "recent_log": db.list_mt5_commands(limit=15),
        }

    @app.post("/api/mt5/command")
    def mt5_command(req: MT5CommandRequest) -> dict[str, Any]:
        try:
            cmd = bridge.send_command(
                ea_id=req.ea_id,
                action=req.action,
                note=req.note,
                daily_profit_cap_usd=req.daily_profit_cap_usd,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        log_id = db.log_mt5_command(req.ea_id, req.action.upper(), cmd)
        ack = bridge.write_demo_ack(req.ea_id, req.action) if req.simulate_ack else None
        return {"log_id": log_id, "command": cmd, "simulated_ack": ack}

    return app


app = create_app()
