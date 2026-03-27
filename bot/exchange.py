"""CCXT async exchange wrapper."""

from typing import Any, Dict, List, Optional

import ccxt.async_support as ccxt

from bot.config import ExchangeConfig


class ExchangeClient:
    def __init__(self, config: ExchangeConfig):
        exchange_class = getattr(ccxt, config.id)
        params: Dict[str, Any] = {
            "apiKey": config.api_key,
            "secret": config.api_secret,
            "enableRateLimit": True,
            "options": {"defaultType": "spot"},
        }
        if config.api_password:
            params["password"] = config.api_password

        self._exchange: ccxt.Exchange = exchange_class(params)

        if config.sandbox:
            self._exchange.set_sandbox_mode(True)

    @property
    def id(self) -> str:
        return self._exchange.id

    async def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int
    ) -> List[List[float]]:
        return await self._exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

    async def fetch_balance(self) -> Dict:
        return await self._exchange.fetch_balance()

    async def fetch_ticker(self, symbol: str) -> Dict:
        return await self._exchange.fetch_ticker(symbol)

    async def create_market_buy_order(self, symbol: str, amount: float) -> Dict:
        return await self._exchange.create_market_buy_order(symbol, amount)

    async def create_market_sell_order(self, symbol: str, amount: float) -> Dict:
        return await self._exchange.create_market_sell_order(symbol, amount)

    async def fetch_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        return await self._exchange.fetch_open_orders(symbol)

    async def cancel_order(self, order_id: str, symbol: str) -> Dict:
        return await self._exchange.cancel_order(order_id, symbol)

    async def close(self) -> None:
        await self._exchange.close()
