# Crypto Perpetual Futures Factor Research

Do funding carry and momentum predict relative returns of crypto perpetual futures, and does
anything survive trading costs?

> **Status: week 1 of 3.** The data pipeline works. No factor has been backtested yet. The
> [research protocol](docs/protocol.md) was committed before looking at any returns.

## Problem

Most public crypto backtests share three flaws: they only include coins that still exist, they
ignore or guess away costs, and they show the best of many tries. This project is built around
avoiding them:

- **No survivorship bias.** Delisted contracts stay in the data, LUNA's collapse included.
- **Point-in-time universe.** Membership on a day uses only data available that day.
- **Counted trials.** Every variant is logged, and the Sharpe ratio is deflated accordingly.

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
    style F stroke-dasharray: 5 5
    style G stroke-dasharray: 5 5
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
uv run perpfactors report
uv run pytest
```

## Data

Daily bars and funding payments for every USDT-margined crypto perpetual in the
[Binance public archive](https://github.com/binance/binance-public-data/), January 2020 to November
2026: 700 contracts, of which 179 have stopped trading. 72 of the dead ones were once liquid enough
to be in the universe, so ignoring them would bias the results. Full checks are in the
[data quality report](reports/data_quality.md).

Problems found in the raw data and how they are handled:

| Problem | Effect if ignored | Handling |
|---|---|---|
| Tickers reused by another coin, such as `LITUSDT` | A fake +513% day | Split when the open breaks from the previous close |
| Tokenised stocks and ETFs listed next to coins | Universe is no longer crypto | Reviewed exclusion list, checked against weekend volume |
| Zero-volume bars after a delisting | Dead coins look like calm assets | Dropped |
| Days missing from monthly files, such as 26-28 Feb 2022 | Holes in many coins at once | Filled from daily files |
| Funding stamped at midnight | Look-ahead in the carry signal | Separate series for signals and PnL |

## Results

To be filled in week 3 from the holdout run, net of costs, with confidence intervals and the number
of trials. Negative results will be reported too.

## Limitations

- Prices and funding come from one exchange.
- Funding data is missing for 0.48% of universe contract-days (ICP, TLM and BNX).
- Slippage is an assumption until it is estimated from order book data.
- The non-crypto exclusion list is curated by hand.

## What I learned

To be written at the end of each milestone.

## License

MIT for the code. Market data belongs to its provider and is not redistributed here. This is
research, not investment advice.
