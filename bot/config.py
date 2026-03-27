"""Configuration loading from config.yaml."""

from dataclasses import dataclass
from typing import List

import yaml


@dataclass
class ExchangeConfig:
    id: str


@dataclass
class StrategyConfig:
    symbols: List[str]
    timeframe: str
    lookback_periods: int
    entry_z_score: float
    exit_z_score: float


@dataclass
class Config:
    exchange: ExchangeConfig
    strategy: StrategyConfig
    log_level: str
    log_file: str

    @classmethod
    def load(cls, path: str = "config.yaml") -> "Config":
        with open(path) as f:
            data = yaml.safe_load(f)

        exc = data["exchange"]
        strat = data["strategy"]
        log = data.get("logging", {})

        return cls(
            exchange=ExchangeConfig(id=exc["id"]),
            strategy=StrategyConfig(
                symbols=strat["symbols"],
                timeframe=strat.get("timeframe", "1h"),
                lookback_periods=strat.get("lookback_periods", 20),
                entry_z_score=strat.get("entry_z_score", -2.0),
                exit_z_score=strat.get("exit_z_score", 0.5),
            ),
            log_level=log.get("level", "INFO"),
            log_file=log.get("file", "signals.log"),
        )
