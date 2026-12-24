import pytest

from perpfactors.symbols import base_asset, is_crypto_perp


@pytest.mark.parametrize(
    ("symbol", "base"),
    [
        ("BTCUSDT", "BTC"),
        ("SXPUSDTSETTLED", "SXP"),
        ("AERGOUSDTSETTLEDSETTLED", "AERGO"),
        ("BTCUSDT_240329", None),
        ("BTCUSDC", None),
        ("ETHBTC", None),
    ],
)
def test_base_asset(symbol, base):
    assert base_asset(symbol) == base


@pytest.mark.parametrize("symbol", ["AAPLUSDT", "TSLAUSDT", "XAUUSDT", "BTCDOMUSDT"])
def test_stocks_metals_and_indices_are_excluded(symbol):
    assert not is_crypto_perp(symbol)


@pytest.mark.parametrize("symbol", ["BTCUSDT", "LUNAUSDT", "1000PEPEUSDT", "SXPUSDTSETTLED"])
def test_coins_are_kept_even_when_delisted(symbol):
    assert is_crypto_perp(symbol)


def test_reused_ticker_is_excluded_only_after_the_relisting():
    assert is_crypto_perp("MDTUSDT")
    assert not is_crypto_perp("MDTUSDT#2")
