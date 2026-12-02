"""
data.py - reads the plan definition and the saved price files.

Where it fits in the data flow:
    refresh_prices.py -> prices/*.csv -> data.py -> metrics.py -> rules.py -> main.py

Called by: main.py (every API request), report.py (via main.py), scripts/refresh_prices.py
(to learn which tickers to download).

The API NEVER calls Yahoo Finance. It only reads the CSV files saved by
scripts/refresh_prices.py. That keeps requests fast, makes results reproducible,
and lets the demo work offline.
"""

import json
import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """
    Return the folder that holds plan.json and the prices/ folder.

    Normally this is the backend/ folder. Tests set the FUND_DATA_DIR
    environment variable to point at tests/fixtures/ instead, so tests never
    depend on real market data. It is read on every call (not once at import)
    so a test can change it at any time.
    """
    override = os.environ.get("FUND_DATA_DIR")
    return Path(override) if override else BACKEND_DIR


def load_plan() -> dict:
    """Read plan.json (sponsor, lineup, rule thresholds) and return it as a dict."""
    with open(data_dir() / "plan.json", encoding="utf-8") as plan_file:
        return json.load(plan_file)


def load_prices(ticker: str) -> pd.Series:
    """
    Read prices/<ticker>.csv and return daily closing prices.

    The CSV has two columns: date,close. The result is a pandas Series whose
    index is the date (sorted oldest to newest) and whose values are the prices.
    Example: prices/XIU.TO.csv with rows "2024-01-02,30.1" and "2024-01-03,30.4"
    gives a Series [30.1, 30.4] indexed by those two dates.
    """
    csv_path = data_dir() / "prices" / f"{ticker}.csv"
    frame = pd.read_csv(csv_path, parse_dates=["date"])
    series = pd.Series(frame["close"].values, index=pd.DatetimeIndex(frame["date"]), name=ticker)
    return series.sort_index()


def all_tickers(plan: dict) -> list[str]:
    """
    List every distinct ticker the plan needs: each fund's proxy and benchmark.

    Used by refresh_prices.py to know what to download. Example: CASH.TO is both
    the proxy and benchmark of the money market fund, but appears only once.
    """
    tickers = []
    for fund in plan["lineup"]:
        for ticker in (fund["proxy_ticker"], fund["benchmark_ticker"]):
            if ticker not in tickers:
                tickers.append(ticker)
    return tickers


def last_quarter_end(today: date) -> date:
    """
    Return the most recent COMPLETED calendar quarter-end on or before `today`.

    Quarter-ends are Mar 31, Jun 30, Sep 30 and Dec 31.
    Examples: today = 2026-11-15 -> 2026-09-30
              today = 2026-12-31 -> 2026-12-31 (the quarter ends today)
              today = 2026-02-10 -> 2025-12-31
    """
    quarter_ends = [(3, 31), (6, 30), (9, 30), (12, 31)]
    # Walk back from this year's last quarter-end until we find one that has passed.
    for year in (today.year, today.year - 1):
        for month, day in reversed(quarter_ends):
            candidate = date(year, month, day)
            if candidate <= today:
                return candidate
    raise ValueError(f"No quarter-end found for {today}")  # unreachable in practice


def recent_quarter_ends(today: date, count: int = 4) -> list[date]:
    """
    Return the last `count` completed quarter-ends, newest first.

    Example: today = 2026-11-15, count = 4 ->
             [2026-09-30, 2026-06-30, 2026-03-31, 2025-12-31]
    """
    quarter_ends = []
    current = last_quarter_end(today)
    for _ in range(count):
        quarter_ends.append(current)
        # The last day of the month before this quarter-end's month is always
        # before the quarter-end (Dec 31 -> Nov 30, Mar 31 -> Feb 28), so
        # last_quarter_end() of that day is the previous quarter-end.
        last_day_of_previous_month = current.replace(day=1) - timedelta(days=1)
        current = last_quarter_end(last_day_of_previous_month)
    return quarter_ends


def is_quarter_end(day: date) -> bool:
    """True if `day` is Mar 31, Jun 30, Sep 30 or Dec 31."""
    return (day.month, day.day) in {(3, 31), (6, 30), (9, 30), (12, 31)}
