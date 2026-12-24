# Development results

Written by `perpfactors develop`. Period: 2020-08-01 to 2025-11-30. Trials: 15. Rules: [protocol](../docs/protocol.md). Costs per side: 5 bps fee plus 0.4 bps slippage for volume ranks 1-10 and 1.5 bps for the rest, [measured from quotes](liquidity.md).

| Holdout candidate: ensemble of all seven signals, daily trim | Development |
|---|---:|
| Net Sharpe | 1.42 |
| 95% interval | 0.56 to 2.31 |
| Deflated Sharpe probability, 15 trials | 93.7% |
| Net return per year | 26.3% |
| Average gross exposure | 0.75 |
| Volatility per year | 18.6% |
| Maximum drawdown | -17.5% |
| Beta to BTC | -0.03 |

![Growth of the ensemble](figures/ensemble.png)

## Sharpe ratio

Net of fees, slippage and funding. Intervals come from a block bootstrap with 30-day blocks and do not correct for the number of trials. The deflated probability does: it is the chance that the true Sharpe ratio beats what the luckiest of 15 skill-less strategies would show.

| Trial | Before costs | Net | 95% interval | Double slippage | Fill one day later | Deflated probability |
|---|---:|---:|---:|---:|---:|---:|
| carry_7d | 0.43 | 0.34 | -0.54 to 2.17 | 0.32 | 0.28 | 18% |
| carry_14d | 0.45 | 0.38 | -0.55 to 2.22 | 0.36 | 0.39 | 21% |
| carry_30d | 1.40 | 1.33 | 0.33 to 2.19 | 1.31 | 1.23 | 94% |
| momentum_7d | 0.32 | 0.13 | -0.64 to 0.95 | 0.09 | 0.02 | 7% |
| momentum_14d | 1.09 | 0.96 | 0.19 to 1.69 | 0.93 | 0.71 | 67% |
| momentum_30d | 0.90 | 0.81 | 0.13 to 1.46 | 0.79 | 0.74 | 54% |
| combo_14d | 1.18 | 1.06 | 0.04 to 2.28 | 1.03 | 0.83 | 73% |
| carry_7d_trim | 1.26 | 1.11 | 0.08 to 2.34 | 1.08 | 1.00 | 77% |
| carry_14d_trim | 1.21 | 1.10 | 0.04 to 2.31 | 1.07 | 1.12 | 77% |
| carry_30d_trim | 1.40 | 1.32 | 0.29 to 2.31 | 1.30 | 1.23 | 91% |
| momentum_7d_trim | 0.48 | 0.27 | -0.53 to 1.05 | 0.23 | 0.23 | 13% |
| momentum_14d_trim | 1.05 | 0.91 | 0.13 to 1.66 | 0.88 | 0.80 | 63% |
| momentum_30d_trim | 0.84 | 0.74 | 0.08 to 1.41 | 0.72 | 0.62 | 48% |
| combo_14d_trim | 1.55 | 1.41 | 0.54 to 2.35 | 1.38 | 1.26 | 93% |
| ensemble_trim | 1.54 | 1.42 | 0.56 to 2.31 | 1.39 | 1.29 | 94% |

## Selection risk

Probability of backtest overfitting: 63%. This is how often the best strategy on one half of the data lands in the bottom half of the field on the other. Median Sharpe ratio of that pick on unseen data: 0.87.

Walk-forward from 2022-08: picking the past winner every six months gives a net Sharpe ratio of 0.36 with a drawdown of -39%. The ensemble, which picks nothing, gives 1.08 and -18% over the same days.

| Six months from | Picked | Its Sharpe before | Its Sharpe after |
|---|---:|---:|---:|
| 2022-08-01 | carry_7d_trim | 2.46 | -0.72 |
| 2023-02-01 | carry_14d_trim | 2.08 | -0.87 |
| 2023-08-01 | carry_14d_trim | 1.76 | 1.91 |
| 2024-02-01 | carry_30d_trim | 1.91 | -0.95 |
| 2024-08-01 | carry_14d_trim | 1.59 | 3.89 |
| 2025-02-01 | carry_14d_trim | 1.87 | -1.99 |
| 2025-08-01 | combo_14d_trim | 1.47 | 0.24 |

## Dependence on one coin

The coin with the largest total effect on each trial, and the net Sharpe ratio after its PnL is removed. Nobody could have known which coin to leave out, so this is a diagnostic.

