"""
make_fixtures.py - regenerates the tiny test data in this folder (plan.json + prices/*.csv).

The prices are made-up smooth curves (not real markets) so the test results are
predictable. Run from backend/:  python tests/fixtures/make_fixtures.py
The generated files are committed, so you only need to run this to change them.
"""

import json
import math
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
WEEKDAYS = pd.bdate_range("2020-01-01", "2026-12-31")


def curve(daily_growth: float, wiggle: float, start_index: int = 0) -> pd.Series:
    """Prices = 100 * exp(growth * day + wiggle * sin(day / 7)), starting at weekday `start_index`."""
    days = WEEKDAYS[start_index:]
    values = [100 * math.exp(daily_growth * i + wiggle * math.sin(i / 7)) for i in range(len(days))]
    return pd.Series(values, index=days)


SERIES = {
    "BENCH.TO": curve(0.0003, 0.010),          # the benchmark everything is compared with
    "GOOD.TO": curve(0.0003, 0.010),           # identical to the benchmark -> excess return 0
    "BAD.TO": curve(0.0001, 0.030),            # grows slower and wiggles more -> trails the benchmark
    "CASHY.TO": curve(0.0001, 0.0, 600),       # starts in 2022: too short for a 5-year window
}

PLAN = {
    "plan_id": "TEST01",
    "sponsor_name": "Test Sponsor Ltd.",
    "plan_type": "DC Pension Plan",
    "default_fund": "GOOD_FUND",
    "mer_as_of": "2026-12-01",
    "rules": {"max_excess_shortfall_3y": -0.005, "max_sharpe_shortfall_3y": -0.20, "max_mer": 0.0075},
    "lineup": [
        {"fund_code": "GOOD_FUND", "name": "Good Fund", "asset_class": "Canadian Equity",
         "proxy_ticker": "GOOD.TO", "benchmark_ticker": "BENCH.TO", "mer": 0.0025, "fees_only": False},
        {"fund_code": "BAD_FUND", "name": "Bad Fund", "asset_class": "US Equity",
         "proxy_ticker": "BAD.TO", "benchmark_ticker": "BENCH.TO", "mer": 0.0150, "fees_only": False},
        {"fund_code": "MM", "name": "Money Market Fund", "asset_class": "Cash",
         "proxy_ticker": "CASHY.TO", "benchmark_ticker": "CASHY.TO", "mer": None, "fees_only": True},
    ],
}

if __name__ == "__main__":
    (FOLDER / "prices").mkdir(exist_ok=True)
    for ticker, series in SERIES.items():
        frame = pd.DataFrame({"date": series.index.date, "close": series.round(4).values})
        frame.to_csv(FOLDER / "prices" / f"{ticker}.csv", index=False)
    (FOLDER / "plan.json").write_text(json.dumps(PLAN, indent=2) + "\n")
    print("fixtures written")
