import pandas as pd

from perpfactors.panel import build_panel


def test_untraded_bars_are_dropped_and_funding_is_joined():
    bars = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-30", "2024-01-31", "2024-02-01"]),
            "open": 1.0,
            "high": 1.0,
            "low": 1.0,
            "close": 1.0,
            "quote_volume": [5.0, 5.0, 0.0],  # frozen price after a delisting
            "ticker": "XUSDT",
        }
    )
    funding = pd.DataFrame(
        {
            "time": pd.to_datetime(["2024-01-31 16:00", "2024-02-01 00:00"]),
            "rate": [0.01, 0.02],
            "ticker": "XUSDT",
        }
    )
    panel = build_panel(bars, funding).set_index("date")
    assert panel.index.max() == pd.Timestamp("2024-01-31")
    assert panel.loc["2024-01-31", "funding_paid"] == 0.03
    assert panel.loc["2024-01-31", "funding_known"] == 0.01
