"""Wide price, return and funding matrices shared by the IC study and the backtest."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Market:
    returns: pd.DataFrame  # open of the day to the next open, NaN when not traded
    funding: pd.DataFrame  # paid by longs who hold through the day
    volume_rank: pd.DataFrame  # NaN outside the universe


def build_market(panel: pd.DataFrame, universe: pd.DataFrame) -> Market:
    wide = {
        column: panel.pivot(index="date", columns="symbol", values=column).asfreq("D")
        for column in ("open", "close", "funding_paid")
    }
    # On a contract's last day there is no next open, so the position exits at the last close.
    exit_price = wide["open"].shift(-1).fillna(wide["close"])
    returns = exit_price / wide["open"] - 1
    rank = universe.pivot(index="date", columns="symbol", values="volume_rank")
    return Market(returns, wide["funding_paid"], rank.reindex_like(returns))


def forward_returns(returns: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Return over the `horizon` days after each date, entered at the next open.

    A contract that dies inside the window keeps its return up to the last trade.
    """
    growth = (1 + returns.fillna(0)).cumprod()
    forward = growth.shift(-horizon) / growth - 1
    tradable = returns.shift(-1).notna()
    return forward.where(tradable)
