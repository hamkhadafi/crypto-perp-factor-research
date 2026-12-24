"""Turn raw archive zips into tidy frames. Pure functions, no network."""

import io
import zipfile

import pandas as pd

KLINE_COLUMNS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
]
FUNDING_COLUMNS = ["calc_time", "funding_interval_hours", "last_funding_rate"]


def _rows(payload: bytes, columns: list[str]) -> bytes:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        text = archive.read(archive.namelist()[0])
    # Some files have a header row and some, mostly older ones, do not.
    if text.startswith(columns[0].encode()):
        text = text.partition(b"\n")[2]
    return text.rstrip() + b"\n"


def _read_csv(payloads: tuple[bytes, ...], columns: list[str]) -> pd.DataFrame:
    # One read_csv call per contract instead of one per file: about 25 files each.
    text = b"".join(_rows(payload, columns) for payload in payloads)
    return pd.read_csv(io.BytesIO(text), names=columns, header=None)


def parse_klines(*payloads: bytes) -> pd.DataFrame:
    """Daily bars. `date` is the UTC day the bar covers, [00:00, 24:00)."""
    raw = _read_csv(payloads, KLINE_COLUMNS)
    return pd.DataFrame(
        {
            "date": pd.to_datetime(raw["open_time"], unit="ms").dt.normalize(),
            "open": raw["open"].astype(float),
            "high": raw["high"].astype(float),
            "low": raw["low"].astype(float),
            "close": raw["close"].astype(float),
            "quote_volume": raw["quote_volume"].astype(float),
        }
    )


def parse_funding(*payloads: bytes) -> pd.DataFrame:
    """Funding events. Timestamps carry a few ms of jitter, so round to the minute."""
    raw = _read_csv(payloads, FUNDING_COLUMNS)
    return pd.DataFrame(
        {
            "time": pd.to_datetime(raw["calc_time"], unit="ms").dt.round("min"),
            "rate": raw["last_funding_rate"].astype(float),
        }
    )


def daily_funding(events: pd.DataFrame) -> pd.DataFrame:
    """Aggregate funding events to days under two different clocks.

    A payment stamped 00:00 on day D+1 is owed by whoever held the position through day D,
    but a signal formed at the close of day D could not rely on it. Mixing the two is a
    subtle look-ahead, so both are kept:

    - funding_paid:  events in (D 00:00, D+1 00:00], for PnL of a position held over day D
    - funding_known: events in [D 00:00, D+1 00:00), for signals formed at the close of D
    """
    day = pd.Timedelta("1D")
    paid = events.groupby(events["time"].dt.ceil("D") - day)["rate"].sum()
    known = events.groupby(events["time"].dt.floor("D"))["rate"].agg(["sum", "size"])
    out = pd.DataFrame(
        {"funding_paid": paid, "funding_known": known["sum"], "funding_events": known["size"]}
    )
    out.index.name = "date"
    return out.reset_index()
