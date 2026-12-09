"""Lightweight SQLite persistence for backtest history and MT5 command logs."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class HummingEADatabase:
    """SQLite store for backtest runs and MT5 command audit history."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS backtest_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    fast_ema INTEGER NOT NULL,
                    slow_ema INTEGER NOT NULL,
                    initial_cash REAL NOT NULL,
                    return_pct REAL NOT NULL,
                    win_rate_pct REAL NOT NULL,
                    max_drawdown_pct REAL NOT NULL,
                    sharpe_ratio REAL NOT NULL,
                    trades INTEGER NOT NULL,
                    data_source TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS mt5_command_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    ea_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                """
            )

    def save_backtest_run(self, result: dict[str, Any]) -> int:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO backtest_runs (
                    created_at, symbol, fast_ema, slow_ema, initial_cash,
                    return_pct, win_rate_pct, max_drawdown_pct, sharpe_ratio,
                    trades, data_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    str(result["symbol"]),
                    int(result["fast_ema"]),
                    int(result["slow_ema"]),
                    float(result["initial_cash"]),
                    float(result["return_pct"]),
                    float(result["win_rate_pct"]),
                    float(result["max_drawdown_pct"]),
                    float(result["sharpe_ratio"]),
                    int(result["trades"]),
                    str(result["data_source"]),
                ),
            )
            return int(cur.lastrowid or 0)

    def list_backtest_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM backtest_runs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def log_mt5_command(self, ea_id: str, action: str, payload: dict[str, Any]) -> int:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO mt5_command_log (created_at, ea_id, action, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (now, ea_id, action, json.dumps(payload)),
            )
            return int(cur.lastrowid or 0)

    def list_mt5_commands(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM mt5_command_log ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
