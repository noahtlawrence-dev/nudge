"""CCXT async exchange wrapper (public data only — no API keys required)."""

from typing import List

import ccxt.async_support as ccxt

from bot.config import ExchangeConfig


class ExchangeClient:
    def __init__(self, config: ExchangeConfig):
        exchange_class = getattr(ccxt, config.id)
        self._exchange: ccxt.Exchange = exchange_class({"enableRateLimit": True})

    @property
    def id(self) -> str:
        return self._exchange.id

    async def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int
    ) -> List[List[float]]:
        return await self._exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

    async def close(self) -> None:
        await self._exchange.close()
