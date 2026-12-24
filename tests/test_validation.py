import numpy as np
import pandas as pd
import pytest

from perpfactors.validation import (
    backtest_overfitting,
    deflated_sharpe,
    expected_best_sharpe,
    walk_forward,
)

DATES = pd.date_range("2020-01-01", periods=1600, freq="D")


def noise(names: int, seed: int = 0) -> pd.DataFrame:
    draws = np.random.default_rng(seed).normal(0, 0.01, (len(DATES), names))
    return pd.DataFrame(draws, DATES, [f"s{i}" for i in range(names)])


def test_lucky_benchmark_matches_simulation():
    draws = np.random.default_rng(0).normal(0, 0.03, (20_000, 15))
    expected = expected_best_sharpe(np.array([0.03, -0.03]) / np.sqrt(2), 15)
    assert expected == pytest.approx(draws.max(axis=1).mean(), rel=0.03)


def test_deflated_sharpe_falls_as_trials_grow():
    returns = noise(1)["s0"] + 0.0007
    sharpes = np.random.default_rng(1).normal(0, 0.02, 15)
    few, many = (deflated_sharpe(returns, sharpes, n) for n in (2, 200))
    assert 0 < many < few < 1


def test_overfitting_is_a_coin_flip_for_noise_and_rare_for_real_skill():
    random = [backtest_overfitting(noise(14, seed)).probability for seed in range(20)]
    assert np.mean(random) == pytest.approx(0.5, abs=0.15)
    skilled = noise(14)
    skilled["s3"] += 0.003
    assert backtest_overfitting(skilled).probability < 0.01


def test_walk_forward_never_uses_the_period_it_trades():
    returns = noise(3)
    start = DATES[800]
    _, before = walk_forward(returns, start)
    returns.loc[start:, "s1"] += 1.0
    _, after = walk_forward(returns, start)
    assert before.loc[0, "choice"] == after.loc[0, "choice"]
    assert after.loc[1:, "choice"].eq("s1").all()
