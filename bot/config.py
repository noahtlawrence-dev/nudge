"""Configuration loading from config.yaml and environment variables."""

import os
from dataclasses import dataclass, field
from typing import List

import yaml
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ExchangeConfig:
    id: str
    sandbox: bool
    api_key: str = field(default_factory=lambda: os.getenv("API_KEY", ""))
    api_secret: str = field(default_factory=lambda: os.getenv("API_SECRET", ""))
    api_password: str = field(default_factory=lambda: os.getenv("API_PASSWORD", ""))


@dataclass
class StrategyConfig:
    symbols: List[str]
    timeframe: str
    lookback_periods: int
    entry_z_score: float
    exit_z_score: float
    stop_loss_pct: float


@dataclass
class RiskConfig:
    max_position_pct: float
    max_open_positions: int


@dataclass
class Config:
    exchange: ExchangeConfig
    strategy: StrategyConfig
    risk: RiskConfig
    log_level: str
    log_file: str

    @classmethod
    def load(cls, path: str = "config.yaml") -> "Config":
        with open(path) as f:
            data = yaml.safe_load(f)

        exc = data["exchange"]
        strat = data["strategy"]
        risk = data.get("risk", {})
        log = data.get("logging", {})

        return cls(
            exchange=ExchangeConfig(
                id=exc["id"],
                sandbox=exc.get("sandbox", False),
            ),
            strategy=StrategyConfig(
                symbols=strat["symbols"],
                timeframe=strat.get("timeframe", "1h"),
                lookback_periods=strat.get("lookback_periods", 20),
                entry_z_score=strat.get("entry_z_score", -2.0),
                exit_z_score=strat.get("exit_z_score", 0.5),
                stop_loss_pct=strat.get("stop_loss_pct", 0.03),
            ),
            risk=RiskConfig(
                max_position_pct=risk.get("max_position_pct", 0.05),
                max_open_positions=risk.get("max_open_positions", 3),
            ),
            log_level=log.get("level", "INFO"),
            log_file=log.get("file", "trades.log"),
        )
