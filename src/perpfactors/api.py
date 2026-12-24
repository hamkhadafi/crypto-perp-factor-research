"""HTTP API over a prebuilt snapshot. Imports no research code, so the image stays small.

Run with `uvicorn --factory perpfactors.api:create_app`.
"""

import json
import os
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DEFAULT_SNAPSHOT = Path("serving/snapshot.json")
PORTFOLIO_SITE = "https://hamkhadafi.github.io"


class Signals(BaseModel):
    """Inputs behind a weight. Null when the coin lacks enough history or funding data."""

    weight: float = Field(description="Target share of equity. Negative means short.")
    volume_rank: int = Field(description="1 is the most traded coin that day.")
    funding_7d: float | None = Field(description="Mean daily funding paid by longs.")
    funding_14d: float | None
    funding_30d: float | None
    momentum_7d: float | None = Field(description="Return that skips the most recent day.")
    momentum_14d: float | None
    momentum_30d: float | None


class Position(Signals):
    symbol: str
    notional: float | None = Field(None, description="Weight times capital, when capital is given.")


class Portfolio(BaseModel):
    signal_date: date = Field(description="Signals use data up to 24:00 UTC on this day.")
    gross_exposure: float
    net_exposure: float
    positions: list[Position]


class CoinDay(Signals):
    signal_date: date


class CoinHistory(BaseModel):
    symbol: str
    days: list[CoinDay]


class Period(BaseModel):
    start: date
    end: date
    net_sharpe: float
    interval_low: float
    interval_high: float
    max_drawdown: float


class Results(BaseModel):
    verdict: Literal["unconfirmed"]
    trials: int
    development: Period
    holdout: Period


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    first_signal_date: date
    last_signal_date: date


def create_app(snapshot_path: Path | None = None) -> FastAPI:
    path = snapshot_path or Path(os.environ.get("SNAPSHOT_PATH", DEFAULT_SNAPSHOT))
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    days: dict[str, list[dict]] = snapshot["days"]
    first, last = min(days), max(days)

    app = FastAPI(
        title="Crypto perp factor portfolio",
        description=(
            "Target weights of a funding carry and momentum ensemble. The research verdict is "
            "unconfirmed, see /results. Research output, not investment advice."
        ),
        version="0.1.0",
    )
    app.add_middleware(CORSMiddleware, allow_origins=[PORTFOLIO_SITE], allow_methods=["GET"])

    @app.get("/health")
    def health() -> Health:
        return Health(first_signal_date=first, last_signal_date=last)

    @app.get("/portfolio")
    def portfolio(
        signal_date: Annotated[date | None, Query(description="Defaults to the latest.")] = None,
        capital: Annotated[float | None, Query(gt=0, le=1e9, description="Dollars.")] = None,
    ) -> Portfolio:
        """Non-zero target weights for one day, largest long first."""
        key = signal_date.isoformat() if signal_date else last
        if key not in days:
            raise HTTPException(404, f"No signals for {key}. Available: {first} to {last}.")
        rows = [row for row in days[key] if row["weight"]]
        return Portfolio(
            signal_date=key,
            gross_exposure=round(sum(abs(row["weight"]) for row in rows), 4),
            net_exposure=round(sum(row["weight"] for row in rows), 4) + 0.0,  # no "-0.0"
            positions=[
                Position(**row, notional=round(row["weight"] * capital, 2) if capital else None)
                for row in rows
            ],
        )

    @app.get("/coins/{symbol}")
    def coin(symbol: str) -> CoinHistory:
        """Signals and weights of one coin on every day it was in the universe."""
        wanted = symbol.upper()
        history = [
            CoinDay(signal_date=day, **row)
            for day, rows in days.items()
            for row in rows
            if row["symbol"] == wanted
        ]
        if not history:
            raise HTTPException(404, f"{wanted} was not in the universe from {first} to {last}.")
        return CoinHistory(symbol=wanted, days=history)

    @app.get("/results")
    def results() -> Results:
        """Backtest results with their uncertainty."""
        return Results(**snapshot["results"])

    return app
