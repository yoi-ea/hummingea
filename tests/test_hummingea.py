"""End-to-end tests for HummingEA modules and FastAPI endpoints."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from hummingea.api import create_app
from hummingea.backtester import run_ema_backtest
from hummingea.config import HummingEASettings
from hummingea.mt5_bridge import MT5FileBridge
from hummingea.sessions import get_market_sessions


def test_five_timezone_sessions_reference_only() -> None:
    dt = datetime(2026, 6, 15, 10, 0, tzinfo=UTC)  # Monday 10:00 UTC
    data = get_market_sessions(dt)
    assert data["mode"] == "reference_only"
    sessions = data["sessions"]
    assert isinstance(sessions, list)
    assert len(sessions) == 5
    by_id = {s["id"]: s for s in sessions}
    assert by_id["london"]["is_open"] is True  # 11:00 BST
    assert by_id["myt"]["is_open"] is False  # 18:00 MYT
    assert all(s["reference_only"] is True for s in sessions)


def test_ema_backtest_runs_with_talib() -> None:
    result = run_ema_backtest(symbol="XAUUSD", fast_ema=10, slow_ema=25, initial_cash=1000.0)
    assert result["symbol"] == "XAUUSD"
    assert result["initial_cash"] == 1000.0
    assert result["trades"] >= 1
    assert len(result["equity_curve"]) >= 2


def test_mt5_bridge_roundtrip(tmp_path: Path) -> None:
    bridge = MT5FileBridge(tmp_path)
    cmd = bridge.send_command("xau_ea_01", "RESUME", daily_profit_cap_usd=50.0)
    assert cmd["action"] == "RESUME"
    assert cmd["daily_profit_cap_usd"] == 50.0

    ack = bridge.write_demo_ack("xau_ea_01", "RESUME")
    assert ack["acknowledged_action"] == "RESUME"

    status = bridge.get_status()
    assert "xau_ea_01" in status["commands"]
    assert len(status["ea_acks"]) == 1
    assert status["ea_acks"][0]["ea_id"] == "xau_ea_01"


def test_fastapi_dashboard_and_endpoints(tmp_path: Path) -> None:
    settings = HummingEASettings(
        db_path=str(tmp_path / "test.db"),
        mt5_common_dir=str(tmp_path / "mt5_common"),
    )
    app = create_app(settings)
    client = TestClient(app)

    # Dashboard HTML loads
    home = client.get("/")
    assert home.status_code == 200
    assert "HummingEA Workstation" in home.text

    # Health includes Hummingbot + CCXT + TA-Lib
    health = client.get("/api/health")
    assert health.status_code == 200
    hjson = health.json()
    assert hjson["status"] == "ok"
    assert hjson["hummingbot"]["cython_orderbook_ok"] is True
    assert hjson["ccxt_exchange_count"] > 10

    # Sessions endpoint
    sess = client.get("/api/sessions")
    assert sess.status_code == 200
    assert len(sess.json()["sessions"]) == 5

    # Backtest run + persisted history
    bt = client.post(
        "/api/backtest/run",
        json={"symbol": "BTC-USDT", "fast_ema": 12, "slow_ema": 26, "initial_cash": 2000},
    )
    assert bt.status_code == 200
    assert bt.json()["id"] >= 1

    hist = client.get("/api/backtest/history")
    assert hist.status_code == 200
    assert len(hist.json()["runs"]) == 1
    assert hist.json()["runs"][0]["symbol"] == "BTC-USDT"

    # MT5 bridge command + simulated ACK
    mt5_post = client.post(
        "/api/mt5/command",
        json={"ea_id": "bigmoney_xau", "action": "PING", "simulate_ack": True},
    )
    assert mt5_post.status_code == 200
    assert mt5_post.json()["simulated_ack"]["ea_id"] == "bigmoney_xau"

    mt5_get = client.get("/api/mt5/status")
    assert mt5_get.status_code == 200
    assert len(mt5_get.json()["ea_acks"]) == 1
