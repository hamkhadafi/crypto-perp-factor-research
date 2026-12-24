"""Weekly long-short backtest with fees, slippage, funding and delistings."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from perpfactors.market import Market

HOLDING_DAYS = 7


@dataclass(frozen=True)
class Costs:
    """Per side, in basis points."""

    fee: float = 5.0
    slippage_top10: float = 2.0
    slippage_rest: float = 5.0

    def rates(self, volume_rank: pd.DataFrame) -> np.ndarray:
        slippage = np.where(volume_rank <= 10, self.slippage_top10, self.slippage_rest)
        return (self.fee + slippage) / 1e4


STRESS = Costs(slippage_top10=4.0, slippage_rest=10.0)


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
) -> tuple[np.ndarray, np.ndarray]:
    """Run one portfolio.

    Returns daily (price PnL, funding PnL, cost, turnover) rows and the PnL per contract and day.

    `targets[t]` is traded at the open of day t when `rebalance[t]` is set. Between rebalances the
    weights drift with prices. All values are fractions of equity at the open of the day.
    """
    days, names = returns.shape
    traded = ~np.isnan(returns)
    returns = np.nan_to_num(returns)
    funding = np.nan_to_num(funding)
    weights = np.zeros(names)
    out = np.zeros((days, 4))
    by_coin = np.zeros((days, names))
    for t in range(days):
        # A contract without a bar today died yesterday and is closed at its last price.
        wanted = np.where(traded[t], targets[t] if rebalance[t] else weights, 0.0)
        trades = np.abs(wanted - weights)
        weights = wanted
        price_pnl = weights @ returns[t]
        funding_pnl = -(weights @ funding[t])
        cost = trades @ cost_rates[t]
        out[t] = price_pnl, funding_pnl, cost, trades.sum()
        by_coin[t] = weights * (returns[t] - funding[t])
        growth = 1 + price_pnl + funding_pnl - cost
        if growth <= 0:
            raise ValueError(f"portfolio lost all its equity on row {t}")
        weights = weights * (1 + returns[t]) / growth
    return out, by_coin


def run_backtest(
    weights: pd.DataFrame, market: Market, costs: Costs | None = None, delay: int = 0
) -> Backtest:
    """Average of seven sleeves, one per rebalance weekday. `delay` adds days before the fill."""
    lag = 1 + delay
    targets = weights.shift(lag).fillna(0.0).to_numpy()
    rates = (costs or Costs()).rates(market.volume_rank.shift(lag))
    returns, funding = market.returns.to_numpy(), market.funding.to_numpy()
    weekday = weights.index.day_of_week.to_numpy()

    sleeves = {}
    by_coin = np.zeros(returns.shape)
    for day in range(HOLDING_DAYS):
        result, coin_pnl = simulate(targets, weekday == day, returns, funding, rates)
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
