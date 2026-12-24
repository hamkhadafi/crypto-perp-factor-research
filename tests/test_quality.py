import pandas as pd
import pytest

from perpfactors.quality import symbol_summary


@pytest.fixture
def bars() -> pd.DataFrame:
    dates = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-04"])  # 3 January is missing
    return pd.DataFrame(
        {
            "date": dates,
            "symbol": "XUSDT",
            "open": [1.0, 1.0, 1.0],
            "high": [2.0, 2.0, 0.5],  # last high is below the open
            "low": [0.5, 0.5, 0.4],
            "close": [1.0, 2.0, 1.0],
            "quote_volume": [10.0, 10.0, 10.0],
            "funding_known": [0.0, None, 0.0],
        }
    )


def test_summary_counts_each_defect(bars):
    row = symbol_summary(bars).loc["XUSDT"]
    assert row["missing_days"] == 1
    assert row["broken_bars"] == 1
    assert row["missing_funding"] == 1
    assert row["best_day"] == 1.0
    assert row["worst_day"] == -0.5
