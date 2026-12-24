"""Corrections for having tried several strategies."""

from dataclasses import dataclass
from itertools import combinations
from statistics import NormalDist

import numpy as np
import pandas as pd

from perpfactors.stats import sharpe

EULER_GAMMA = 0.5772156649
_normal = NormalDist()


def expected_best_sharpe(trial_sharpes: np.ndarray, trials: int) -> float:
    """Sharpe ratio the best of `trials` skill-less strategies would reach by luck."""
    luck = (1 - EULER_GAMMA) * _normal.inv_cdf(1 - 1 / trials)
    luck += EULER_GAMMA * _normal.inv_cdf(1 - 1 / (trials * np.e))
    return float(np.std(trial_sharpes, ddof=1) * luck)


def deflated_sharpe(returns: pd.Series, trial_sharpes: np.ndarray, trials: int) -> float:
    """Probability that the true Sharpe ratio beats that lucky benchmark.

    Bailey and Lopez de Prado (2014). All Sharpe ratios are per day, not annualised.
    """
    ratio = returns.mean() / returns.std(ddof=1)
    benchmark = expected_best_sharpe(trial_sharpes, trials)
    kurtosis = returns.kurt() + 3
    spread = np.sqrt(1 - returns.skew() * ratio + (kurtosis - 1) / 4 * ratio**2)
    return _normal.cdf((ratio - benchmark) * np.sqrt(len(returns) - 1) / spread)


@dataclass(frozen=True)
class Overfitting:
    probability: float
    median_selected_sharpe: float  # annualised, on the half not used for selection


def backtest_overfitting(returns: pd.DataFrame, blocks: int = 16) -> Overfitting:
    """Combinatorially symmetric cross-validation, Bailey et al. (2017).

    For every way to split the blocks in half, pick the best strategy on one half and see where it
    ranks on the other. The probability is how often it lands in the bottom half.
    """
    x = returns.to_numpy()
    x = x[: len(x) // blocks * blocks].reshape(blocks, -1, x.shape[1])
    sums, squares, count = x.sum(axis=1), (x**2).sum(axis=1), x.shape[1] * blocks // 2

    picks = list(combinations(range(blocks), blocks // 2))
    chosen = np.zeros((len(picks), blocks))
    np.put_along_axis(chosen, np.array(picks), 1, axis=1)

    def sharpes(mask: np.ndarray) -> np.ndarray:
        mean = mask @ sums / count
        return mean / np.sqrt(mask @ squares / count - mean**2)

    best = sharpes(chosen).argmax(axis=1)
    outside = sharpes(1 - chosen)
    selected = np.take_along_axis(outside, best[:, None], axis=1)
    rank = (outside <= selected).sum(axis=1) / (x.shape[2] + 1)
    return Overfitting(
        probability=float((rank <= 0.5).mean()),
        median_selected_sharpe=float(np.median(selected) * np.sqrt(365)),
    )


def walk_forward(
    returns: pd.DataFrame, start: pd.Timestamp, months: int = 6, embargo: int = 7
) -> tuple[pd.Series, pd.DataFrame]:
    """Repeatedly pick the best strategy on the past and hold it for the next period."""
    pieces, log = [], []
    begin = start
    while begin <= returns.index[-1]:
        end = begin + pd.DateOffset(months=months)
        past = returns[returns.index < begin - pd.Timedelta(f"{embargo}D")]
        future = returns[(returns.index >= begin) & (returns.index < end)]
        choice = past.apply(sharpe).idxmax()
        pieces.append(future[choice])
        log.append(
            {
                "start": begin,
                "choice": choice,
                "sharpe_before": sharpe(past[choice]),
                "sharpe_after": sharpe(future[choice]),
            }
        )
        begin = end
    return pd.concat(pieces), pd.DataFrame(log)
