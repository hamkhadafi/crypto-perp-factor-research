"""Weekly long-short backtest with fees, slippage, funding and delistings."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from perpfactors.market import Market

HOLDING_DAYS = 7
TRIM = 1.5
DEPTH_TO_VOLUME = 0.0062  # median in reports/liquidity.md


@dataclass(frozen=True)
class Costs:
    """Per side, in basis points. Slippage is the mean half spread in reports/liquidity.md."""

    fee: float = 5.0
    slippage_top10: float = 0.4
    slippage_rest: float = 1.5

    def rates(self, volume_rank: pd.DataFrame) -> np.ndarray:
        slippage = np.where(volume_rank <= 10, self.slippage_top10, self.slippage_rest)
        return (self.fee + slippage) / 1e4

    def doubled_slippage(self) -> "Costs":
        return Costs(self.fee, 2 * self.slippage_top10, 2 * self.slippage_rest)


@dataclass(frozen=True)
class Backtest:
    daily: pd.DataFrame
    by_coin: pd.DataFrame  # price plus funding PnL per contract and day


def simulate(
    targets: np.ndarray,
    rebalance: np.ndarray,
    returns: np.ndarray,
    funding: np.ndarray,
    cost_rates: np.ndarray,
    trim: float | None = None,
    impact: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Run one portfolio.

    Returns daily (price PnL, funding PnL, cost, turnover) rows and the PnL per contract and day.

    `targets[t]` is traded at the open of day t when `rebalance[t]` is set. Between rebalances the
    weights drift with prices. All values are fractions of equity at the open of the day.

    `trim` cuts a position back to target at any open where it exceeds that multiple of its target.
    `impact` is the extra cost rate per unit of weight traded, so its cost grows with trade size.
    """
    days, names = returns.shape
    traded = ~np.isnan(returns)
    returns = np.nan_to_num(returns)
    funding = np.nan_to_num(funding)
    weights = np.zeros(names)
    goal = np.zeros(names)
    out = np.zeros((days, 4))
    by_coin = np.zeros((days, names))
    for t in range(days):
        # A contract without a bar today died yesterday and is closed at its last price.
        if rebalance[t]:
            goal = targets[t]
            wanted = goal
        elif trim is not None:
            wanted = np.where(np.abs(weights) > trim * np.abs(goal), goal, weights)
        else:
            wanted = weights
        wanted = np.where(traded[t], wanted, 0.0)
        trades = np.abs(wanted - weights)
        weights = wanted
        price_pnl = weights @ returns[t]
        funding_pnl = -(weights @ funding[t])
        cost = trades @ cost_rates[t]
        if impact is not None:
            cost += trades**2 @ impact[t]
        out[t] = price_pnl, funding_pnl, cost, trades.sum()
        by_coin[t] = weights * (returns[t] - funding[t])
        growth = 1 + price_pnl + funding_pnl - cost
        if growth <= 0:
            raise ValueError(f"portfolio lost all its equity on row {t}")
        weights = weights * (1 + returns[t]) / growth
    return out, by_coin


def run_backtest(
    weights: pd.DataFrame,
    market: Market,
    costs: Costs | None = None,
    delay: int = 0,
    trim: float | None = None,
    capital: float = 0.0,
) -> Backtest:
    """Average of seven sleeves, one per rebalance weekday.

    `delay` adds days before the fill. `capital` in dollars switches on market impact.
    """
    lag = 1 + delay
    targets = weights.shift(lag).fillna(0.0).to_numpy()
    rates = (costs or Costs()).rates(market.volume_rank.shift(lag))
    returns, funding = market.returns.to_numpy(), market.funding.to_numpy()
    weekday = weights.index.day_of_week.to_numpy()
    impact = None
    if capital:
        depth = (DEPTH_TO_VOLUME * market.volume.shift(lag)).to_numpy()
        # Walking a book of uniform depth inside 1% costs 1% * order / (2 * depth) on average.
        impact = np.nan_to_num(0.01 * capital / HOLDING_DAYS / (2 * depth))

    sleeves = {}
    by_coin = np.zeros(returns.shape)
    for day in range(HOLDING_DAYS):
        result, coin_pnl = simulate(targets, weekday == day, returns, funding, rates, trim, impact)
        by_coin += coin_pnl / HOLDING_DAYS
        sleeves[day] = pd.DataFrame(
            result, index=weights.index, columns=["price", "funding", "cost", "turnover"]
        )
    daily = sum(sleeves.values()) / HOLDING_DAYS
    for day, sleeve in sleeves.items():
        daily[f"net_{day}"] = sleeve["price"] + sleeve["funding"] - sleeve["cost"]
    daily["gross"] = daily["price"] + daily["funding"]
    daily["net"] = daily["gross"] - daily["cost"]
    return Backtest(daily, pd.DataFrame(by_coin, weights.index, weights.columns))
