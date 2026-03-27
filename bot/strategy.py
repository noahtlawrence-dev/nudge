"""Mean reversion signal generator.

Prints BUY / SELL / HOLD signals based on z-score of recent closes.
No orders are placed — this is an advisory tool only.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

import numpy as np

from bot.config import StrategyConfig
from bot.exchange import ExchangeClient


class MeanReversionStrategy:
    TIMEFRAME_SECONDS: Dict[str, int] = {
        "1m": 60,
        "5m": 300,
        "15m": 900,
        "30m": 1800,
        "1h": 3600,
        "4h": 14400,
        "1d": 86400,
    }

    def __init__(
        self,
        config: StrategyConfig,
        exchange: ExchangeClient,
        logger: logging.Logger,
    ):
        self.config = config
        self.exchange = exchange
        self.logger = logger
        # Track the last signal emitted per symbol so we don't spam repeats.
        self._last_signal: Dict[str, Optional[str]] = {s: None for s in config.symbols}

    async def run(self, stop_event: asyncio.Event) -> None:
        interval = self.TIMEFRAME_SECONDS.get(self.config.timeframe, 3600)
        poll_interval = min(interval, 60)

        self.logger.info(
            f"Watching {', '.join(self.config.symbols)} on {self.config.timeframe} candles"
        )
        self.logger.info(
            f"  BUY when z-score < {self.config.entry_z_score}  |  "
            f"SELL when z-score > {self.config.exit_z_score}"
        )

        while not stop_event.is_set():
            for symbol in self.config.symbols:
                if stop_event.is_set():
                    break
                await self._process_symbol(symbol)

            try:
                await asyncio.wait_for(stop_event.wait(), timeout=poll_interval)
            except asyncio.TimeoutError:
                pass

        await self.exchange.close()
        self.logger.info("Stopped.")

    def _z_score(self, closes: list) -> float:
        arr = np.array(closes, dtype=float)
        std = arr.std()
        return 0.0 if std == 0.0 else float((arr[-1] - arr.mean()) / std)

    async def _process_symbol(self, symbol: str) -> None:
        try:
            ohlcv = await self.exchange.fetch_ohlcv(
                symbol, self.config.timeframe, limit=self.config.lookback_periods + 1
            )
        except Exception as e:
            self.logger.error(f"{symbol}: failed to fetch data — {e}")
            return

        if len(ohlcv) < self.config.lookback_periods:
            self.logger.warning(f"{symbol}: not enough candles yet, skipping.")
            return

        closes = [c[4] for c in ohlcv]
        price = closes[-1]
        z = self._z_score(closes)
        now = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

        if z < self.config.entry_z_score:
            signal = "BUY"
        elif z > self.config.exit_z_score:
            signal = "SELL"
        else:
            signal = "HOLD"

        # Always log current price + z-score.
        self.logger.info(f"{symbol}  price={price:.6g}  z={z:+.3f}  → {signal}")

        # Only print the prominent alert when the signal changes.
        if signal != self._last_signal[symbol] and signal != "HOLD":
            self.logger.warning(
                f"\n"
                f"  {'=' * 50}\n"
                f"  {signal} SIGNAL — {symbol}\n"
                f"  Price : {price:.6g}\n"
                f"  Z-score: {z:+.3f}  (threshold: "
                f"{'< ' + str(self.config.entry_z_score) if signal == 'BUY' else '> ' + str(self.config.exit_z_score)})\n"
                f"  Time  : {now}\n"
                f"  {'=' * 50}"
            )

        self._last_signal[symbol] = signal