![Carry signals and MYX](figures/carry_myx.png)

| Trial | Coin | Its total PnL | Net Sharpe | Net Sharpe without it |
|---|---:|---:|---:|---:|
| carry_7d | MYXUSDT | -94% | 0.34 | 1.35 |
| carry_14d | MYXUSDT | -97% | 0.38 | 1.40 |
| carry_30d | MYXUSDT | 55% | 1.33 | 1.17 |
| momentum_7d | MYXUSDT | -26% | 0.13 | 0.33 |
| momentum_14d | SUSHIUSDT | 16% | 0.96 | 0.87 |
| momentum_30d | MYXUSDT | 26% | 0.81 | 0.67 |
| combo_14d | MYXUSDT | -46% | 1.06 | 1.55 |
| carry_7d_trim | SOLUSDT | 26% | 1.11 | 0.90 |
| carry_14d_trim | MYXUSDT | -28% | 1.10 | 1.41 |
| carry_30d_trim | THETAUSDT | 23% | 1.32 | 1.14 |
| momentum_7d_trim | TRBUSDT | 15% | 0.27 | 0.16 |
| momentum_14d_trim | SUSHIUSDT | 16% | 0.91 | 0.81 |
| momentum_30d_trim | FTMUSDT | 24% | 0.74 | 0.60 |
| combo_14d_trim | SOLUSDT | 27% | 1.41 | 1.22 |
| ensemble_trim | THETAUSDT | 18% | 1.42 | 1.25 |

## Capacity

Ensemble after market impact, with orders filled at once by walking the book.

![Net Sharpe by capital](figures/capacity.png)

| Capital | Net Sharpe |
|---|---:|
| $0.1m | 1.41 |
| $1m | 1.41 |
| $3m | 1.39 |
| $10m | 1.34 |
| $30m | 1.20 |
| $100m | 0.69 |

## Where the return comes from

Percent of equity per year, simple average.

| Trial | Price | Funding | Costs | Net | Volatility | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|
| carry_7d | 12.6% | 4.6% | -3.6% | 13.6% | 39.8% | -83.6% |
| carry_14d | 12.2% | 5.1% | -2.7% | 14.6% | 38.9% | -83.5% |
| carry_30d | 21.5% | 19.3% | -2.0% | 38.8% | 29.2% | -39.7% |
| momentum_7d | 11.3% | -2.4% | -5.3% | 3.6% | 27.7% | -50.9% |
| momentum_14d | 27.7% | 5.3% | -4.0% | 28.9% | 30.2% | -30.3% |
| momentum_30d | 24.7% | 4.1% | -3.0% | 25.8% | 31.9% | -24.4% |
| combo_14d | 26.1% | 8.4% | -3.6% | 30.8% | 29.1% | -43.7% |
| carry_7d_trim | 12.0% | 17.8% | -3.5% | 26.4% | 23.7% | -48.0% |
| carry_14d_trim | 11.5% | 17.6% | -2.6% | 26.4% | 24.1% | -49.6% |
| carry_30d_trim | 17.1% | 17.3% | -2.0% | 32.3% | 24.5% | -39.3% |
| momentum_7d_trim | 8.6% | 3.4% | -5.2% | 6.7% | 24.9% | -50.4% |
| momentum_14d_trim | 25.9% | 4.6% | -4.0% | 26.5% | 29.1% | -31.4% |
| momentum_30d_trim | 20.0% | 5.5% | -3.0% | 22.5% | 30.3% | -25.4% |
| combo_14d_trim | 26.1% | 13.3% | -3.5% | 35.8% | 25.3% | -22.0% |
| ensemble_trim | 17.2% | 11.3% | -2.2% | 26.3% | 18.6% | -17.5% |

## Trading

