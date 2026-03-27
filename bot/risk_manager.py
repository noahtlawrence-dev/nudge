"""Position sizing and risk controls."""

from bot.config import RiskConfig


class RiskManager:
    def __init__(self, config: RiskConfig):
        self.config = config

    def position_size(
        self, quote_balance: float, price: float, open_positions: int
    ) -> float:
        """Return the base asset amount to buy, or 0 if no position should be opened."""
        if open_positions >= self.config.max_open_positions:
            return 0.0
        if price <= 0:
            return 0.0
        max_quote_value = quote_balance * self.config.max_position_pct
        return max_quote_value / price
