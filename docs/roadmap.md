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

- [x] Daily trim and ensemble, logged as trials 8 to 15
- [x] Spread and depth measured from order book archives, capacity curve
- [x] Walk-forward, deflated Sharpe, probability of backtest overfitting
- [x] Commit the final specification, then run the holdout once
- [x] FastAPI service for the latest portfolio, Docker image built in CI
- [ ] Results page that a recruiter can open without installing anything. **MVP ready to show**

## After the MVP (until March 2027)

- [ ] Refresh data and signals on a schedule, and track paper performance against the backtest
- [ ] Study guide in Indonesian: every method in the project, with exercises and interview questions
- [ ] Write-up on Medium
