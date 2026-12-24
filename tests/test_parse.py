import pandas as pd
import pytest

from conftest import make_zip, ms
from perpfactors.parse import KLINE_COLUMNS, daily_funding, parse_funding, parse_klines

ROW = f"{ms('2024-03-01')},1,2,0.5,1.5,10,{ms('2024-03-02') - 1},15,3,5,7,0\n"


@pytest.mark.parametrize("header", ["", ",".join(KLINE_COLUMNS) + "\n"])
def test_klines_parse_with_and_without_header(header):
    bars = parse_klines(make_zip(header + ROW))
    assert len(bars) == 1
    assert bars.loc[0, "date"] == pd.Timestamp("2024-03-01")
    assert bars.loc[0, "close"] == 1.5


def test_files_with_and_without_header_can_be_combined():
    header = ",".join(KLINE_COLUMNS) + "\n"
    bars = parse_klines(make_zip(ROW), make_zip(header + ROW.rstrip()), make_zip(ROW))
    assert bars["close"].tolist() == [1.5, 1.5, 1.5]


def test_funding_timestamp_jitter_is_removed():
    text = f"calc_time,funding_interval_hours,last_funding_rate\n{ms('2024-03-01') + 14},8,0.0001\n"
    assert parse_funding(make_zip(text)).loc[0, "time"] == pd.Timestamp("2024-03-01")


def test_midnight_funding_is_paid_by_the_previous_day_but_not_known_then():
    events = pd.DataFrame(
        {
            "time": pd.to_datetime(
                ["2024-03-01 00:00", "2024-03-01 08:00", "2024-03-01 16:00", "2024-03-02 00:00"]
            ),
            "rate": [1.0, 10.0, 100.0, 1000.0],
        }
    )
    daily = daily_funding(events).set_index("date")
    first = daily.loc["2024-03-01"]
    assert first["funding_paid"] == 1110.0
    assert first["funding_known"] == 111.0
    assert first["funding_events"] == 3
