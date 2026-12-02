"""
data.py - loads the plan definition and the saved price files

Data flow: refresh_prices.py -> prices/*.csv -> data.py -> metrics.py -> rules.py -> main.py
Used by: main.py on every request, scripts/refresh_prices.py for the ticker list

The API never calls Yahoo, it only reads the CSVs refresh_prices.py saved
That keeps requests fast, results repeatable, and the demo works offline
"""

import json
import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """
    Folder that holds plan.json and prices/

    Normally backend/, but tests set FUND_DATA_DIR to point at tests/fixtures/
    so they never touch real market data
    I read the variable on every call (not at import) so a test can change it any time
    """
    override = os.environ.get("FUND_DATA_DIR")
    return Path(override) if override else BACKEND_DIR


def load_plan() -> dict:
    """Read plan.json (sponsor, lineup, rule thresholds) into a dict"""
    with open(data_dir() / "plan.json", encoding="utf-8") as plan_file:
        return json.load(plan_file)


def load_prices(ticker: str) -> pd.Series:
    """
    Read prices/<ticker>.csv and return the daily closes

    CSV columns are date,close
    Result is a Series indexed by date, oldest first
    e.g. rows "2024-01-02,30.1" and "2024-01-03,30.4" -> Series [30.1, 30.4]
    """
    csv_path = data_dir() / "prices" / f"{ticker}.csv"
    frame = pd.read_csv(csv_path, parse_dates=["date"])
    series = pd.Series(frame["close"].values, index=pd.DatetimeIndex(frame["date"]), name=ticker)
    return series.sort_index()


def all_tickers(plan: dict) -> list[str]:
    """
    Every distinct ticker the plan needs (each fund's proxy and benchmark)

    refresh_prices.py uses this to know what to download
    CASH.TO is both proxy and benchmark for the money market fund but only shows up once
    """
    tickers = []
    for fund in plan["lineup"]:
        for ticker in (fund["proxy_ticker"], fund["benchmark_ticker"]):
            if ticker not in tickers:
                tickers.append(ticker)
    return tickers


def last_quarter_end(today: date) -> date:
    """
    Most recent completed quarter-end on or before today (Mar 31, Jun 30, Sep 30, Dec 31)

    today = 2026-11-15 -> 2026-09-30
    today = 2026-12-31 -> 2026-12-31 (the quarter ends today)
    today = 2026-02-10 -> 2025-12-31
    """
    quarter_ends = [(3, 31), (6, 30), (9, 30), (12, 31)]
    # go through this year's quarter-ends newest first, then last year's
    for year in (today.year, today.year - 1):
        for month, day in reversed(quarter_ends):
            candidate = date(year, month, day)
            if candidate <= today:
                return candidate
    raise ValueError(f"No quarter-end found for {today}")  # can't happen in practice


def recent_quarter_ends(today: date, count: int = 4) -> list[date]:
    """
    Last `count` completed quarter-ends, newest first

    today = 2026-11-15, count = 4 -> [2026-09-30, 2026-06-30, 2026-03-31, 2025-12-31]
    """
    quarter_ends = []
    current = last_quarter_end(today)
    for _ in range(count):
        quarter_ends.append(current)
        # last day of the month before this quarter-end's month is always earlier
        # (Dec 31 -> Nov 30, Mar 31 -> Feb 28) so last_quarter_end of it is the previous one
        last_day_of_previous_month = current.replace(day=1) - timedelta(days=1)
        current = last_quarter_end(last_day_of_previous_month)
    return quarter_ends


def is_quarter_end(day: date) -> bool:
    """True for Mar 31, Jun 30, Sep 30 and Dec 31"""
    return (day.month, day.day) in {(3, 31), (6, 30), (9, 30), (12, 31)}
