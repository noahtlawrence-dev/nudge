"""Order placement, tracking, and trade logging."""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Dict, Optional

from bot.config import StrategyConfig
from bot.exchange import ExchangeClient
from bot.risk_manager import RiskManager


class OrderManager:
    TRADE_LOG = "trades.json"

    def __init__(
        self,
        exchange: ExchangeClient,
        strategy_config: StrategyConfig,
        risk_manager: RiskManager,
        logger: logging.Logger,
    ):
        self.exchange = exchange
        self.strategy_config = strategy_config
        self.risk_manager = risk_manager
        self.logger = logger
        self._open_position_count = 0

    async def calculate_position_size(
        self, symbol: str, price: float
    ) -> Optional[float]:
        """Fetch balance and compute how much of the base asset to buy."""
        try:
            balance = await self.exchange.fetch_balance()
            quote = symbol.split("/")[1]  # e.g. "USDT" from "BTC/USDT"
            quote_free = balance.get("free", {}).get(quote, 0.0)
            amount = self.risk_manager.position_size(
                quote_free, price, self._open_position_count
            )
            return amount if amount > 0 else None
        except Exception as e:
            self.logger.error(f"Error calculating position size for {symbol}: {e}")
            return None

    async def buy(self, symbol: str, amount: float) -> Optional[Dict]:
        """Place a market buy order and record the trade."""
        try:
            order = await self.exchange.create_market_buy_order(symbol, amount)
            self._open_position_count += 1
            self._append_trade(
                {
                    "type": "buy",
                    "symbol": symbol,
                    "amount": amount,
                    "order_id": order.get("id"),
                    "time": datetime.now(timezone.utc).isoformat(),
                }
            )
            return order
        except Exception as e:
            self.logger.error(f"Buy order failed for {symbol}: {e}")
            return None

    async def sell(self, symbol: str, amount: float) -> Optional[Dict]:
        """Place a market sell order and record the trade."""
        try:
            order = await self.exchange.create_market_sell_order(symbol, amount)
            self._open_position_count = max(0, self._open_position_count - 1)
            self._append_trade(
                {
                    "type": "sell",
                    "symbol": symbol,
                    "amount": amount,
                    "order_id": order.get("id"),
                    "time": datetime.now(timezone.utc).isoformat(),
                }
            )
            return order
        except Exception as e:
            self.logger.error(f"Sell order failed for {symbol}: {e}")
            return None

    def _append_trade(self, trade: Dict) -> None:
        trades: list = []
        if os.path.exists(self.TRADE_LOG):
            try:
                with open(self.TRADE_LOG) as f:
                    trades = json.load(f)
            except (json.JSONDecodeError, OSError):
                trades = []
        trades.append(trade)
        with open(self.TRADE_LOG, "w") as f:
            json.dump(trades, f, indent=2)
