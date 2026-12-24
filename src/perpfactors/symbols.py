"""Decide which contracts belong in a crypto-only universe.

The archive also holds tokenised stocks, ETFs, commodities and index contracts. They trade on
the same venue but have different drivers and weekend behaviour, so ranking them against
coins would contaminate every cross-sectional signal. `non_crypto.txt` is the reviewed
exclusion list. An entry like `MDT#2` excludes only the second contract listed under a ticker.
"""

import re
from functools import cache
from importlib.resources import files

_USDT_PERP = re.compile(r"^(?P<base>.+?)USDT(?:SETTLED)*(?P<version>#\d+)?$")


@cache
def non_crypto_bases() -> frozenset[str]:
    text = files("perpfactors").joinpath("non_crypto.txt").read_text(encoding="utf-8")
    # Only whole-line comments: "#" is also part of entries such as MDT#2.
    lines = (line for line in text.splitlines() if not line.startswith("#"))
    return frozenset(token for line in lines for token in line.split())


def base_asset(symbol: str) -> str | None:
    """Base asset of a USDT-margined perpetual, or None for any other contract."""
    match = _USDT_PERP.match(symbol)
    return match["base"] if match else None


def is_crypto_perp(symbol: str) -> bool:
    match = _USDT_PERP.match(symbol)
    if match is None:
        return False
    names = {match["base"], match["base"] + (match["version"] or "")}
    return names.isdisjoint(non_crypto_bases())