| Trial | Gross exposure | Turnover per year | Break-even cost per side | Net Sharpe by rebalance weekday | Exposure without funding data |
|---|---:|---:|---:|---:|---:|
| carry_7d | 1.00 | 56x | 30.5 bps | 0.06 to 0.90 | 0.00% |
| carry_14d | 1.00 | 43x | 40.3 bps | 0.03 to 0.87 | 0.00% |
| carry_30d | 1.00 | 32x | 129.1 bps | 1.03 to 1.42 | 0.00% |
| momentum_7d | 1.00 | 84x | 10.6 bps | -0.28 to 0.90 | 0.63% |
| momentum_14d | 1.00 | 64x | 51.7 bps | 0.23 to 1.20 | 0.73% |
| momentum_30d | 1.00 | 48x | 60.1 bps | 0.04 to 1.02 | 0.70% |
| combo_14d | 1.00 | 57x | 60.7 bps | 0.18 to 1.88 | 0.00% |
| carry_7d_trim | 1.00 | 55x | 54.6 bps | 0.67 to 1.28 | 0.00% |
| carry_14d_trim | 1.00 | 42x | 69.8 bps | 0.94 to 1.15 | 0.00% |
| carry_30d_trim | 1.00 | 32x | 108.5 bps | 1.00 to 1.47 | 0.00% |
| momentum_7d_trim | 1.00 | 84x | 14.3 bps | -0.27 to 0.85 | 0.63% |
| momentum_14d_trim | 1.00 | 64x | 47.9 bps | 0.47 to 1.09 | 0.73% |
| momentum_30d_trim | 1.00 | 48x | 53.3 bps | 0.40 to 0.98 | 0.70% |
| combo_14d_trim | 1.00 | 56x | 70.2 bps | 0.86 to 1.94 | 0.00% |
| ensemble_trim | 0.75 | 35x | 81.0 bps | 1.19 to 1.49 | 0.33% |

## Rank IC by horizon

Mean daily Spearman correlation with the forward price return, Newey-West t in brackets. The trim does not change it.

| Signal | 1d | 3d | 7d | 14d | 28d |
|---|---:|---:|---:|---:|---:|
| carry_7d | 0.012 (2.8) | 0.020 (3.2) | 0.030 (3.4) | 0.032 (2.6) | 0.032 (1.9) |
| carry_14d | 0.007 (1.7) | 0.013 (2.0) | 0.019 (2.0) | 0.023 (1.7) | 0.027 (1.5) |
| carry_30d | 0.001 (0.3) | 0.004 (0.7) | 0.010 (1.1) | 0.015 (1.1) | 0.015 (0.8) |
| momentum_7d | -0.025 (-4.9) | -0.024 (-3.4) | -0.015 (-1.6) | 0.013 (1.1) | 0.022 (2.0) |
| momentum_14d | -0.017 (-3.1) | -0.008 (-1.1) | 0.001 (0.1) | 0.017 (1.4) | 0.017 (1.2) |
| momentum_30d | -0.018 (-3.3) | -0.009 (-1.1) | -0.007 (-0.7) | -0.004 (-0.3) | -0.016 (-0.9) |
| combo_14d | -0.007 (-1.5) | 0.003 (0.4) | 0.013 (1.3) | 0.028 (2.1) | 0.031 (1.9) |

## Net return by calendar year

Sum of daily returns. 2020 starts in August.

| Trial | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| carry_7d | 32.6% | 68.7% | 1.9% | 20.7% | 29.5% | -80.9% |
| carry_14d | 26.2% | 77.9% | 9.5% | 22.5% | 37.9% | -96.0% |
| carry_30d | 32.1% | 78.1% | -2.2% | 45.8% | 19.1% | 34.2% |
| momentum_7d | 14.5% | -2.7% | -0.6% | -8.0% | 18.3% | -2.3% |
| momentum_14d | 32.2% | 29.6% | -7.5% | 15.2% | 24.1% | 60.8% |
| momentum_30d | 20.6% | 42.3% | -1.4% | 18.0% | 13.3% | 44.7% |
| combo_14d | 30.2% | 80.2% | 4.1% | 24.0% | 31.4% | -5.3% |
| carry_7d_trim | 33.5% | 66.6% | 0.4% | 21.6% | 35.4% | -16.8% |
| carry_14d_trim | 26.3% | 72.4% | 7.6% | 23.4% | 43.1% | -31.8% |
| carry_30d_trim | 31.8% | 72.4% | -4.1% | 46.5% | 24.7% | 1.2% |
| momentum_7d_trim | 14.7% | -3.0% | -1.0% | -8.3% | 15.7% | 17.9% |
| momentum_14d_trim | 33.2% | 22.6% | -7.6% | 15.0% | 20.6% | 57.4% |
| momentum_30d_trim | 22.2% | 34.5% | -0.3% | 18.3% | 13.5% | 31.7% |
| combo_14d_trim | 31.0% | 74.3% | 2.7% | 24.4% | 31.8% | 26.9% |
| ensemble_trim | 28.0% | 50.2% | 0.5% | 21.1% | 27.2% | 13.5% |
