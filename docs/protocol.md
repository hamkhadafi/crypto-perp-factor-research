# Research protocol

Written before any factor return was computed. Git history is the timestamp. Changes after the
first backtest go in the amendment log at the bottom, with a reason.

## Question

Do funding carry and cross-sectional momentum predict relative returns of liquid crypto
perpetuals, and does anything survive realistic costs?

## Hypotheses

| ID | Signal at the close of day D | Expected sign | Why it might exist |
|---|---|---|---|
| H1 carry | Mean known funding over the last L days | Negative | Crowded longs pay to hold; shorts collect |
| H2 momentum | Return over the last L days, skipping the most recent day | Positive | Slow diffusion of attention |
| H3 combo | Average of the H1 and H2 cross-sectional ranks | Positive | The two should diversify |

Lookbacks: L in {7, 14, 30} for H1 and H2. H3 uses L = 14 for both legs. That makes **7 planned
trials**. Every extra variant is logged and raises the trial count.

## Data split

| Period | Use |
|---|---|
| 2020-01 to 2025-11 | Development: walk-forward, all choices made here |
| 2025-12 to 2026-11 | Holdout: evaluated once, after the final specification is committed |

The holdout is not perfectly clean. Before writing this, we read a public write-up that covers
funding carry on Binance through 2026 and reports a weak net result. H1 on the holdout is
therefore confirmatory evidence, not a surprise test.

## Portfolio

- Universe: top 50 crypto perpetuals by trailing 30-day median volume, point in time.
- Long the top quintile, short the bottom quintile, equal weight, dollar neutral, gross 1.
- Weekly rebalance. Results are averaged over all 7 rebalance weekdays, because one arbitrary
  start day can flatter a result.
- Signal at the close of day D (24:00 UTC). Fill at the open of D+1. A one-day-delayed fill is
  always reported next to it.
- A contract that stops trading is closed at its last traded price, with full costs.

## Costs

| Component | Base case | Stress |
|---|---:|---:|
| Taker fee per side | 5 bps | 5 bps |
| Slippage per side, volume rank 1-10 | 2 bps | 4 bps |
| Slippage per side, volume rank 11-50 | 5 bps | 10 bps |
| Funding | Actual payments | Actual payments |

Slippage is an assumption, not a measurement. The break-even cost is reported so that readers can
apply their own number.

## Evaluation

- Rank IC with Newey-West t-statistics, and IC decay by horizon.
- Purged walk-forward. The embargo equals the holding period.
- Net Sharpe with a block-bootstrap 95% interval, and the deflated Sharpe ratio using the logged
  number of trials.
- Turnover, maximum drawdown, results per year, and beta to BTC.
- Success means: deflated Sharpe probability above 95% in development **and** a positive net
  Sharpe in the holdout. Anything else is reported as a negative result.

## Trial log

| # | Date | Specification | Reason | Result |
|---|---|---|---|---|

## Amendments

All made on 2026-12-24 while cleaning data, before any factor return was computed.

1. The development period starts on 2020-08-01 instead of 2020-01. Earlier, fewer than 25 contracts
   qualify, so a quintile would hold only a handful of coins.
2. A reused ticker is split into separate contracts, and each one restarts its 60-day history.
3. The archive lacks funding data for parts of ICP, TLM and BNX in 2021 to 2023 (0.48% of universe
   contract-days). Those contract-days get no H1 signal, and any funding they would have paid or
   earned is reported as unknown rather than zero.
