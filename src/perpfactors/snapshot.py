"""Freeze recent signals and results into one JSON file for the API.

The API image then needs neither the raw archive nor pandas.
"""

import json
from pathlib import Path

import pandas as pd

from perpfactors.config import DEV_END, DEV_START, HOLDOUT_END
from perpfactors.research import ENSEMBLE, registered_specs
from perpfactors.signals import planned_trials
from perpfactors.stats import max_drawdown, sharpe, sharpe_interval

DAYS = 90
WARM_UP = pd.Timedelta("60D")


def _positions(panel: pd.DataFrame, universe: pd.DataFrame) -> dict[str, list[dict]]:
    end = universe["date"].max()
    recent = panel[panel["date"] > end - pd.Timedelta(f"{DAYS}D") - WARM_UP]
    scores = planned_trials(recent, universe[universe["date"].isin(recent["date"].unique())])
    ensemble = registered_specs(scores)[-1]

    table = universe[universe["date"] > end - pd.Timedelta(f"{DAYS}D")]
    table = table.set_index(["date", "symbol"])[["volume_rank"]]
    table["weight"] = ensemble.weights.stack()
    for days in (7, 14, 30):
        table[f"funding_{days}d"] = -scores[f"carry_{days}d"].stack()
        table[f"momentum_{days}d"] = scores[f"momentum_{days}d"].stack()

    days = {}
    for date, group in table.reset_index().sort_values("weight", ascending=False).groupby("date"):
        rows = group.drop(columns="date").to_dict("records")
        days[f"{date:%Y-%m-%d}"] = [{k: _clean(v) for k, v in row.items()} for row in rows]
    return days


def _clean(value: object) -> object:
    if isinstance(value, float):
        return None if pd.isna(value) else round(value, 6)
    return value


def _period(net: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> dict:
    low, high = sharpe_interval(net)
    return {
        "start": f"{start:%Y-%m-%d}",
        "end": f"{end:%Y-%m-%d}",
        "net_sharpe": round(sharpe(net), 2),
        "interval_low": round(low, 2),
        "interval_high": round(high, 2),
        "max_drawdown": round(max_drawdown(net), 3),
    }


def build_snapshot(
    panel: pd.DataFrame, universe: pd.DataFrame, development: pd.DataFrame, holdout: pd.Series
) -> dict:
    # The holdout report includes the signal day, when nothing was held yet.
    holdout = pd.concat([pd.Series({DEV_END: 0.0}), holdout])
    return {
        "days": _positions(panel, universe),
        "results": {
            "verdict": "unconfirmed",
            "trials": len(development.columns),
            "development": _period(development[ENSEMBLE], DEV_START, DEV_END),
            "holdout": _period(holdout, DEV_END + pd.Timedelta("1D"), HOLDOUT_END),
        },
    }


def write_snapshot(snapshot: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(snapshot, separators=(",", ":"), ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
