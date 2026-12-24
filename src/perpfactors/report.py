"""Render a study as Markdown."""

from dataclasses import dataclass

import pandas as pd

from perpfactors.backtest import Costs
from perpfactors.config import DEV_END, DEV_START, HOLDOUT_END
from perpfactors.research import ENSEMBLE, Study, TrialResult
from perpfactors.stats import max_drawdown, sharpe
from perpfactors.validation import (
    Overfitting,
    backtest_overfitting,
    deflated_sharpe,
    walk_forward,
)

WALK_FORWARD_START = pd.Timestamp("2022-08-01")


@dataclass(frozen=True)
class Checks:
    deflated: dict[str, float]  # probability per trial
    overfitting: Overfitting
    walk_forward_net: pd.Series
    walk_forward_log: pd.DataFrame


def run_checks(study: Study) -> Checks:
    net = study.net
    daily_sharpes = (net.mean() / net.std(ddof=1)).to_numpy()
    picks = [name for name in net if name.endswith("_trim") and name != ENSEMBLE]
    walk_net, log = walk_forward(net[picks], WALK_FORWARD_START)
    return Checks(
        deflated={n: deflated_sharpe(net[n], daily_sharpes, len(net.columns)) for n in net},
        overfitting=backtest_overfitting(net.drop(columns=ENSEMBLE)),
        walk_forward_net=walk_net,
        walk_forward_log=log,
    )


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    return "\n".join(lines + ["| " + " | ".join(row) + " |" for row in rows])


def _section(title: str, *parts: str) -> str:
    return "\n\n".join([f"## {title}", *parts])


