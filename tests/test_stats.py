import numpy as np
import pandas as pd
import pytest

from perpfactors.ic import daily_ic
from perpfactors.stats import max_drawdown, newey_west_t, sharpe, sharpe_interval


def test_newey_west_without_lags_is_the_plain_t_statistic():
    x = pd.Series([1.0, 2.0, 3.0, 4.0])
    assert newey_west_t(x, 0) == pytest.approx(2.5 / (x.std(ddof=0) / 2))


def test_newey_west_penalises_persistence():
    noise = np.random.default_rng(0).normal(0.1, 1, 500)
    persistent = pd.Series(np.repeat(noise, 7))
    assert newey_west_t(persistent, 7) < 0.6 * newey_west_t(persistent, 0)


def test_interval_contains_the_estimate_and_is_reproducible():
    x = pd.Series(np.random.default_rng(0).normal(0.001, 0.01, 1000))
    low, high = sharpe_interval(x)
    assert low < sharpe(x) < high
    assert (low, high) == sharpe_interval(x)


def test_drawdown_counts_a_loss_on_the_first_day():
    assert max_drawdown(pd.Series([-0.1, 0.05])) == pytest.approx(-0.1)


def test_ic_is_one_for_a_perfect_ordering():
    values = pd.DataFrame([np.arange(30.0)])
    assert daily_ic(values, values**3).iloc[0] == pytest.approx(1)
    assert daily_ic(values, -values).iloc[0] == pytest.approx(-1)
