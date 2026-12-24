import json
import re
from pathlib import Path

import pytest

SNAPSHOT = Path(__file__).parents[1] / "serving" / "snapshot.json"
REPORT = Path(__file__).parents[1] / "reports" / "holdout.md"


def test_api_results_match_the_published_holdout_report():
    results = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["results"]["holdout"]
    report = REPORT.read_text(encoding="utf-8")
    low, high = re.search(r"95% interval \| (\S+) to (\S+) \|", report).groups()
    ratio = re.search(r"Net Sharpe \| (\S+) \|", report).group(1)
    published = [float(ratio), float(low), float(high)]
    assert [results[k] for k in ("net_sharpe", "interval_low", "interval_high")] == published


def test_committed_portfolios_are_dollar_neutral():
    days = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["days"]
    for rows in days.values():
        assert sum(row["weight"] for row in rows) == pytest.approx(0, abs=1e-4)
