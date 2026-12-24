import numpy as np
import pandas as pd
import pytest

from perpfactors.market import build_market, forward_returns

DATES = pd.date_range("2024-01-01", periods=4, freq="D")


def test_last_day_of_a_contract_exits_at_the_close():
    panel = pd.DataFrame(
        {
            "date": DATES[:2],
            "symbol": "X",
            "open": [100.0, 110.0],
            "close": [111.0, 55.0],
            "funding_paid": 0.0,
            "quote_volume": 1.0,
        }
    )
    universe = pd.DataFrame({"date": DATES[:1], "symbol": "X", "volume_rank": 1})
    returns = build_market(panel, universe).returns["X"]
    assert returns.tolist() == pytest.approx([0.10, -0.50])


def test_forward_return_starts_after_the_signal_day_and_keeps_a_collapse():
    returns = pd.DataFrame({"A": [0.9, 0.1, 0.1, 0.1], "B": [0.0, -0.5, np.nan, np.nan]}, DATES)
    forward = forward_returns(returns, 2)
    assert forward.loc[DATES[0], "A"] == pytest.approx(1.1**2 - 1)
    assert forward.loc[DATES[0], "B"] == pytest.approx(-0.5)
    assert np.isnan(forward.loc[DATES[1], "B"])
    assert forward.loc[DATES[2:], "A"].isna().all()
