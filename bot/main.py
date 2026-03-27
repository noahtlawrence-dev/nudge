"""Entry point for the trading signal bot."""

import asyncio
import signal

from bot.config import Config
from bot.exchange import ExchangeClient
from bot.logger import setup_logger
from bot.strategy import MeanReversionStrategy


async def run() -> None:
    config = Config.load()
    logger = setup_logger(config.log_level, config.log_file)

    logger.info("=" * 60)
    logger.info("Crypto Signal Bot — Mean Reversion")
    logger.info("=" * 60)
    logger.info(f"Exchange  : {config.exchange.id}")
    logger.info(f"Symbols   : {', '.join(config.strategy.symbols)}")
    logger.info(f"Timeframe : {config.strategy.timeframe}")
    logger.info(f"Buy when  : z-score < {config.strategy.entry_z_score}")
    logger.info(f"Sell when : z-score > {config.strategy.exit_z_score}")
    logger.info("=" * 60)

    exchange = ExchangeClient(config.exchange)
    strategy = MeanReversionStrategy(config.strategy, exchange, logger)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)

    await strategy.run(stop_event)


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
