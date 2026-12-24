import numpy as np
import pandas as pd
import pytest

from perpfactors.signals import carry, combine, momentum, quintile_weights

DATES = pd.date_range("2024-01-01", periods=60, freq="D")


@pytest.fixture
def prices() -> pd.DataFrame:
    rng = np.random.default_rng(1)
    frames = [
        pd.DataFrame(
            {
                "date": DATES,
                "symbol": f"C{i}",
                "close": 100 * np.exp(rng.normal(0, 0.05, len(DATES)).cumsum()),
                "funding_known": rng.normal(0, 1e-4, len(DATES)),
            }
        )
        for i in range(5)
    ]
    return pd.concat(frames, ignore_index=True)


@pytest.mark.parametrize("signal", [carry, momentum])
def test_signals_ignore_future_data(prices, signal):
    cutoff = DATES[40]
    shocked = prices.copy()
    shocked.loc[shocked["date"] > cutoff, ["close", "funding_known"]] *= 50
    pd.testing.assert_frame_equal(signal(prices, 14).loc[:cutoff], signal(shocked, 14).loc[:cutoff])


def test_momentum_skips_the_latest_day(prices):
    wide = prices.pivot(index="date", columns="symbol", values="close")
    score = momentum(prices, 7).loc[DATES[20], "C0"]
    assert score == pytest.approx(wide["C0"].iloc[19] / wide["C0"].iloc[12] - 1)


def test_carry_prefers_the_coin_with_lower_funding(prices):
    prices.loc[prices["symbol"] == "C3", "funding_known"] = -0.01
    assert carry(prices, 7).iloc[-1].idxmax() == "C3"


def row(values) -> pd.DataFrame:
    return pd.DataFrame([values], index=DATES[:1], dtype=float)


def test_quintile_weights_are_dollar_neutral_with_unit_gross():
    weights = quintile_weights(row(range(30))).iloc[0]
    assert (weights > 0).sum() == (weights < 0).sum() == 6
    assert weights.sum() == pytest.approx(0)
    assert weights.abs().sum() == pytest.approx(1)
    assert weights.iloc[-1] == pytest.approx(1 / 12)


def test_ties_at_the_cutoff_share_slots():
    # Five long slots: one clear winner, then ten coins tied for the other four.
    weights = quintile_weights(row([9.0] + [5.0] * 10 + list(np.linspace(0, 1, 14)))).iloc[0]
    assert weights.iloc[0] == pytest.approx(0.1)
    assert weights.iloc[1:11].tolist() == pytest.approx([0.04] * 10)
    assert weights.sum() == pytest.approx(0)


def test_too_few_names_means_no_position():
    assert quintile_weights(row(range(24))).abs().sum().sum() == 0


def test_combine_needs_every_score():
    combined = combine([row([1, 2, np.nan]), row([2, 1, 3])])
    assert combined.iloc[0, :2].tolist() == [0.75, 0.75]
    assert np.isnan(combined.iloc[0, 2])
