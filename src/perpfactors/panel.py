"""Turn extracted bars and funding events into one clean (date, symbol) panel."""

import pandas as pd

from perpfactors.contracts import split_relistings
from perpfactors.parse import daily_funding
from perpfactors.symbols import is_crypto_perp


def build_panel(bars: pd.DataFrame, funding: pd.DataFrame) -> pd.DataFrame:
    """One row per contract and traded day.

    Bars without volume are dropped. The exchange keeps publishing them at a frozen price after
    a halt or delisting, and they would look like a calm asset instead of an untradable one.
    """
    traded = bars[bars["quote_volume"] > 0]
    contracts = [
        split_relistings(group.drop(columns="ticker"), ticker).assign(ticker=ticker)
        for ticker, group in traded.groupby("ticker")
    ]
    daily = [
        daily_funding(group).assign(ticker=ticker) for ticker, group in funding.groupby("ticker")
    ]
    panel = pd.concat(contracts, ignore_index=True).merge(
        pd.concat(daily, ignore_index=True),
        on=["ticker", "date"],
        how="left",
        validate="one_to_one",
    )
    panel = panel[panel["symbol"].map(is_crypto_perp)]
    return panel.sort_values(["date", "symbol"], ignore_index=True)