def render(study: Study, checks: Checks) -> str:
    s = {name: result.summary for name, result in study.trials.items()}
    costs, best = Costs(), s[ENSEMBLE]
    walk = checks.walk_forward_net
    same_period = study.net.loc[walk.index, ENSEMBLE]

    headline = _table(
        ["Holdout candidate: ensemble of all seven signals, daily trim", "Development"],
        [
            ["Net Sharpe", f"{best['sharpe_net']:.2f}"],
            ["95% interval", f"{best['sharpe_low']:.2f} to {best['sharpe_high']:.2f}"],
            [f"Deflated Sharpe probability, {len(s)} trials", f"{checks.deflated[ENSEMBLE]:.1%}"],
            ["Net return per year", f"{best['net']:.1%}"],
            ["Average gross exposure", f"{best['gross_exposure']:.2f}"],
            ["Volatility per year", f"{best['volatility']:.1%}"],
            ["Maximum drawdown", f"{best['max_drawdown']:.1%}"],
            ["Beta to BTC", f"{best['beta_btc']:.2f}"],
        ],
    )
    sharpes = _table(
        [
            "Trial",
            "Before costs",
            "Net",
            "95% interval",
            "Double slippage",
            "Fill one day later",
            "Deflated probability",
        ],
        [
            [
                name,
                f"{r['sharpe_gross']:.2f}",
                f"{r['sharpe_net']:.2f}",
                f"{r['sharpe_low']:.2f} to {r['sharpe_high']:.2f}",
                f"{r['sharpe_stress']:.2f}",
                f"{r['sharpe_delayed']:.2f}",
                f"{checks.deflated[name]:.0%}",
            ]
            for name, r in s.items()
        ],
    )
    sources = _table(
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
    trading = _table(
        [
            "Trial",
            "Gross exposure",
            "Turnover per year",
            "Break-even cost per side",
            "Net Sharpe by rebalance weekday",
            "Exposure without funding data",
        ],
        [
            [
                name,
                f"{r['gross_exposure']:.2f}",
                f"{r['turnover']:.0f}x",
                f"{r['break_even_bps']:.1f} bps",
                f"{r['sharpe_worst_weekday']:.2f} to {r['sharpe_best_weekday']:.2f}",
                f"{r['unknown_funding']:.2%}",
            ]
            for name, r in s.items()
        ],
    )
    one_coin = _table(
        ["Trial", "Coin", "Its total PnL", "Net Sharpe", "Net Sharpe without it"],
        [
            [
                name,
                str(r["top_coin"]),
                f"{r['top_coin_pnl']:.0%}",
                f"{r['sharpe_net']:.2f}",
                f"{r['sharpe_without_top_coin']:.2f}",
            ]
            for name, r in s.items()
        ],
    )
    horizons = next(iter(study.ic.values())).index
    ic = _table(
        ["Signal", *(f"{h}d" for h in horizons)],
        [
            [name, *(f"{row.mean_ic:.3f} ({row.t_stat:.1f})" for row in table.itertuples())]
            for name, table in study.ic.items()
        ],
    )
    walk_log = _table(
        ["Six months from", "Picked", "Its Sharpe before", "Its Sharpe after"],
        [
            [
                f"{r.start:%Y-%m-%d}",
                r.choice,
                f"{r.sharpe_before:.2f}",
                f"{r.sharpe_after:.2f}",
            ]
            for r in checks.walk_forward_log.itertuples()
        ],
    )
    capacity = _table(
        ["Capital", "Net Sharpe"],
        [[f"${c / 1e6:g}m", f"{value:.2f}"] for c, value in study.capacity.items()],
    )
    by_year = study.net.groupby(study.net.index.year).sum()
    years = _table(
        ["Trial", *map(str, by_year.index)],
        [[name, *(f"{total:.1%}" for total in by_year[name])] for name in by_year],
    )

    return (
        "\n\n".join(
            [
                "# Development results",
                f"Written by `perpfactors develop`. Period: {DEV_START:%Y-%m-%d} to "
                f"{DEV_END:%Y-%m-%d}. Trials: {len(s)}. Rules: [protocol](../docs/protocol.md). "
                f"Costs per side: {costs.fee:g} bps fee plus {costs.slippage_top10:g} bps slippage for "
                f"volume ranks 1-10 and {costs.slippage_rest:g} bps for the rest, "
                "[measured from quotes](liquidity.md).",
                headline,
                "![Growth of the ensemble](figures/ensemble.png)",
                _section(
                    "Sharpe ratio",
                    "Net of fees, slippage and funding. Intervals come from a block bootstrap with "
                    "30-day blocks and do not correct for the number of trials. The deflated "
                    "probability does: it is the chance that the true Sharpe ratio beats what the "
                    f"luckiest of {len(s)} skill-less strategies would show.",
                    sharpes,
                ),
                _section(
                    "Selection risk",
                    f"Probability of backtest overfitting: {checks.overfitting.probability:.0%}. "
                    "This is how often the best strategy on one half of the data lands in the bottom "
                    "half of the field on the other. Median Sharpe ratio of that pick on unseen data: "
                    f"{checks.overfitting.median_selected_sharpe:.2f}.",
                    f"Walk-forward from {walk.index[0]:%Y-%m}: picking the past winner every six months "
                    f"gives a net Sharpe ratio of {sharpe(walk):.2f} with a drawdown of "
                    f"{max_drawdown(walk):.0%}. The ensemble, which picks nothing, gives "
                    f"{sharpe(same_period):.2f} and {max_drawdown(same_period):.0%} over the same days.",
                    walk_log,
                ),
                _section(
                    "Dependence on one coin",
                    "The coin with the largest total effect on each trial, and the net Sharpe ratio "
                    "after its PnL is removed. Nobody could have known which coin to leave out, so "
                    "this is a diagnostic.",
                    "![Carry signals and MYX](figures/carry_myx.png)",
                    one_coin,
                ),
                _section(
                    "Capacity",
                    "Ensemble after market impact, with orders filled at once by walking the book.",
                    "![Net Sharpe by capital](figures/capacity.png)",
                    capacity,
                ),
                _section(
                    "Where the return comes from",
                    "Percent of equity per year, simple average.",
                    sources,
                ),
                _section("Trading", trading),
                _section(
                    "Rank IC by horizon",
                    "Mean daily Spearman correlation with the forward price return, Newey-West t in "
                    "brackets. The trim does not change it.",
                    ic,
                ),
                _section(
                    "Net return by calendar year",
                    "Sum of daily returns. 2020 starts in August.",
                    years,
                ),
            ]
        )
        + "\n"
    )


def render_holdout(result: TrialResult) -> str:
    r, net = result.summary, result.daily["net"]
    monthly = net.groupby(net.index.to_period("M")).sum()
    return (
        "\n\n".join(
            [
                "# Holdout result",
                f"Written once by `perpfactors holdout`. Period: {DEV_END + pd.Timedelta('1D'):%Y-%m-%d} "
                f"to {HOLDOUT_END:%Y-%m-%d}. Specification: ensemble with daily trim, frozen in the "
                "[protocol](../docs/protocol.md) before this ran.",
                _table(
                    ["Measure", "Holdout"],
                    [
                        ["Net Sharpe", f"{r['sharpe_net']:.2f}"],
                        ["95% interval", f"{r['sharpe_low']:.2f} to {r['sharpe_high']:.2f}"],
                        ["Net Sharpe, double slippage", f"{r['sharpe_stress']:.2f}"],
                        ["Net Sharpe, fill one day later", f"{r['sharpe_delayed']:.2f}"],
                        ["Net return", f"{net.sum():.1%}"],
                        ["From price", f"{result.daily['price'].sum():.1%}"],
                        ["From funding", f"{result.daily['funding'].sum():.1%}"],
                        ["Costs", f"{-result.daily['cost'].sum():.1%}"],
                        ["Volatility per year", f"{r['volatility']:.1%}"],
                        ["Maximum drawdown", f"{r['max_drawdown']:.1%}"],
                        ["Beta to BTC", f"{r['beta_btc']:.2f}"],
                        [
                            "Coin with the largest effect",
                            f"{r['top_coin']} ({r['top_coin_pnl']:.1%})",
                        ],
                        ["Net Sharpe without it", f"{r['sharpe_without_top_coin']:.2f}"],
                    ],
                ),
                _section(
                    "By month",
                    _table(
                        ["Month", "Net return"], [[str(m), f"{v:.1%}"] for m, v in monthly.items()]
                    ),
                ),
            ]
        )
        + "\n"
    )


def render_liquidity(spread: pd.DataFrame, depth: pd.DataFrame) -> str:
    buckets = {"1-10": (1, 10), "11-25": (11, 25), "26-50": (26, 50), "11-50": (11, 50)}

    def rows(frame: pd.DataFrame, values: pd.Series, unit: str) -> list[list[str]]:
        table = []
        for name, (low, high) in buckets.items():
            x = values[frame["volume_rank"].between(low, high)]
            table.append([name, f"{len(x):,}", *(unit.format(v) for v in (x.median(), x.mean()))])
        return table

    header = ["Volume rank", "Coin-days", "Median", "Mean"]
    ratio = depth["bookDepth"] / depth["median_quote_volume"]
    return (
        "\n\n".join(
            [
                "# Liquidity measurements",
                "Written by `perpfactors liquidity` from the archive's order book files, for universe "
                "members on the sampled days.",
                _section(
                    "Half spread in basis points",
                    f"{spread['date'].nunique()} days from {spread['date'].min():%Y-%m-%d} to "
                    f"{spread['date'].max():%Y-%m-%d}, time-weighted over the first minutes after "
                    "00:00 UTC. The archive has no quotes after March 2024. Backtests use the means of "
                    "ranks 1-10 and 11-50.",
                    _table(header, rows(spread, spread["bookTicker"], "{:.2f}")),
                ),
                _section(
                    "Depth within 1% of the mid price, as a share of daily volume",
                    f"{depth['date'].nunique()} days from {depth['date'].min():%Y-%m-%d} to "
                    f"{depth['date'].max():%Y-%m-%d}, thinner side of the book, first hour after "
                    "00:00 UTC. The capacity study uses the median over all ranks: "
                    f"{ratio.median():.2%}.",
                    _table(header, rows(depth, ratio, "{:.2%}")),
                ),
            ]
        )
        + "\n"
    )
