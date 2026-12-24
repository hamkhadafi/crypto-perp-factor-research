# Crypto Perpetual Futures Factor Research

Do funding carry and momentum predict relative returns of crypto perpetual futures, and does
anything survive trading costs?

Status, 24 December 2026: week 2 of 3. All seven planned backtests have run on 2020-2025 data. The
last twelve months are untouched and will be used once, at the end.

## Problem

It is easy to make a crypto backtest look good. Drop the coins that died, skip the trading costs, or
try fifty variants and show the best one. I wanted to see what is left when none of that is allowed.

The data keeps delisted contracts, LUNA's collapse included. The coins eligible on a given day are
picked using only data up to that day. The hypotheses, costs and holdout period are written down in a
[protocol](docs/protocol.md) that was committed before any factor return was computed, and every
backtest is logged there.

## Architecture

```mermaid
flowchart LR
    A[Binance public archive] -->|download, MD5 check| B[Raw zips]
    B -->|extract, repair gaps| T[Bars and funding tables]
    T -->|split reused tickers, join funding| C[Daily panel]
    C --> D[Point-in-time universe]
    C --> E[Quality report]
    D --> F[Signals and IC]
    F --> G[Backtest net of costs]
    G --> H[Walk-forward, deflated Sharpe]
    H --> I[FastAPI service]
    style H stroke-dasharray: 5 5
    style I stroke-dasharray: 5 5
```

Dashed steps are planned, see the [roadmap](docs/roadmap.md).

## Run it

Requires [uv](https://docs.astral.sh/uv/). No API key or GPU.

```bash
uv sync
uv run perpfactors download  # about 45,000 small files, resumable
uv run perpfactors extract
uv run perpfactors repair
uv run perpfactors build
uv run perpfactors report    # data checks
uv run perpfactors develop   # the seven backtests, under a minute
uv run pytest
```

## Data

Daily bars and funding payments for every USDT-margined crypto perpetual in the
[Binance public archive](https://github.com/binance/binance-public-data/), January 2020 to November
2026: 700 contracts, of which 179 have stopped trading. 72 of the dead ones were once liquid enough
to be in the universe, so ignoring them would bias the results. The
[data quality report](reports/data_quality.md) has the full checks. The raw files needed five fixes:

| Problem | Effect if ignored | Handling |
|---|---|---|
| Tickers reused by another coin, such as `LITUSDT` | A fake +513% day | Split when the open breaks from the previous close |
| Tokenised stocks and ETFs listed next to coins | Universe is no longer crypto | Reviewed exclusion list, checked against weekend volume |
| Zero-volume bars after a delisting | Dead coins look like calm assets | Dropped |
| Days missing from monthly files, such as 26-28 Feb 2022 | Holes in many coins at once | Filled from daily files |
| Funding stamped at midnight | Look-ahead in the carry signal | Separate series for signals and PnL |

## Results so far

Development period, August 2020 to November 2025. Long the top fifth of 50 coins, short the bottom
fifth, rebalanced weekly, net of fees, assumed slippage and funding.

| Signal | Net Sharpe | 95% interval | Net Sharpe without MYX |
|---|---:|---:|---:|
| Carry, 7 days | 0.30 | -0.58 to 2.09 | 1.27 |
| Carry, 14 days | 0.34 | -0.57 to 2.16 | 1.34 |
| Carry, 30 days | 1.29 | 0.29 to 2.15 | 1.12 |
| Momentum, 7 days | 0.04 | -0.72 to 0.85 | 0.23 |
| Momentum, 14 days | 0.89 | 0.13 to 1.63 | 0.84 |
| Momentum, 30 days | 0.76 | 0.08 to 1.41 | 0.62 |
| Combined, 14 days | 1.00 | -0.02 to 2.22 | 1.48 |

The 30-day carry looks like the winner, but most of its lead comes from one coin. MYX went from $1.31
to $16.60 in four days in September 2025. The 7-day and 14-day versions were short. Adding up the
daily losses, that one coin cost them 94% and 97% of equity. The 30-day version happened to be long
and gained 55%. Without MYX the three carry signals perform about the same.

Momentum has a different problem. Its rank correlation with next-week returns is close to zero, so
the profit comes from a few large movers and not from ordering coins well.

These intervals do not account for having tried seven variants. That correction and the holdout test
are next. Full tables: [development report](reports/development.md).

## Limitations

- Prices and funding come from one exchange.
- Funding data is missing for 0.48% of universe contract-days (ICP, TLM and BNX).
- Slippage is an assumption until it is estimated from order book data.
- Backtests use daily bars, so they miss margin calls inside the day. A portfolio short MYX would
  likely have been liquidated, which the numbers above do not show.
- Exchange position limits and market impact are ignored.
- The non-crypto exclusion list is curated by hand.

## What I learned

To be written at the end of each milestone.

## License

MIT for the code. Market data belongs to its provider and is not redistributed here. This is
research, not investment advice.
