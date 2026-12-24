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


def simulate(
    targets: np.ndarray,
    rebalance: np.ndarray,
    returns: np.ndarray,
    funding: np.ndarray,
    cost_rates: np.ndarray,
) -> np.ndarray:
    """Run one portfolio. Rows of the result: price PnL, funding PnL, cost, turnover.

    `targets[t]` is traded at the open of day t when `rebalance[t]` is set. Between rebalances the
    weights drift with prices. All values are fractions of equity at the open of the day.
    """
    days, names = returns.shape
    traded = ~np.isnan(returns)
    returns = np.nan_to_num(returns)
    funding = np.nan_to_num(funding)
    weights = np.zeros(names)
    out = np.zeros((days, 4))
    for t in range(days):
        # A contract without a bar today died yesterday and is closed at its last price.
        wanted = np.where(traded[t], targets[t] if rebalance[t] else weights, 0.0)
        trades = np.abs(wanted - weights)
        weights = wanted
        price_pnl = weights @ returns[t]
        funding_pnl = -(weights @ funding[t])
        cost = trades @ cost_rates[t]
        out[t] = price_pnl, funding_pnl, cost, trades.sum()
        weights = weights * (1 + returns[t]) / (1 + price_pnl + funding_pnl - cost)
    return out


def run_backtest(
    weights: pd.DataFrame, market: Market, costs: Costs | None = None, delay: int = 0
) -> pd.DataFrame:
    """Average of seven sleeves, one per rebalance weekday. `delay` adds days before the fill."""
    lag = 1 + delay
    targets = weights.shift(lag).fillna(0.0).to_numpy()
    rates = (costs or Costs()).rates(market.volume_rank.shift(lag))
    returns, funding = market.returns.to_numpy(), market.funding.to_numpy()
    weekday = weights.index.day_of_week.to_numpy()

    sleeves = {}
    for day in range(HOLDING_DAYS):
        result = simulate(targets, weekday == day, returns, funding, rates)
        sleeves[day] = pd.DataFrame(
            result, index=weights.index, columns=["price", "funding", "cost", "turnover"]
        )
    daily = sum(sleeves.values()) / HOLDING_DAYS
    for day, sleeve in sleeves.items():
        daily[f"net_{day}"] = sleeve["price"] + sleeve["funding"] - sleeve["cost"]
    daily["gross"] = daily["price"] + daily["funding"]
    daily["net"] = daily["gross"] - daily["cost"]
    return daily
