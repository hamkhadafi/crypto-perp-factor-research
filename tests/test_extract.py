import pandas as pd

from conftest import make_zip, ms
from perpfactors.extract import load_bars, missing_days


def bar(day: str, close: float) -> str:
    return f"{ms(day)},1,1,1,{close},1,{ms(day) + 86_399_999},1,1,1,1,0\n"


def write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(make_zip(text))


def test_settled_and_daily_files_fill_holes_without_overriding_the_main_file(tmp_path):
    write(tmp_path / "klines/XUSDT/a.zip", bar("2024-01-01", 1.01) + bar("2024-01-04", 1.04))
    write(tmp_path / "klines/XUSDTSETTLED/a.zip", bar("2024-01-01", 9.0) + bar("2024-01-02", 1.02))
    holes = missing_days(load_bars("XUSDT", tmp_path), pd.Timestamp("2024-01-05"))
    assert holes == {"XUSDT": {"2024-01-03", "2024-01-05"}}

    write(tmp_path / "klines_daily/XUSDT/a.zip", bar("2024-01-03", 1.03))
    assert load_bars("XUSDT", tmp_path)["close"].tolist() == [1.01, 1.02, 1.03, 1.04]
