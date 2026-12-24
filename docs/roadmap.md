# Roadmap

Budget: about 6 to 12 hours per week.

## Week 1 (24-31 Dec 2026): trustworthy data

- [x] Repo, CI, research protocol committed before any backtest
- [x] Survivorship-free panel of bars and funding, with a data-quality report
- [x] Point-in-time universe with look-ahead tests

## Week 2 (1-7 Jan 2027): factors and an honest backtest

- [x] H1 and H2 signals, rank IC with Newey-West t-statistics, IC decay
- [x] Vectorised backtester: fees, slippage, funding, delisting; checked against a hand-worked case
- [x] The 7 planned trials on the development period, all logged

## Week 3 (8-14 Jan 2027): validation and MVP

- [ ] Purged walk-forward, block bootstrap, deflated Sharpe
- [ ] Decide how to limit single-coin risk, and log it as new trials
- [ ] Commit the final specification, then run the holdout once
- [ ] FastAPI endpoint for latest signals, Docker image built in CI
- [ ] README results, charts, "what I learned". **MVP ready to show**

## After the MVP (until March 2027)

- [ ] Replace assumed slippage with estimates from archived `bookDepth` snapshots
- [ ] Capacity analysis: how much capital before costs eat the signal
- [ ] Deploy the API and refresh data on a schedule
- [ ] Write-up on Medium
