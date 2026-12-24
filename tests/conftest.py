import io
import zipfile

import pandas as pd
import pytest


def make_zip(text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data.csv", text)
    return buffer.getvalue()


def ms(timestamp: str) -> int:
    return int(pd.Timestamp(timestamp).timestamp() * 1000)


@pytest.fixture
def panel() -> pd.DataFrame:
    """Three coins over 100 days; volume makes A > B > C."""
    dates = pd.date_range("2024-01-01", periods=100, freq="D")
    rows = [
        {"date": d, "symbol": s, "quote_volume": v}
        for s, v in {"AUSDT": 3e7, "BUSDT": 2e7, "CUSDT": 1e7}.items()
        for d in dates
    ]
    return pd.DataFrame(rows)
