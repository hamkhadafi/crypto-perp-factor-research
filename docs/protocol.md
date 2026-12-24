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

All trials ran on the development period. The code was committed before the first run. Net Sharpe
ratios need the intervals next to them, which are in
[the development report](../reports/development.md).

| # | Date | Specification | Reason | Net Sharpe |
|---|---|---|---|---:|
| 1 | 2026-12-24 | carry_7d | Planned (H1) | 0.30 |
| 2 | 2026-12-24 | carry_14d | Planned (H1) | 0.34 |
| 3 | 2026-12-24 | carry_30d | Planned (H1) | 1.29 |
| 4 | 2026-12-24 | momentum_7d | Planned (H2) | 0.04 |
| 5 | 2026-12-24 | momentum_14d | Planned (H2) | 0.89 |
| 6 | 2026-12-24 | momentum_30d | Planned (H2) | 0.76 |
| 7 | 2026-12-24 | combo_14d | Planned (H3) | 1.00 |
| 8 | 2026-12-24 | carry_7d_trim | Limit single-coin losses | 1.11 |
| 9 | 2026-12-24 | carry_14d_trim | Limit single-coin losses | 1.10 |
| 10 | 2026-12-24 | carry_30d_trim | Limit single-coin losses | 1.32 |
| 11 | 2026-12-24 | momentum_7d_trim | Limit single-coin losses | 0.27 |
| 12 | 2026-12-24 | momentum_14d_trim | Limit single-coin losses | 0.91 |
| 13 | 2026-12-24 | momentum_30d_trim | Limit single-coin losses | 0.74 |
| 14 | 2026-12-24 | combo_14d_trim | Limit single-coin losses | 1.41 |
| 15 | 2026-12-24 | ensemble_trim | Avoid picking a lookback | 1.42 |

Trials 1 to 7 are shown with the assumed slippage of 2 and 5 bps they first ran with. Trials 8 to 15
use the measured 0.4 and 1.5 bps. The development report shows all 15 with measured costs.

Diagnostics on these seven (per-coin PnL, delayed fill, double slippage) do not count as trials. A
rule added because of what they showed does.

## Amendments

All made on 2026-12-24 while cleaning data, before any factor return was computed.

1. The development period starts on 2020-08-01 instead of 2020-01. Earlier, fewer than 25 contracts
   qualify, so a quintile would hold only a handful of coins.
2. A reused ticker is split into separate contracts, and each one restarts its 60-day history.
3. The archive lacks funding data for parts of ICP, TLM and BNX in 2021 to 2023 (0.48% of universe
   contract-days). Those contract-days get no H1 signal. H2 can still hold them. The backtest books
   their funding as zero and the report states how much exposure that affects.

Registered on 2026-12-24 after trials 1 to 7 and before running anything below.

4. Daily trim (trials 8 to 14). At each daily open, a position larger than 1.5 times its target
   weight is traded back to target. It applies to longs and shorts, with full costs. The seven
   planned signals are rerun with it. The rule exists because of the MYX loss, so on the development
   period it is fitted to a known event and its gain there proves little.
5. Ensemble (trial 15). The average target weights of the seven signals, with the daily trim. This
   is the candidate for the holdout. Trials 1 to 3 showed that the choice of lookback was decided by
   one coin, so picking the best of them would mostly pick luck.
6. Slippage. The assumed 2 and 5 bps are replaced by the average half spread measured just after
   00:00 UTC in archived quotes, for ranks 1-10 and 11-50. The stress case doubles it. All 15 trials
   are reported with measured costs, and trials 1 to 7 keep their original numbers in the log.
7. Walk-forward. Every six months from 2022-08, pick the trial from 8 to 14 with the best net Sharpe
   ratio on all earlier data, leaving out the last 7 days, and hold it for the next six months.
8. Overfitting checks. Deflated Sharpe ratio of trial 15 with 15 trials, and the probability of
   backtest overfitting from combinatorially symmetric cross-validation on trials 1 to 14 with 16
   blocks.
9. Capacity. Orders walk a book with uniform depth inside 1% of the mid price. Depth comes from
   archived snapshots, scaled by each coin's trailing volume. Net Sharpe is reported for capital
   from $100k to $100m.

## Final specification

Frozen on 2026-12-24, before the holdout was opened. The holdout runs exactly this:

- Signals carry_7d, carry_14d, carry_30d, momentum_7d, momentum_14d, momentum_30d and combo_14d.
  Quintile weights of each, averaged.
- Top 50 universe, seven weekday sleeves, trades at the next open, daily trim at 1.5 times target.
- 5 bps fee, measured slippage of 0.4 and 1.5 bps, actual funding.
- Window 2025-12-01 to 2026-11-30, one run.

Where things stand before opening it: the deflated Sharpe probability in development is 93.7%, below
the 95% set above. That half of the success rule has failed, so even a positive holdout will be
reported as unconfirmed.

One year is a weak test. The standard error of an annual Sharpe ratio over one year is about 1. A
strategy with a true Sharpe ratio of 1 would still lose money in roughly one year out of six, and a
worthless one would make money in one out of two.

## Outcome

Run once on 2026-12-24 at commit 8d8ef54, which was already public on GitHub. The
[holdout report](../reports/holdout.md) is the unedited output.

| Condition set in advance | Result | Met |
|---|---|---|
| Deflated Sharpe probability above 95% in development | 93.7% | No |
| Positive net Sharpe ratio in the holdout | 1.08 (95% interval -0.40 to 2.64) | Yes |

Verdict: unconfirmed. The holdout is now used up. Any change to the strategy from here needs new data,
which means paper trading from December 2026 onwards.
