# Development results

Written by `perpfactors develop`. Period: 2020-08-01 to 2025-11-30. Trials so far: 7. Rules and costs: [protocol](../docs/protocol.md).

## Sharpe ratio

Net of fees, slippage and funding. The interval is a 95% block bootstrap (30-day blocks) and does not correct for the number of trials.

| Trial | Before costs | Net | 95% interval | Double slippage | Fill one day later |
|---|---:|---:|---:|---:|---:|
| carry_7d | 0.43 | 0.30 | -0.58 to 2.09 | 0.23 | 0.23 |
| carry_14d | 0.45 | 0.34 | -0.57 to 2.16 | 0.29 | 0.35 |
| carry_30d | 1.40 | 1.29 | 0.29 to 2.15 | 1.24 | 1.20 |
| momentum_7d | 0.32 | 0.04 | -0.72 to 0.85 | -0.10 | -0.08 |
| momentum_14d | 1.09 | 0.89 | 0.13 to 1.63 | 0.80 | 0.65 |
| momentum_30d | 0.90 | 0.76 | 0.08 to 1.41 | 0.69 | 0.70 |
| combo_14d | 1.18 | 1.00 | -0.02 to 2.22 | 0.91 | 0.77 |

## Where the return comes from

Percent of equity per year, simple average.

| Trial | Price | Funding | Costs | Net | Volatility | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|
| carry_7d | 12.6% | 4.6% | -5.4% | 11.8% | 39.8% | -83.8% |
| carry_14d | 12.3% | 5.1% | -4.1% | 13.2% | 38.9% | -83.6% |
| carry_30d | 21.5% | 19.3% | -3.0% | 37.8% | 29.2% | -39.9% |
| momentum_7d | 11.3% | -2.4% | -7.9% | 1.0% | 27.7% | -55.2% |
| momentum_14d | 27.7% | 5.3% | -6.0% | 27.0% | 30.2% | -30.6% |
| momentum_30d | 24.7% | 4.1% | -4.5% | 24.3% | 31.9% | -24.4% |
| combo_14d | 26.1% | 8.3% | -5.4% | 29.1% | 29.1% | -43.9% |

## Trading and exposure

| Trial | Turnover per year | Break-even cost per side | Beta to BTC | Net Sharpe by rebalance weekday | Exposure without funding data |
|---|---:|---:|---:|---:|---:|
| carry_7d | 56x | 30.5 bps | -0.04 | 0.02 to 0.84 | 0.00% |
| carry_14d | 43x | 40.3 bps | -0.04 | 0.01 to 0.82 | 0.00% |
| carry_30d | 32x | 129.1 bps | -0.04 | 1.00 to 1.39 | 0.00% |
| momentum_7d | 84x | 10.6 bps | -0.03 | -0.36 to 0.83 | 0.63% |
| momentum_14d | 64x | 51.8 bps | -0.03 | 0.19 to 1.14 | 0.73% |
| momentum_30d | 48x | 60.1 bps | -0.03 | 0.01 to 0.98 | 0.70% |
| combo_14d | 57x | 60.7 bps | -0.03 | 0.15 to 1.82 | 0.00% |

## Rank IC by horizon

Mean daily Spearman correlation with the forward price return, Newey-West t in brackets.

| Trial | 1d | 3d | 7d | 14d | 28d |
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
| carry_7d | 32.0% | 66.9% | 0.3% | 19.0% | 27.8% | -82.9% |
| carry_14d | 25.7% | 76.5% | 8.2% | 21.2% | 36.6% | -97.6% |
| carry_30d | 31.6% | 77.0% | -3.1% | 44.9% | 18.1% | 33.2% |
| momentum_7d | 13.5% | -5.4% | -3.1% | -10.6% | 15.7% | -4.7% |
| momentum_14d | 31.5% | 27.5% | -9.4% | 13.2% | 22.1% | 59.1% |
| momentum_30d | 20.0% | 40.7% | -2.8% | 16.5% | 11.8% | 43.3% |
| combo_14d | 29.6% | 78.4% | 2.4% | 22.1% | 29.6% | -7.1% |

## Dependence on one coin

The coin with the largest total effect on each trial, and the net Sharpe ratio after its PnL is removed. This is a diagnostic: nobody could have known which coin to leave out.

| Trial | Coin | Its total PnL | Net Sharpe | Net Sharpe without it |
|---|---:|---:|---:|---:|
| carry_7d | MYXUSDT | -94% | 0.30 | 1.27 |
| carry_14d | MYXUSDT | -97% | 0.34 | 1.34 |
| carry_30d | MYXUSDT | 55% | 1.29 | 1.12 |
| momentum_7d | MYXUSDT | -26% | 0.04 | 0.23 |
| momentum_14d | SUSHIUSDT | 16% | 0.89 | 0.80 |
| momentum_30d | MYXUSDT | 26% | 0.76 | 0.62 |
| combo_14d | MYXUSDT | -46% | 1.00 | 1.48 |
