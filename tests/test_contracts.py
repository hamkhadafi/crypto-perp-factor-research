import pandas as pd

from perpfactors.contracts import split_relistings


def bars(rows: list[tuple[str, float, float]]) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["date", "open", "close"])
    return frame.assign(date=pd.to_datetime(frame["date"]))


def test_open_that_ignores_previous_close_starts_a_new_contract():
    frame = split_relistings(
        bars([("2025-12-22", 0.60, 0.592), ("2025-12-23", 3.734, 3.629)]), "LITUSDT"
    )
    assert frame["symbol"].tolist() == ["LITUSDT", "LITUSDT#2"]


def test_genuine_crash_stays_one_contract():
    # LUNA: down 99%, but every open continues from the previous close.
    frame = split_relistings(
        bars([("2022-05-11", 17.506, 1.0902), ("2022-05-12", 1.09, 0.008)]), "LUNAUSDT"
    )
    assert frame["symbol"].unique().tolist() == ["LUNAUSDT"]


def test_long_silence_starts_a_new_contract_but_short_gap_does_not():
    frame = split_relistings(
        bars([("2024-01-01", 1, 1), ("2024-01-04", 1.2, 1.2), ("2024-06-01", 1.2, 1.2)]), "XUSDT"
    )
    assert frame["symbol"].tolist() == ["XUSDT", "XUSDT", "XUSDT#2"]
