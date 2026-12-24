# Liquidity measurements

Written by `perpfactors liquidity` from the archive's order book files, for universe members on the sampled days.

## Half spread in basis points

10 days from 2023-06-05 to 2024-03-05, time-weighted over the first minutes after 00:00 UTC. The archive has no quotes after March 2024. Backtests use the means of ranks 1-10 and 11-50.

| Volume rank | Coin-days | Median | Mean |
|---|---:|---:|---:|
| 1-10 | 100 | 0.26 | 0.39 |
| 11-25 | 150 | 0.65 | 1.23 |
| 26-50 | 250 | 0.86 | 1.64 |
| 11-50 | 400 | 0.75 | 1.48 |

## Depth within 1% of the mid price, as a share of daily volume

18 days from 2023-01-05 to 2025-11-05, thinner side of the book, first hour after 00:00 UTC. The capacity study uses the median over all ranks: 0.62%.

| Volume rank | Coin-days | Median | Mean |
|---|---:|---:|---:|
| 1-10 | 180 | 0.56% | 0.61% |
| 11-25 | 270 | 0.55% | 0.63% |
| 26-50 | 449 | 0.67% | 0.76% |
| 11-50 | 719 | 0.63% | 0.71% |
