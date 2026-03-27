"""Entry point for the trading bot."""

import asyncio
import signal
import sys

from bot.config import Config
from bot.exchange import ExchangeClient
from bot.logger import setup_logger
from bot.order_manager import OrderManager
from bot.risk_manager import RiskManager
from bot.strategy import MeanReversionStrategy


async def run() -> None:
    config = Config.load()
    logger = setup_logger(config.log_level, config.log_file)

    logger.info("=" * 60)
    logger.info("Crypto Trading Bot — Mean Reversion Strategy")
    logger.info("=" * 60)
    logger.info(f"Exchange  : {config.exchange.id} ({'sandbox' if config.exchange.sandbox else 'LIVE'})")
    logger.info(f"Symbols   : {', '.join(config.strategy.symbols)}")
    logger.info(f"Timeframe : {config.strategy.timeframe}")
    logger.info(f"Entry z   : {config.strategy.entry_z_score}")
    logger.info(f"Exit z    : {config.strategy.exit_z_score}")
    logger.info(f"Stop loss : {config.strategy.stop_loss_pct * 100:.1f}%")
    logger.info(f"Max pos % : {config.risk.max_position_pct * 100:.1f}%")
    logger.info(f"Max open  : {config.risk.max_open_positions}")
    logger.info("=" * 60)

    if not config.exchange.sandbox and (
        not config.exchange.api_key or not config.exchange.api_secret
    ):
        logger.error(
            "API_KEY and API_SECRET must be set in .env for live trading. Exiting."
        )
        sys.exit(1)

    exchange = ExchangeClient(config.exchange)
    risk_manager = RiskManager(config.risk)
    order_manager = OrderManager(exchange, config.strategy, risk_manager, logger)
    strategy = MeanReversionStrategy(config.strategy, order_manager, logger)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)

    await strategy.run(stop_event)


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
