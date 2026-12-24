"""Command line entry point.

Order: download, extract, repair, build, report, liquidity, develop, holdout, snapshot, site.
"""

import argparse
from dataclasses import replace
from pathlib import Path

import pandas as pd

from perpfactors import archive, charts
from perpfactors.config import DEV_END, HOLDOUT_END, load_paths
from perpfactors.extract import load_bars, load_funding, load_many, missing_days
from perpfactors.liquidity import DEPTH_DAYS, QUOTE_DAYS, sample
from perpfactors.panel import build_panel
from perpfactors.quality import render_report
from perpfactors.report import render, render_holdout, render_liquidity, run_checks
from perpfactors.research import final_backtest, run_study
from perpfactors.site import build_site_data, carry_with_and_without_coin, write_site_data
from perpfactors.snapshot import build_snapshot, write_snapshot
from perpfactors.symbols import is_crypto_perp
from perpfactors.universe import build_universe


def _tickers(raw: Path) -> list[str]:
    names = (path.name for path in (raw / "klines").iterdir())
    return sorted(n for n in names if is_crypto_perp(n) and not n.endswith("SETTLED"))


def download() -> None:
    raw = load_paths().raw
    for kind in ("klines", "fundingRate"):
        symbols = [s for s in archive.list_symbols(kind) if is_crypto_perp(s)]
        fetched, present = archive.sync(kind, symbols, raw)
        print(f"{kind}: {len(symbols)} contracts, {fetched} files fetched, {present} up to date")


def extract() -> None:
    paths = load_paths()
    tickers = _tickers(paths.raw)
    bars = load_many(load_bars, tickers, paths.raw)
    bars.to_parquet(paths.bars, index=False)
    funding = load_many(load_funding, tickers, paths.raw)
    funding.to_parquet(paths.funding, index=False)
    print(f"{len(tickers)} tickers, {len(bars):,} bars, {len(funding):,} funding events")


def repair() -> None:
    """Fill days the monthly files lack with single-day files."""
    paths = load_paths()
    bars = pd.read_parquet(paths.bars)
    missing = missing_days(bars, end=bars["date"].max())
    count = archive.sync_daily_bars(missing, paths.raw)
    repaired = load_many(load_bars, missing, paths.raw)
    bars = pd.concat([bars[~bars["ticker"].isin(missing)], repaired], ignore_index=True)
    bars.to_parquet(paths.bars, index=False)
    print(f"{len(missing)} tickers with missing days, {count} days available as daily files")


def build() -> None:
    paths = load_paths()
    panel = build_panel(pd.read_parquet(paths.bars), pd.read_parquet(paths.funding))
    panel.to_parquet(paths.panel, index=False)
    universe = build_universe(panel)
    universe.to_parquet(paths.universe, index=False)
    print(f"panel: {len(panel):,} rows, universe: {len(universe):,} rows")


def report() -> None:
    paths = load_paths()
    text = render_report(pd.read_parquet(paths.panel), pd.read_parquet(paths.universe))
    target = Path("reports/data_quality.md")
    target.parent.mkdir(exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {target}")


def liquidity() -> None:
    """Measure spread and depth from order book archives. Slow, and only needed once."""
    paths = load_paths()
    universe = pd.read_parquet(paths.universe)
    measured = {}
    for kind, days in (("bookTicker", QUOTE_DAYS), ("bookDepth", DEPTH_DAYS)):
        target = paths.root / f"{kind}.parquet"
        if not target.exists():
            sample(universe, kind, days, paths.raw / "orderbook").to_parquet(target, index=False)
        measured[kind] = pd.read_parquet(target)
    text = render_liquidity(measured["bookTicker"], measured["bookDepth"])
    Path("reports/liquidity.md").write_text(text, encoding="utf-8", newline="\n")
    print("wrote reports/liquidity.md")


def develop() -> None:
    """Run the registered trials and the overfitting checks on the development period."""
    paths = load_paths()
    study = run_study(pd.read_parquet(paths.panel), pd.read_parquet(paths.universe))
    text = render(study, run_checks(study))
    Path("reports/development.md").write_text(text, encoding="utf-8", newline="\n")
    pd.DataFrame({name: r.summary for name, r in study.trials.items()}).T.to_csv(
        "reports/development.csv", index_label="trial", float_format="%.6f", lineterminator="\n"
    )
    charts.draw_all(study, Path("reports/figures"))
    study.net.to_parquet(paths.root / "development_net.parquet")
    print("wrote reports/development.md, development.csv and figures")


def holdout() -> None:
    """Evaluate the frozen specification on the last twelve months. Runs once."""
    target = Path("reports/holdout.md")
    if target.exists():
        raise SystemExit("The holdout has been used. See reports/holdout.md.")
    paths = load_paths()
    result = final_backtest(
        pd.read_parquet(paths.panel),
        pd.read_parquet(paths.universe),
        start=DEV_END + pd.Timedelta("1D"),
        end=HOLDOUT_END,
    )
    result = replace(result, daily=result.daily.loc[DEV_END + pd.Timedelta("1D") :])
    target.write_text(render_holdout(result), encoding="utf-8", newline="\n")
    result.daily.to_parquet(paths.root / "holdout_daily.parquet")
    print(f"wrote {target}")


def snapshot() -> None:
    """Freeze recent portfolios and the results for the API."""
    paths = load_paths()
    data = build_snapshot(
        pd.read_parquet(paths.panel),
        pd.read_parquet(paths.universe),
        pd.read_parquet(paths.root / "development_net.parquet"),
        pd.read_parquet(paths.root / "holdout_daily.parquet")["net"],
    )
    write_snapshot(data, Path("serving/snapshot.json"))
    print(f"wrote serving/snapshot.json with {len(data['days'])} days")


def site() -> None:
    """Export the numbers behind the results page."""
    paths = load_paths()
    panel, universe = pd.read_parquet(paths.panel), pd.read_parquet(paths.universe)
    data = build_site_data(
        run_study(panel, universe),
        carry_with_and_without_coin(panel, universe),
        pd.read_parquet(paths.root / "holdout_daily.parquet"),
    )
    write_site_data(data, Path("site/data.json"))
    print("wrote site/data.json")


COMMANDS = {
    "download": download,
    "extract": extract,
    "repair": repair,
    "build": build,
    "report": report,
    "liquidity": liquidity,
    "develop": develop,
    "holdout": holdout,
    "snapshot": snapshot,
    "site": site,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="perpfactors", description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    COMMANDS[parser.parse_args().command]()


if __name__ == "__main__":
    main()
