"""Signals known at the close of day D. Higher scores are expected to outperform."""

import pandas as pd

QUANTILE = 5
MIN_NAMES = 25


def _wide(panel: pd.DataFrame, column: str) -> pd.DataFrame:
    return panel.pivot(index="date", columns="symbol", values=column).asfreq("D")


def carry(panel: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """H1: low trailing funding scores high."""
    funding = _wide(panel, "funding_known").rolling(lookback, min_periods=lookback).mean()
    # Many coins share the default rate; rounding keeps rolling-sum noise from breaking those ties.
    return -funding.round(10)


def momentum(panel: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """H2: trailing return, skipping the most recent day."""
    close = _wide(panel, "close")
    return close.shift(1) / close.shift(1 + lookback) - 1


def restrict(score: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    """Blank out every score that is not a universe member on that day."""
    rank = universe.pivot(index="date", columns="symbol", values="volume_rank")
    return score.where(rank.reindex_like(score).notna())


def combine(scores: list[pd.DataFrame]) -> pd.DataFrame:
    """Average cross-sectional rank over coins that have every score."""
    complete = pd.concat([s.notna() for s in scores]).groupby(level=0).all()
    return sum(s.where(complete).rank(axis=1, pct=True) for s in scores) / len(scores)


def quintile_weights(score: pd.DataFrame) -> pd.DataFrame:
    """Dollar-neutral weights with gross exposure 1: long the top fifth, short the bottom fifth.

    Coins tied across a cutoff share the remaining slots, so results do not depend on column order.
    """
    names = score.notna().sum(axis=1)
    slots = names // QUANTILE
    low, high = score.rank(axis=1, method="min"), score.rank(axis=1, method="max")
    tied = high.sub(low) + 1

    first_long = low.clip(lower=names - slots + 1, axis=0)
    long = (high - first_long + 1).clip(lower=0) / tied
    last_short = high.clip(upper=slots, axis=0)
    short = (last_short - low + 1).clip(lower=0) / tied

    weights = (long - short).div(2 * slots, axis=0)
    return weights.where(names >= MIN_NAMES, 0.0).fillna(0.0)


def planned_trials(panel: pd.DataFrame, universe: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Scores of the 7 trials registered in docs/protocol.md."""
    lookbacks = (7, 14, 30)
    trials = {f"carry_{n}d": restrict(carry(panel, n), universe) for n in lookbacks}
    trials |= {f"momentum_{n}d": restrict(momentum(panel, n), universe) for n in lookbacks}
    trials["combo_14d"] = combine([trials["carry_14d"], trials["momentum_14d"]])
    return trials
