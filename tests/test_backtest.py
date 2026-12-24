import numpy as np
import pandas as pd
import pytest

from perpfactors.backtest import Costs, run_backtest, simulate
from perpfactors.market import Market

RATE = 0.001


def run(targets, rebalance, returns, funding=None):
    returns = np.array(returns, dtype=float)
    funding = np.zeros_like(returns) if funding is None else np.array(funding, dtype=float)
    rates = np.full_like(returns, RATE)
    out, by_coin = simulate(
        np.array(targets, dtype=float), np.array(rebalance), returns, funding, rates
    )
    assert by_coin.sum(axis=1) == pytest.approx(out[:, 0] + out[:, 1])
    return out


def test_two_day_portfolio_matches_hand_calculation():
    # Day 1: long A +10%, short B +2%. Price PnL 0.05 - 0.01 = 0.04, longs pay 1% funding on A.
    # Costs are 10 bps on 100% turnover, so equity ends at 1 + 0.04 - 0.005 - 0.001 = 1.034.
    # Weights drift to 0.55 / 1.034 and -0.51 / 1.034. Day 2 returns to the targets.
    half = [0.5, -0.5]
    out = run([half, half], [True, True], [[0.10, 0.02], [0, 0]], [[0.01, 0], [0, 0]])
    assert out[0] == pytest.approx([0.04, -0.005, 0.001, 1.0])
    turnover = abs(0.5 - 0.55 / 1.034) + abs(-0.5 + 0.51 / 1.034)
    assert out[1] == pytest.approx([0, 0, turnover * RATE, turnover])


def test_short_receives_positive_funding():
    out = run([[-1.0]], [True], [[0.0]], [[0.01]])
    assert out[0, 1] == pytest.approx(0.01)


def test_dead_contract_keeps_its_loss_and_pays_to_close():
    out = run([[1.0]] * 3, [True, False, False], [[-0.5], [np.nan], [np.nan]])
    assert out[0, 0] == pytest.approx(-0.5)
    remaining = 0.5 / (1 - 0.5 - RATE)
    assert out[1] == pytest.approx([0, 0, remaining * RATE, remaining])
    assert out[2].tolist() == [0, 0, 0, 0]


def test_signal_is_traded_on_the_next_day_and_not_before():
    dates = pd.date_range("2024-01-01", periods=10, freq="D")
    returns = pd.DataFrame({"A": 0.0, "B": 0.0}, dates)
    returns.loc[dates[3], "A"] = 0.10
    flat = pd.DataFrame(0.0, dates, ["A", "B"])
    weights = flat.copy()
    weights.loc[dates[2]] = [0.5, -0.5]
    market = Market(returns, flat, flat + 1, flat + 1e6)

    daily = run_backtest(weights, market, Costs(0, 0, 0)).daily
    assert daily["net"].loc[dates[3]] == pytest.approx(0.05 / 7)  # one weekday sleeve trades
    assert daily["net"].drop(dates[3]).abs().sum() == pytest.approx(0)
    assert run_backtest(weights, market, Costs(0, 0, 0), delay=1).daily["net"].abs().sum() == 0


def test_costs_depend_on_volume_rank():
    rates = Costs(5, 2, 5).rates(pd.DataFrame([[10, 11, np.nan]]))
    assert rates[0].tolist() == pytest.approx([7e-4, 10e-4, 10e-4])


def test_losing_more_than_all_equity_is_an_error():
    with pytest.raises(ValueError, match="all its equity"):
        run([[-0.5]], [True], [[3.0]])


def test_trim_cuts_a_grown_position_back_to_target():
    # The short doubles on day 1. Equity is 0.9, so its weight is -0.2 / 0.9, above 1.5 * 0.1.
    returns = np.array([[1.0], [0.0]])
    args = (np.array([[-0.1]] * 2), np.array([True, False]), returns, returns * 0, returns * 0)
    kept, _ = simulate(*args)
    trimmed, _ = simulate(*args, trim=1.5)
    assert kept[1, 3] == 0
    assert trimmed[1, 3] == pytest.approx(0.2 / 0.9 - 0.1)


def test_impact_cost_is_quadratic_in_trade_size():
    zero = np.zeros((1, 1))

    def cost(weight: float) -> float:
        out, _ = simulate(
            np.array([[weight]]), np.array([True]), zero, zero, zero, impact=zero + 0.02
        )
        return out[0, 2]

    assert cost(0.1) == pytest.approx(0.0002)
    assert cost(0.2) == pytest.approx(4 * cost(0.1))
