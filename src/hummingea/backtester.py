"""TA-Lib + Backtesting.py strategy backtester for paper simulation."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
import talib
from backtesting import Strategy
from backtesting.lib import FractionalBacktest, crossover

_SYMBOL_PROFILES: dict[str, tuple[float, float, int]] = {
    "XAUUSD": (2650.0, 14.0, 42),
    "BTC-USDT": (92000.0, 850.0, 108),
    "ETH-USDT": (3200.0, 42.0, 214),
    "GBPJPY": (195.0, 0.75, 307),
}


def generate_sample_ohlcv(symbol: str = "XAUUSD", bars: int = 360) -> pd.DataFrame:
    """Create a deterministic, realistic hourly OHLCV DataFrame for offline paper backtests."""
    base_price, vol, seed = _SYMBOL_PROFILES.get(symbol.upper(), (1000.0, 10.0, 77))
    rng = np.random.default_rng(seed)

    t = np.arange(bars, dtype=np.float64)
    # Combine smooth regime swings + small drift + micro noise
    regime = np.sin(t / 18.0) * vol * 3.5 + np.cos(t / 47.0) * vol * 2.2
    drift = np.linspace(0.0, vol * 4.0, bars)
    noise = np.cumsum(rng.normal(0.0, vol * 0.25, bars))
    close = np.maximum(base_price + regime + drift + noise, base_price * 0.25)

    open_ = np.roll(close, 1)
    open_[0] = close[0]
    spread = np.abs(rng.normal(vol * 0.35, vol * 0.15, bars))
    high = np.maximum(open_, close) + spread
    low = np.minimum(open_, close) - spread
    volume = rng.integers(500, 4000, size=bars).astype(np.float64)

    index = pd.date_range("2026-01-01", periods=bars, freq="1h", tz="UTC")
    return pd.DataFrame(
        {
            "Open": open_,
            "High": high,
            "Low": low,
            "Close": close,
            "Volume": volume,
        },
        index=index,
    )


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        num = float(value)
        return default if (math.isnan(num) or math.isinf(num)) else round(num, 2)
    except Exception:
        return default


def run_ema_backtest(
    symbol: str = "XAUUSD",
    fast_ema: int = 12,
    slow_ema: int = 26,
    initial_cash: float = 1000.0,
    commission: float = 0.0005,
    bars: int = 360,
    data: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Run a TA-Lib EMA crossover backtest and return KPIs plus sampled equity curve."""
    if fast_ema < 2 or slow_ema <= fast_ema:
        raise ValueError("slow_ema must be greater than fast_ema (>= 2)")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")

    df = data.copy() if data is not None else generate_sample_ohlcv(symbol=symbol, bars=bars)
    data_source = "custom_dataframe" if data is not None else "synthetic_hourly_sample"

    # Strip timezone for Backtesting.py compatibility while keeping clean index
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_localize(None)

    class EmaRsiStrategy(Strategy):
        n_fast = fast_ema
        n_slow = slow_ema

        def init(self) -> None:
            close_arr = np.asarray(self.data.Close, dtype=np.float64)
            self.ema_fast = self.I(talib.EMA, close_arr, self.n_fast)
            self.ema_slow = self.I(talib.EMA, close_arr, self.n_slow)
            self.rsi = self.I(talib.RSI, close_arr, 14)

        def next(self) -> None:
            if crossover(self.ema_fast, self.ema_slow) and self.rsi[-1] < 72:
                if self.position.is_short:
                    self.position.close()
                if not self.position:
                    self.buy()
            elif crossover(self.ema_slow, self.ema_fast):
                if self.position.is_long:
                    self.position.close()

    bt = FractionalBacktest(
        df,
        EmaRsiStrategy,
        cash=initial_cash,
        commission=commission,
        exclusive_orders=True,
        finalize_trades=True,
        fractional_unit=1e-4,
    )
    stats = bt.run()

    equity_df = stats["_equity_curve"]
    equity_values = equity_df["Equity"].to_numpy(dtype=np.float64)
    step = max(1, len(equity_values) // 60)
    sampled_curve = [
        {
            "t": str(equity_df.index[i]),
            "equity": round(float(equity_values[i]), 2),
        }
        for i in range(0, len(equity_values), step)
    ]
    if sampled_curve and sampled_curve[-1]["equity"] != round(float(equity_values[-1]), 2):
        sampled_curve.append(
            {
                "t": str(equity_df.index[-1]),
                "equity": round(float(equity_values[-1]), 2),
            }
        )

    return {
        "symbol": symbol.upper(),
        "fast_ema": fast_ema,
        "slow_ema": slow_ema,
        "initial_cash": round(float(initial_cash), 2),
        "final_equity": _safe_float(stats["Equity Final [$]"], initial_cash),
        "return_pct": _safe_float(stats["Return [%]"]),
        "buy_hold_return_pct": _safe_float(stats["Buy & Hold Return [%]"]),
        "win_rate_pct": _safe_float(stats["Win Rate [%]"]),
        "max_drawdown_pct": _safe_float(stats["Max. Drawdown [%]"]),
        "sharpe_ratio": _safe_float(stats["Sharpe Ratio"]),
        "trades": int(stats["# Trades"]),
        "data_source": data_source,
        "equity_curve": sampled_curve,
    }
