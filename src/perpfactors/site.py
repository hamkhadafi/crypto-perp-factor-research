"""Export the numbers behind the results page to site/data.json."""

import json
from pathlib import Path

import pandas as pd

from perpfactors.backtest import run_backtest
from perpfactors.config import DEV_END, DEV_START
from perpfactors.market import build_market
from perpfactors.report import run_checks
from perpfactors.research import ENSEMBLE, Study, development_data
from perpfactors.signals import planned_trials, quintile_weights

COIN = "MYXUSDT"
CARRY = ("carry_7d", "carry_14d", "carry_30d")
CARRY_WINDOW = pd.Timestamp("2025-06-01")


def _growth(net: pd.Series) -> list[float]:
    return [round(value, 4) for value in (1 + net).cumprod()]


def _dates(index: pd.DatetimeIndex) -> list[str]:
    return [f"{day:%Y-%m-%d}" for day in index]


def carry_with_and_without_coin(panel: pd.DataFrame, universe: pd.DataFrame) -> dict:
    """Growth of the three carry lookbacks, and again with one coin's PnL removed."""
    panel, universe = development_data(panel, universe)
    panel = panel[panel["symbol"].isin(universe["symbol"].unique())]
    scores = planned_trials(panel, universe)
    market = build_market(panel, universe).since(DEV_START)
    out: dict = {"with": {}, "without": {}}
    for name in CARRY:
        result = run_backtest(quintile_weights(scores[name].loc[DEV_START:]), market)
        net = result.daily["net"].loc[CARRY_WINDOW:]
        out["with"][name] = _growth(net)
        out["without"][name] = _growth(net - result.by_coin[COIN].loc[CARRY_WINDOW:])
    out["dates"] = _dates(net.index)
    return out


def _sources(daily: pd.DataFrame, years: float) -> dict[str, float]:
    total = daily[["price", "funding", "cost"]].sum() / years
    return {
        "price": round(total["price"], 3),
        "funding": round(total["funding"], 3),
        "costs": round(-total["cost"], 3),
    }


def build_site_data(study: Study, carry: dict, holdout: pd.DataFrame) -> dict:
    known = study.trials[ENSEMBLE].daily
    net = pd.concat([known["net"], holdout["net"]])
    log = run_checks(study).walk_forward_log
    return {
        "equity": {
            "dates": _dates(net.index),
            "growth": _growth(net),
            "frozen": f"{DEV_END:%Y-%m-%d}",
        },
        "carry": carry,
        "walk_forward": [
            {
                "start": f"{row.start:%Y-%m-%d}",
                "pick": row.choice.removesuffix("_trim"),
                "before": round(row.sharpe_before, 2),
                "after": round(row.sharpe_after, 2),
            }
            for row in log.itertuples()
        ],
        "sources": {
            "known": _sources(known, len(known) / 365),
            "sealed": _sources(holdout, len(holdout) / 365),
        },
        "capacity": [
            {"capital": capital, "sharpe": round(value, 2)}
            for capital, value in study.capacity.items()
        ],
    }


def write_site_data(data: dict, path: Path) -> None:
    text = json.dumps(data, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
