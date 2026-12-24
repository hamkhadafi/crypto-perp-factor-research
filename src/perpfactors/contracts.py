"""Separate different contracts that traded under the same ticker.

Exchanges reuse tickers: LITUSDT was Litentry until December 2025 and Lighter afterwards.
Joined naively, that shows up as a fake +500% day. Perpetuals trade around the clock, so the
open of a day practically equals the previous close (99.99% of days differ by less than 1.1%).
A larger break therefore marks a new contract, not a price move.
"""

import pandas as pd

MAX_OPEN_JUMP = 0.05
MAX_GAP_DAYS = 7


def split_relistings(bars: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Label bars with a contract id: `LITUSDT`, then `LITUSDT#2` after a relisting."""
    bars = bars.sort_values("date", ignore_index=True)
    gap = bars["date"].diff().dt.days
    jump = (bars["open"] / bars["close"].shift() - 1).abs()
    relisted = gap.gt(MAX_GAP_DAYS) | (gap.eq(1) & jump.gt(MAX_OPEN_JUMP))
    version = relisted.cumsum() + 1
    return bars.assign(symbol=[symbol if v == 1 else f"{symbol}#{v}" for v in version])
