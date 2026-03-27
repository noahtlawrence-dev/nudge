"""Mean reversion trading strategy.

Buy when the current price is significantly below its rolling mean
(z-score < entry_z_score), sell when it reverts above exit_z_score or
the stop loss is hit.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict

import numpy as np

from bot.config import StrategyConfig
from bot.order_manager import OrderManager


class MeanReversionStrategy:
    # Maps timeframe strings to seconds, used to set the polling interval.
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
        order_manager: OrderManager,
        logger: logging.Logger,
    ):
        self.config = config
        self.order_manager = order_manager
        self.logger = logger
        # symbol -> {"entry_price", "amount", "stop_loss", "entry_time"}
        self.positions: Dict[str, Dict] = {}

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def run(self, stop_event: asyncio.Event) -> None:
        """Main loop: evaluate all symbols on every candle close."""
        interval = self.TIMEFRAME_SECONDS.get(self.config.timeframe, 3600)
        # Poll frequently enough to catch new candles, but at most every 60 s.
        poll_interval = min(interval, 60)

        self.logger.info(
            f"Bot running | timeframe={self.config.timeframe} | "
            f"poll_interval={poll_interval}s"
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

        await self.order_manager.exchange.close()
        self.logger.info("Bot stopped cleanly.")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _z_score(self, closes: list) -> float:
        arr = np.array(closes, dtype=float)
        std = arr.std()
        if std == 0.0:
            return 0.0
        return float((arr[-1] - arr.mean()) / std)

    async def _process_symbol(self, symbol: str) -> None:
        try:
            ohlcv = await self.order_manager.exchange.fetch_ohlcv(
                symbol,
                self.config.timeframe,
                limit=self.config.lookback_periods + 1,
            )
        except Exception as e:
            self.logger.error(f"{symbol}: Failed to fetch OHLCV — {e}")
            return

        if len(ohlcv) < self.config.lookback_periods:
            self.logger.warning(
                f"{symbol}: Only {len(ohlcv)} candles available "
                f"(need {self.config.lookback_periods}), skipping."
            )
            return

        closes = [candle[4] for candle in ohlcv]
        current_price = closes[-1]
        z = self._z_score(closes)

        self.logger.info(f"{symbol}: price={current_price:.6g}  z={z:+.3f}")

        if symbol in self.positions:
            await self._check_exit(symbol, current_price, z)
        else:
            await self._check_entry(symbol, current_price, z)

    async def _check_entry(self, symbol: str, price: float, z: float) -> None:
        if z >= self.config.entry_z_score:
            return  # entry_z_score is negative; no signal yet

        self.logger.info(
            f"{symbol}: ENTRY signal  z={z:+.3f} < {self.config.entry_z_score}"
        )

        amount = await self.order_manager.calculate_position_size(symbol, price)
        if not amount:
            self.logger.warning(
                f"{symbol}: Skipping entry — insufficient funds or max positions reached."
            )
            return

        order = await self.order_manager.buy(symbol, amount)
        if order:
            stop_price = price * (1 - self.config.stop_loss_pct)
            self.positions[symbol] = {
                "entry_price": price,
                "amount": amount,
                "stop_loss": stop_price,
                "entry_time": datetime.now(timezone.utc).isoformat(),
            }
            self.logger.info(
                f"{symbol}: Bought {amount:.6g} @ {price:.6g}  "
                f"stop_loss={stop_price:.6g}"
            )

    async def _check_exit(self, symbol: str, price: float, z: float) -> None:
        pos = self.positions[symbol]
        stop_loss = pos["stop_loss"]

        if price <= stop_loss:
            reason = f"stop loss hit  price={price:.6g} <= stop={stop_loss:.6g}"
        elif z >= self.config.exit_z_score:
            reason = f"mean reversion  z={z:+.3f} >= {self.config.exit_z_score}"
        else:
            return  # hold position

        order = await self.order_manager.sell(symbol, pos["amount"])
        if order:
            pnl_pct = (price - pos["entry_price"]) / pos["entry_price"] * 100
            self.logger.info(
                f"{symbol}: EXIT  sold {pos['amount']:.6g} @ {price:.6g}  "
                f"PnL={pnl_pct:+.2f}%  reason={reason}"
            )
            del self.positions[symbol]
