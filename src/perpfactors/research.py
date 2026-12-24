"""Run the registered trials on the development period and write the report."""

from dataclasses import dataclass

import pandas as pd

from perpfactors.backtest import STRESS, run_backtest
from perpfactors.config import DEV_END, DEV_START
from perpfactors.ic import ic_decay
from perpfactors.market import Market, build_market
from perpfactors.signals import planned_trials, quintile_weights
from perpfactors.stats import DAYS_PER_YEAR, beta, max_drawdown, sharpe, sharpe_interval


@dataclass(frozen=True)
class TrialResult:
    summary: dict[str, float | str]
    ic: pd.DataFrame
    daily: pd.DataFrame


def development_data(
    panel: pd.DataFrame, universe: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop the holdout before anything is computed."""
    return panel[panel["date"] <= DEV_END], universe[universe["date"] <= DEV_END]


def evaluate(score: pd.DataFrame, market: Market) -> TrialResult:
    weights = quintile_weights(score)
    base = run_backtest(weights, market)
    stress = run_backtest(weights, market, STRESS).daily["net"]
    delayed = run_backtest(weights, market, delay=1).daily["net"]
    daily = base.daily
    ic = ic_decay(score, market.returns)

    net = daily["net"]
    low, high = sharpe_interval(net)
    weekday = [sharpe(daily[f"net_{day}"]) for day in range(7)]
    exposure = weights.shift(1).abs()
    unknown = exposure.where(market.funding.isna() & market.returns.notna()).sum().sum()
    coin_totals = base.by_coin.sum()
    top_coin = coin_totals.abs().idxmax()
    yearly = daily[["price", "funding", "cost", "net", "turnover"]].mean() * DAYS_PER_YEAR
    summary = {
        "ic_7d": ic.loc[7, "mean_ic"],
        "ic_7d_t": ic.loc[7, "t_stat"],
        "sharpe_gross": sharpe(daily["gross"]),
        "sharpe_net": sharpe(net),
        "sharpe_low": low,
        "sharpe_high": high,
        "sharpe_stress": sharpe(stress),
        "sharpe_delayed": sharpe(delayed),
        "sharpe_worst_weekday": min(weekday),
        "sharpe_best_weekday": max(weekday),
        "price": yearly["price"],
        "funding": yearly["funding"],
        "cost": yearly["cost"],
        "net": yearly["net"],
        "volatility": net.std() * DAYS_PER_YEAR**0.5,
        "max_drawdown": max_drawdown(net),
        "turnover": yearly["turnover"],
        "break_even_bps": daily["gross"].mean() / daily["turnover"].mean() * 1e4,
        "beta_btc": beta(net, market.returns["BTCUSDT"]),
        "unknown_funding": unknown / exposure.sum().sum(),
        "top_coin": top_coin,
        "top_coin_pnl": coin_totals[top_coin],
        "sharpe_without_top_coin": sharpe(net - base.by_coin[top_coin]),
    }
    return TrialResult(summary, ic, daily)


def run_trials(panel: pd.DataFrame, universe: pd.DataFrame) -> dict[str, TrialResult]:
    panel, universe = development_data(panel, universe)
    scores = planned_trials(panel, universe)
    market = build_market(panel, universe)
    # Signals may use earlier data as warm-up; evaluation starts at DEV_START.
    market = Market(
        market.returns.loc[DEV_START:],
        market.funding.loc[DEV_START:],
        market.volume_rank.loc[DEV_START:],
    )
    return {name: evaluate(score.loc[DEV_START:], market) for name, score in scores.items()}


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    return lines + ["| " + " | ".join(row) + " |" for row in rows] + [""]


def render(results: dict[str, TrialResult]) -> str:
    s = {name: result.summary for name, result in results.items()}
    lines = [
        "# Development results",
        "",
        f"Written by `perpfactors develop`. Period: {DEV_START:%Y-%m-%d} to {DEV_END:%Y-%m-%d}. "
        f"Trials so far: {len(results)}. Rules and costs: [protocol](../docs/protocol.md).",
        "",
        "## Sharpe ratio",
        "",
        "Net of fees, slippage and funding. The interval is a 95% block bootstrap (30-day blocks) "
        "and does not correct for the number of trials.",
        "",
    ]
    lines += _table(
        ["Trial", "Before costs", "Net", "95% interval", "Double slippage", "Fill one day later"],
        [
            [
                name,
                f"{r['sharpe_gross']:.2f}",
                f"{r['sharpe_net']:.2f}",
                f"{r['sharpe_low']:.2f} to {r['sharpe_high']:.2f}",
                f"{r['sharpe_stress']:.2f}",
                f"{r['sharpe_delayed']:.2f}",
            ]
            for name, r in s.items()
        ],
    )
    lines += [
        "## Where the return comes from",
        "",
        "Percent of equity per year, simple average.",
        "",
    ]
    lines += _table(
        ["Trial", "Price", "Funding", "Costs", "Net", "Volatility", "Max drawdown"],
        [
            [
                name,
                f"{r['price']:.1%}",
                f"{r['funding']:.1%}",
                f"{-r['cost']:.1%}",
                f"{r['net']:.1%}",
                f"{r['volatility']:.1%}",
                f"{r['max_drawdown']:.1%}",
            ]
            for name, r in s.items()
        ],
    )
    lines += ["## Trading and exposure", ""]
    lines += _table(
        [
            "Trial",
            "Turnover per year",
            "Break-even cost per side",
            "Beta to BTC",
            "Net Sharpe by rebalance weekday",
            "Exposure without funding data",
        ],
        [
            [
                name,
                f"{r['turnover']:.0f}x",
                f"{r['break_even_bps']:.1f} bps",
                f"{r['beta_btc']:.2f}",
                f"{r['sharpe_worst_weekday']:.2f} to {r['sharpe_best_weekday']:.2f}",
                f"{r['unknown_funding']:.2%}",
            ]
            for name, r in s.items()
        ],
    )
    horizons = list(next(iter(results.values())).ic.index)
    lines += [
        "## Rank IC by horizon",
        "",
        "Mean daily Spearman correlation with the forward price return, Newey-West t in brackets.",
        "",
    ]
    lines += _table(
        ["Trial", *(f"{h}d" for h in horizons)],
        [
            [name, *(f"{r.mean_ic:.3f} ({r.t_stat:.1f})" for r in result.ic.itertuples())]
            for name, result in results.items()
        ],
    )
    yearly = {name: r.daily["net"].groupby(r.daily.index.year).sum() for name, r in results.items()}
    lines += ["## Net return by calendar year", ""]
    lines += ["Sum of daily returns. 2020 starts in August.", ""]
    lines += _table(
        ["Trial", *(str(year) for year in next(iter(yearly.values())).index)],
        [[name, *(f"{total:.1%}" for total in totals)] for name, totals in yearly.items()],
    )
    lines += [
        "## Dependence on one coin",
        "",
        "The coin with the largest total effect on each trial, and the net Sharpe ratio after its "
        "PnL is removed. This is a diagnostic: nobody could have known which coin to leave out.",
        "",
    ]
    lines += _table(
        ["Trial", "Coin", "Its total PnL", "Net Sharpe", "Net Sharpe without it"],
        [
            [
                name,
                r["top_coin"],
                f"{r['top_coin_pnl']:.0%}",
                f"{r['sharpe_net']:.2f}",
                f"{r['sharpe_without_top_coin']:.2f}",
            ]
            for name, r in s.items()
        ],
    )
    return "\n".join(lines)
