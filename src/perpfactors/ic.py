"""Rank information coefficient: does the score order future returns?"""

import pandas as pd

from perpfactors.market import forward_returns
from perpfactors.signals import MIN_NAMES
from perpfactors.stats import newey_west_t

HORIZONS = (1, 3, 7, 14, 28)


def daily_ic(score: pd.DataFrame, forward: pd.DataFrame) -> pd.Series:
    """Spearman correlation per day over coins that have both values."""
    both = score.notna() & forward.notna()
    ranks = (score.where(both).rank(axis=1), forward.where(both).rank(axis=1))
    ic = ranks[0].corrwith(ranks[1], axis=1)
    return ic.where(both.sum(axis=1) >= MIN_NAMES).dropna()


def ic_decay(score: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    """Mean IC and t-statistic per horizon. Lags equal the overlap between return windows."""
    rows = []
    for horizon in HORIZONS:
        ic = daily_ic(score, forward_returns(returns, horizon))
        rows.append({"horizon": horizon, "mean_ic": ic.mean(), "t_stat": newey_west_t(ic, horizon)})
    return pd.DataFrame(rows).set_index("horizon")
