# Crypto Perpetual Futures Factor Research

Do funding carry and momentum predict relative returns of crypto perpetual futures, and does
anything survive trading costs?

A mix of both earned a net Sharpe ratio of 1.42 on 2020-2025 data (95% interval 0.56 to 2.31). After
correcting for the 15 variants I tried, the evidence falls just short of the bar I set beforehand:
93.7% against 95%. The last twelve months are still sealed and will be used once.

![Growth of $1 in the ensemble](reports/figures/ensemble.png)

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
    style I stroke-dasharray: 5 5
```

The dashed step is planned, see the [roadmap](docs/roadmap.md).

## Run it

Requires [uv](https://docs.astral.sh/uv/). No API key or GPU.

```bash
uv sync
uv run perpfactors download  # about 45,000 small files, resumable
uv run perpfactors extract
uv run perpfactors repair
uv run perpfactors build
uv run perpfactors report    # data checks
uv run perpfactors liquidity # spread and depth from order book files
uv run perpfactors develop   # 15 backtests and overfitting checks, about 40 seconds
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

## What the data showed

All figures cover August 2020 to November 2025, net of a 5 bps fee, measured slippage and actual
funding payments. The [development report](reports/development.md) has every table.

### One coin decided which signal looked best

Carry means shorting coins whose holders pay high funding and buying those with low funding. I tested
it over 7, 14 and 30 days. The 30-day version won clearly, with a net Sharpe ratio of 1.33 against
0.34 and 0.38.

Then I split the profit by coin. MYX went from $1.31 to $16.60 in four days in September 2025. The two
shorter versions were short, and adding up the daily losses, it cost them 94% and 97% of equity. The
30-day version happened to be long. Without MYX the three score 1.17 to 1.40, and the 30-day version
is the lowest.

![Three carry lookbacks and the MYX spike](reports/figures/carry_myx.png)

### Picking the past winner did not work

Every six months from August 2022 I picked the signal with the best record so far and held it. That
earned a net Sharpe ratio of 0.36. Averaging all seven signals and picking nothing earned 1.08 over
the same days. The formal test agrees: with this set of signals, the best one on half of the data
lands in the bottom half of the field on the rest 63% of the time.

The final candidate is that average, registered before these checks ran. It also cuts any position
that grows past 1.5 times its target back to target each day. I added that rule after seeing the MYX loss, so its benefit
in this period is hindsight.

### Costs are small, capacity is limited

I had assumed slippage of 2 to 5 bps. Archived quotes from 2023 and 2024 show average half spreads of
0.4 bps for the ten most traded coins and 1.5 bps for the rest
([measurements](reports/liquidity.md)). Size matters more: walking the order book cuts the Sharpe
ratio to 1.34 at $10m and 0.69 at $100m.

## Limitations

- Prices and funding come from one exchange.
- Funding data is missing for 0.48% of universe contract-days (ICP, TLM and BNX).
- Spreads were measured in 2023 and 2024 only. They were probably wider in 2020 and 2021.
- Backtests use daily bars, so they miss margin calls inside the day. A portfolio short MYX would
  likely have been liquidated, which the numbers above do not show.
- Exchange position limits are ignored. Impact assumes the whole order hits the book at once.
- The non-crypto exclusion list is curated by hand.

## What I learned

To be written at the end of each milestone.

## License

MIT for the code. Market data belongs to its provider and is not redistributed here. This is
research, not investment advice.
