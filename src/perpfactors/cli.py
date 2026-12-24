"""Command line entry point: download -> extract -> repair -> build -> report -> develop."""

import argparse
from pathlib import Path

import pandas as pd

from perpfactors import archive
from perpfactors.config import load_paths
from perpfactors.extract import load_bars, load_funding, load_many, missing_days
from perpfactors.panel import build_panel
from perpfactors.quality import render_report
from perpfactors.research import render, run_trials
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


def develop() -> None:
    """Backtest the registered trials on the development period."""
    paths = load_paths()
    results = run_trials(pd.read_parquet(paths.panel), pd.read_parquet(paths.universe))
    Path("reports/development.md").write_text(render(results), encoding="utf-8", newline="\n")
    pd.DataFrame({name: r.summary for name, r in results.items()}).T.to_csv(
        "reports/development.csv", index_label="trial", float_format="%.6f", lineterminator="\n"
    )
    daily = pd.concat({name: r.daily for name, r in results.items()}, axis=1)
    daily.columns = [f"{trial}.{column}" for trial, column in daily.columns]
    daily.to_parquet(paths.root / "development_daily.parquet")
    print("wrote reports/development.md and reports/development.csv")


COMMANDS = {
    "download": download,
    "extract": extract,
    "repair": repair,
    "build": build,
    "report": report,
    "develop": develop,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="perpfactors", description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    COMMANDS[parser.parse_args().command]()


if __name__ == "__main__":
    main()
