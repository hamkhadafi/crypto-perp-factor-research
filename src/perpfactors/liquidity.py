"""Measure spread and depth from order book archives, around the time the strategy trades.

Quote files run to 200 MB per coin and day. Only the first part is requested, which covers the
minutes after 00:00 UTC.
"""

import io
import struct
import zlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from perpfactors.archive import DAILY, FILE_URL, download_prefix

QUOTE_BYTES = 120_000
DEPTH_BYTES = 80_000
WINDOW = pd.Timedelta("1h")
# The fifth of the month avoids month-end flows. Quotes exist from May 2023 to March 2024 only.
QUOTE_DAYS = pd.date_range("2023-06-01", "2024-03-01", freq="MS") + pd.Timedelta("4D")
DEPTH_DAYS = pd.date_range("2023-01-01", "2025-11-01", freq="2MS") + pd.Timedelta("4D")


def inflate_prefix(data: bytes) -> bytes:
    """Decompress the start of a single-file zip and drop the last, possibly cut, line."""
    name_length, extra_length = struct.unpack("<HH", data[26:30])
    text = zlib.decompressobj(-15).decompress(data[30 + name_length + extra_length :])
    return text[: text.rfind(b"\n") + 1]


def half_spread_bps(csv: bytes) -> float:
    """Time-weighted half spread over the first hour of quotes."""
    quotes = pd.read_csv(io.BytesIO(csv))
    time = pd.to_datetime(quotes["transaction_time"], unit="ms")
    quotes = quotes[time < time.iloc[0].normalize() + WINDOW]
    bid, ask = quotes["best_bid_price"], quotes["best_ask_price"]
    spread = (ask - bid) / (ask + bid) * 1e4
    seconds = quotes["transaction_time"].diff().shift(-1).fillna(0)
    return float(np.average(spread, weights=seconds))


def depth_within_1pct(csv: bytes) -> float:
    """Median dollar depth within 1% of the mid price, thinner side, first hour."""
    book = pd.read_csv(io.BytesIO(csv), parse_dates=["timestamp"])
    book = book[book["timestamp"] < book["timestamp"].iloc[0].normalize() + WINDOW]
    sides = book[book["percentage"].abs() == 1].pivot_table(
        index="timestamp", columns="percentage", values="notional"
    )
    return float(sides.min(axis=1).median())


def sample(universe: pd.DataFrame, kind: str, days: pd.DatetimeIndex, cache: Path) -> pd.DataFrame:
    """Measure every universe member on the given days. Missing files are skipped.

    Prefixes are kept in `cache`, so an interrupted run resumes.
    """
    measure: Callable[[bytes], float]
    size, measure = {
        "bookTicker": (QUOTE_BYTES, half_spread_bps),
        "bookDepth": (DEPTH_BYTES, depth_within_1pct),
    }[kind]
    members = universe[universe["date"].isin(days)].copy()

    def one(symbol: str, date: pd.Timestamp) -> float:
        ticker = symbol.split("#")[0]
        name = f"{ticker}-{kind}-{date:%Y-%m-%d}.zip"
        stored = cache / kind / f"{name}.part"
        if not stored.exists():
            data = download_prefix(f"{FILE_URL}/{DAILY}/{kind}/{ticker}/{name}", size)
            stored.write_bytes(data or b"")
        data = stored.read_bytes()
        return measure(inflate_prefix(data)) if data else float("nan")

    (cache / kind).mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(8) as pool:
        members[kind] = list(pool.map(one, members["symbol"], members["date"]))
    return members.dropna(subset=[kind]).reset_index(drop=True)
