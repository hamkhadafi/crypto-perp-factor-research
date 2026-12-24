"""Run every registered trial on the development period."""

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import pandas as pd

from perpfactors.backtest import TRIM, Costs, run_backtest
from perpfactors.config import DEV_END, DEV_START
from perpfactors.ic import ic_decay
from perpfactors.market import Market, build_market
from perpfactors.signals import planned_trials, quintile_weights
from perpfactors.stats import DAYS_PER_YEAR, beta, max_drawdown, sharpe, sharpe_interval

ENSEMBLE = "ensemble_trim"
CAPITALS = (1e5, 1e6, 3e6, 1e7, 3e7, 1e8)


@dataclass(frozen=True)
class Spec:
    name: str
    weights: pd.DataFrame
    trim: float | None = None


@dataclass(frozen=True)
class TrialResult:
    summary: dict[str, float | str]
    daily: pd.DataFrame


@dataclass(frozen=True)
class Study:
    trials: dict[str, TrialResult]
    ic: dict[str, pd.DataFrame]
    capacity: pd.Series

    @property
    def net(self) -> pd.DataFrame:
        return pd.DataFrame({name: r.daily["net"] for name, r in self.trials.items()})


def development_data(
    panel: pd.DataFrame, universe: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop the holdout before anything is computed."""
    return panel[panel["date"] <= DEV_END], universe[universe["date"] <= DEV_END]


def registered_specs(scores: dict[str, pd.DataFrame]) -> list[Spec]:
    """Trials 1 to 15 in the order of the log in docs/protocol.md."""
    weights = {name: quintile_weights(score) for name, score in scores.items()}
    plain = [Spec(name, w) for name, w in weights.items()]
    trimmed = [Spec(f"{name}_trim", w, TRIM) for name, w in weights.items()]
    return [*plain, *trimmed, Spec(ENSEMBLE, sum(weights.values()) / len(weights), TRIM)]


def evaluate(spec: Spec, market: Market) -> TrialResult:
    base = run_backtest(spec.weights, market, trim=spec.trim)
    stress = run_backtest(spec.weights, market, Costs().doubled_slippage(), trim=spec.trim)
    delayed = run_backtest(spec.weights, market, delay=1, trim=spec.trim)

    daily, net = base.daily, base.daily["net"]
    low, high = sharpe_interval(net)
    weekday = [sharpe(daily[f"net_{day}"]) for day in range(7)]
    exposure = spec.weights.shift(1).abs()
    unknown = exposure.where(market.funding.isna() & market.returns.notna()).sum().sum()
    coin_totals = base.by_coin.sum()
    top_coin = coin_totals.abs().idxmax()
    yearly = daily[["price", "funding", "cost", "net", "turnover"]].mean() * DAYS_PER_YEAR
    summary = {
        "sharpe_gross": sharpe(daily["gross"]),
        "sharpe_net": sharpe(net),
        "sharpe_low": low,
        "sharpe_high": high,
        "sharpe_stress": sharpe(stress.daily["net"]),
        "sharpe_delayed": sharpe(delayed.daily["net"]),
        "sharpe_worst_weekday": min(weekday),
        "sharpe_best_weekday": max(weekday),
        "price": yearly["price"],
        "funding": yearly["funding"],
        "cost": yearly["cost"],
        "net": yearly["net"],
        "volatility": net.std() * DAYS_PER_YEAR**0.5,
        "max_drawdown": max_drawdown(net),
        "turnover": yearly["turnover"],
        "gross_exposure": exposure.sum(axis=1).mean(),
        "break_even_bps": daily["gross"].mean() / daily["turnover"].mean() * 1e4,
        "beta_btc": beta(net, market.returns["BTCUSDT"]),
        "unknown_funding": unknown / exposure.sum().sum(),
        "top_coin": top_coin,
        "top_coin_pnl": coin_totals[top_coin],
        "sharpe_without_top_coin": sharpe(net - base.by_coin[top_coin]),
    }
    return TrialResult(summary, daily)


def _sharpe_at_capital(spec: Spec, market: Market, capital: float) -> float:
    return sharpe(run_backtest(spec.weights, market, trim=spec.trim, capital=capital).daily["net"])


def final_backtest(
    panel: pd.DataFrame, universe: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp
) -> TrialResult:
    """The frozen specification over any window, with signals warmed up on earlier data."""
    panel, universe = panel[panel["date"] <= end], universe[universe["date"] <= end]
    panel = panel[panel["symbol"].isin(universe["symbol"].unique())]
    # One extra day, because the first trades use the signal of the day before.
    first_signal = start - pd.Timedelta("1D")
    scores = {k: v.loc[first_signal:] for k, v in planned_trials(panel, universe).items()}
    market = build_market(panel, universe).since(first_signal)
    return evaluate(registered_specs(scores)[-1], market)


def run_study(panel: pd.DataFrame, universe: pd.DataFrame) -> Study:
    panel, universe = development_data(panel, universe)
    panel = panel[panel["symbol"].isin(universe["symbol"].unique())]
    # Signals may use earlier data as warm-up; evaluation starts at DEV_START.
    scores = {k: v.loc[DEV_START:] for k, v in planned_trials(panel, universe).items()}
    market = build_market(panel, universe).since(DEV_START)
    specs = registered_specs(scores)

    with ProcessPoolExecutor(min(6, max(1, (os.cpu_count() or 2) - 2))) as pool:
        trials = [pool.submit(evaluate, spec, market) for spec in specs]
        capacity = [pool.submit(_sharpe_at_capital, specs[-1], market, c) for c in CAPITALS]
        ics = {name: pool.submit(ic_decay, s, market.returns) for name, s in scores.items()}
        return Study(
            trials={s.name: t.result() for s, t in zip(specs, trials, strict=True)},
            ic={name: future.result() for name, future in ics.items()},
            capacity=pd.Series([c.result() for c in capacity], index=CAPITALS),
        )
