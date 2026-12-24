import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from perpfactors.api import create_app

SIGNALS = dict.fromkeys(
    [f"{kind}_{days}d" for kind in ("funding", "momentum") for days in (7, 14, 30)], 0.01
)


def row(symbol: str, weight: float, rank: int) -> dict:
    return {"symbol": symbol, "weight": weight, "volume_rank": rank, **SIGNALS}


@pytest.fixture
def client(tmp_path) -> TestClient:
    period = {
        "start": "2024-01-01",
        "end": "2024-12-31",
        "net_sharpe": 1.0,
        "interval_low": -0.5,
        "interval_high": 2.5,
        "max_drawdown": -0.2,
    }
    results = {"verdict": "unconfirmed", "trials": 15, "development": period, "holdout": period}
    days = {
        "2025-01-01": [row("AUSDT", 0.1, 1), row("BUSDT", -0.1, 2)],
        "2025-01-02": [
            row("BUSDT", 0.2, 1),
            row("CUSDT", 0.0, 3) | {"funding_7d": None},
            row("AUSDT", -0.2, 2),
        ],
    }
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps({"days": days, "results": results}))
    return TestClient(create_app(path))


def test_health_reports_the_covered_days(client):
    body = client.get("/health").json()
    assert body == {
        "status": "ok",
        "first_signal_date": "2025-01-01",
        "last_signal_date": "2025-01-02",
    }


def test_portfolio_defaults_to_the_latest_day_and_hides_zero_weights(client):
    body = client.get("/portfolio").json()
    assert body["signal_date"] == "2025-01-02"
    assert [p["symbol"] for p in body["positions"]] == ["BUSDT", "AUSDT"]
    assert (body["gross_exposure"], body["net_exposure"]) == (0.4, 0.0)
    assert body["positions"][0]["notional"] is None


def test_capital_is_turned_into_signed_notionals(client):
    body = client.get("/portfolio", params={"signal_date": "2025-01-01", "capital": 5000}).json()
    assert [p["notional"] for p in body["positions"]] == [500.0, -500.0]


@pytest.mark.parametrize(
    ("params", "status"),
    [
        ({"signal_date": "2020-01-01"}, 404),
        ({"signal_date": "yesterday"}, 422),
        ({"capital": -1}, 422),
    ],
)
def test_bad_requests_get_a_clear_status(client, params, status):
    assert client.get("/portfolio", params=params).status_code == status


def test_coin_history_ignores_case_and_keeps_missing_signals_as_null(client):
    assert len(client.get("/coins/ausdt").json()["days"]) == 2
    assert client.get("/coins/CUSDT").json()["days"][0]["funding_7d"] is None
    assert client.get("/coins/NOPE").status_code == 404


def test_results_carry_the_verdict_and_interval(client):
    body = client.get("/results").json()
    assert body["verdict"] == "unconfirmed"
    assert body["holdout"]["interval_low"] == -0.5


def test_only_the_portfolio_site_may_call_from_a_browser(client):
    def allowed(origin: str) -> str | None:
        response = client.get("/health", headers={"Origin": origin})
        return response.headers.get("access-control-allow-origin")

    assert allowed("https://hamkhadafi.github.io") == "https://hamkhadafi.github.io"
    assert allowed("https://example.com") is None


def test_api_does_not_import_the_research_stack():
    # The Docker image installs only FastAPI and uvicorn.
    code = "import sys, perpfactors.api; print({'pandas', 'numpy'} & set(sys.modules))"
    output = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert output.strip() == "set()"
