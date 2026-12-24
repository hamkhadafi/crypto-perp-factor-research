"""Separate different contracts that traded under the same ticker.

LITUSDT switched to another coin in December 2025, which looks like a +513% day if joined.
Perpetuals trade around the clock, so the open sits within 1.1% of the previous close on 99.99% of
days. A larger break marks a new contract, not a price move.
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
