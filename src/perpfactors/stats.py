"""Statistics for autocorrelated daily series."""

import numpy as np
import pandas as pd

DAYS_PER_YEAR = 365


def newey_west_t(series: pd.Series, lags: int) -> float:
    """t-statistic of the mean with Bartlett-weighted autocovariances."""
    x = series.dropna().to_numpy()
    centred = x - x.mean()
    variance = centred @ centred / len(x)
    for lag in range(1, lags + 1):
        weight = 1 - lag / (lags + 1)
        variance += 2 * weight * (centred[lag:] @ centred[:-lag]) / len(x)
    return float(x.mean() / np.sqrt(variance / len(x)))


def sharpe(returns: pd.Series | np.ndarray) -> float:
    values = np.asarray(returns)
    return float(values.mean() / values.std(ddof=1) * np.sqrt(DAYS_PER_YEAR))


def sharpe_interval(
    returns: pd.Series, block: int = 30, draws: int = 2000, seed: int = 0
) -> tuple[float, float]:
    """95% interval from a circular block bootstrap, which keeps short-term dependence."""
    x = returns.to_numpy()
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(x), size=(draws, -(-len(x) // block)))
    index = (starts[:, :, None] + np.arange(block)) % len(x)
    samples = x[index.reshape(draws, -1)[:, : len(x)]]
    ratios = samples.mean(axis=1) / samples.std(axis=1, ddof=1) * np.sqrt(DAYS_PER_YEAR)
    low, high = np.percentile(ratios, [2.5, 97.5])
    return float(low), float(high)


def max_drawdown(returns: pd.Series) -> float:
    equity = (1 + returns).cumprod()
    return float((equity / equity.cummax().clip(lower=1) - 1).min())


def beta(returns: pd.Series, benchmark: pd.Series) -> float:
    joined = pd.concat([returns, benchmark], axis=1).dropna()
    return float(joined.cov().iloc[0, 1] / joined.iloc[:, 1].var())
