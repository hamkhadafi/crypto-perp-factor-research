import pandas as pd

from perpfactors.universe import UniverseRules, build_universe

RULES = UniverseRules(top_n=2, volume_window=30, min_history=60, min_quote_volume=1e6)


def members(universe: pd.DataFrame, date: str) -> list[str]:
    return universe.loc[universe["date"] == date, "symbol"].tolist()


def test_keeps_top_n_by_liquidity_after_warmup(panel):
    universe = build_universe(panel, RULES)
    assert universe["date"].min() == pd.Timestamp("2024-02-29")  # the 60th day
    assert members(universe, "2024-04-01") == ["AUSDT", "BUSDT"]


def test_future_data_never_changes_past_membership(panel):
    cutoff = pd.Timestamp("2024-03-15")
    future = panel["date"] > cutoff
    shocked = panel.copy()
    shocked.loc[future & (shocked["symbol"] == "CUSDT"), "quote_volume"] = 1e12

    past = build_universe(panel[~future], RULES)
    full = build_universe(shocked, RULES)
    pd.testing.assert_frame_equal(past, full[full["date"] <= cutoff].reset_index(drop=True))


def test_delisted_coin_is_member_until_its_last_bar(panel):
    died = pd.Timestamp("2024-03-20")
    alive = panel[(panel["symbol"] != "AUSDT") | (panel["date"] <= died)]
    universe = build_universe(alive, RULES)
    assert "AUSDT" in members(universe, "2024-03-20")
    assert members(universe, "2024-03-21") == ["BUSDT", "CUSDT"]


def test_halted_coin_is_not_tradable(panel):
    halted = (panel["symbol"] == "AUSDT") & (panel["date"] == "2024-04-01")
    panel.loc[halted, "quote_volume"] = 0.0
    assert "AUSDT" not in members(build_universe(panel, RULES), "2024-04-01")
