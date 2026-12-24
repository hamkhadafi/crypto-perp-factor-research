"""Read raw zips into two tidy tables, bars and funding events, keyed by ticker.

This is the slow step (tens of thousands of small files), so its output is cached and all
modelling choices happen later, in `panel.py`.
"""

import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import pandas as pd

from perpfactors.parse import parse_funding, parse_klines


def _payloads(raw: Path, kinds: tuple[str, ...], ticker: str) -> list[bytes]:
    # When a contract is replaced, the archive moves part of the old one to a SETTLED folder.
    aliases = [ticker, f"{ticker}SETTLED", f"{ticker}SETTLEDSETTLED"]
    folders = [raw / kind / alias for alias in aliases for kind in kinds]
    return [path.read_bytes() for folder in folders for path in sorted(folder.glob("*.zip"))]


def load_bars(ticker: str, raw: Path) -> pd.DataFrame:
    """All bars of a ticker. On overlapping days the monthly file of the main folder wins."""
    payloads = _payloads(raw, ("klines", "klines_daily"), ticker)
    if not payloads:
        return pd.DataFrame()
    bars = parse_klines(*payloads).drop_duplicates("date", keep="first")
    return bars.sort_values("date", ignore_index=True).assign(ticker=ticker)


def load_funding(ticker: str, raw: Path) -> pd.DataFrame:
    payloads = _payloads(raw, ("fundingRate",), ticker)
    if not payloads:
        return pd.DataFrame()
    events = parse_funding(*payloads).drop_duplicates("time", keep="first")
    return events.sort_values("time", ignore_index=True).assign(ticker=ticker)


def load_many(
    loader: Callable[..., pd.DataFrame], tickers: Iterable[str], raw: Path
) -> pd.DataFrame:
    workers = min(8, max(1, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        frames = pool.map(partial(loader, raw=raw), tickers, chunksize=8)
        return pd.concat([f for f in frames if not f.empty], ignore_index=True)


def missing_days(bars: pd.DataFrame, end: pd.Timestamp) -> dict[str, set[str]]:
    """Days without a bar between a ticker's first bar and `end`, as YYYY-MM-DD."""
    missing = {}
    for ticker, dates in bars.groupby("ticker")["date"]:
        holes = pd.date_range(dates.min(), end, freq="D").difference(dates)
        if len(holes):
            missing[ticker] = set(holes.strftime("%Y-%m-%d"))
    return missing
