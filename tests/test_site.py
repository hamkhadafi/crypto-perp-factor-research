import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).parents[1]
HTML = (ROOT / "site/index.html").read_text(encoding="utf-8").replace("\u2212", "-")
TEXT = " ".join(re.sub(r"<[^>]+>", " ", HTML).split())
DATA = json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))
HOLDOUT = (ROOT / "reports/holdout.md").read_text(encoding="utf-8")
DEVELOPMENT = (ROOT / "reports/development.md").read_text(encoding="utf-8")


def reported(report: str, label: str) -> str:
    return re.search(rf"^\| {re.escape(label)} \| (.+?) \|$", report, re.MULTILINE).group(1)


@pytest.mark.parametrize("label", ["Net Sharpe", "95% interval", "Maximum drawdown"])
def test_page_quotes_both_reports(label):
    assert reported(HOLDOUT, label) in TEXT
    assert reported(DEVELOPMENT, label) in TEXT


def test_page_quotes_the_weak_spots():
    assert reported(HOLDOUT, "Net return") in TEXT
    assert reported(HOLDOUT, "Net Sharpe without it") in TEXT
    assert reported(DEVELOPMENT, "Deflated Sharpe probability, 15 trials") in TEXT
    assert reported(HOLDOUT, "2026-11").lstrip("-") in TEXT


def test_chart_data_matches_the_development_table():
    row = pd.read_csv(ROOT / "reports/development.csv", index_col="trial").loc["ensemble_trim"]
    known = DATA["sources"]["known"]
    assert known["price"] == pytest.approx(float(row["price"]), abs=0.001)
    assert known["funding"] == pytest.approx(float(row["funding"]), abs=0.001)


def test_chart_descriptions_match_the_chart_data():
    growth = DATA["equity"]["growth"]
    frozen = DATA["equity"]["dates"].index(DATA["equity"]["frozen"])
    assert f"{growth[frozen]:.2f} dollars by November 2025" in HTML
    assert f"{growth[-1]:.2f} dollars by November 2026" in HTML
    losers = sum(pick["after"] < 0 for pick in DATA["walk_forward"])
    assert (losers, len(DATA["walk_forward"])) == (4, 7)


def test_every_local_reference_exists():
    class Collect(HTMLParser):
        targets: list[str] = []

        def handle_starttag(self, tag, attrs):
            self.targets += [v for k, v in attrs if k in ("href", "src") and v]

    parser = Collect()
    parser.feed(HTML)
    for target in parser.targets:
        if target.startswith("#"):
            assert f'id="{target[1:]}"' in HTML
        elif not target.startswith(("http", "mailto:")):
            assert (ROOT / "site" / target).exists()
