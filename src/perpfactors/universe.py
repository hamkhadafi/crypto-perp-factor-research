"""Point-in-time investable universe.

Membership on day D uses only bars up to and including D. Choosing coins by today's
liquidity would silently drop everything that collapsed, which is survivorship bias.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class UniverseRules:
    top_n: int = 50
    volume_window: int = 30
    min_history: int = 60
    min_quote_volume: float = 5e6


def build_universe(panel: pd.DataFrame, rules: UniverseRules | None = None) -> pd.DataFrame:
    """Return (date, symbol, volume_rank, median_quote_volume) for every member and day."""
    rules = rules or UniverseRules()
    volume = panel.pivot(index="date", columns="symbol", values="quote_volume")
    volume = volume.asfreq("D")

    traded = volume.gt(0)
    history = traded.cumsum()
    # min_periods equals the window: a coin needs a full window of bars, gaps disqualify it.
    liquidity = volume.rolling(rules.volume_window, min_periods=rules.volume_window).median()

    eligible = traded & history.ge(rules.min_history) & liquidity.ge(rules.min_quote_volume)
    rank = liquidity.where(eligible).rank(axis=1, ascending=False, method="first")

    members = pd.DataFrame(
        {"volume_rank": rank.stack(), "median_quote_volume": liquidity.stack()}
    ).dropna()
    members = members[members["volume_rank"] <= rules.top_n].reset_index()
    return members.astype({"volume_rank": int}).sort_values(
        ["date", "volume_rank"], ignore_index=True
    )
