"""
refresh_prices.py - downloads daily prices from Yahoo Finance and saves them as CSVs.

Where it fits in the data flow:
    Yahoo Finance -> THIS SCRIPT -> prices/<TICKER>.csv -> data.py -> ...

This is the ONLY place in the project that talks to Yahoo. Run it by hand
whenever you want fresher data:  python scripts/refresh_prices.py
The saved CSVs are committed to git, so the app works without running this.

Called by: a human (see "Getting started" in the README).
"""

import sys
import time
from pathlib import Path

import yfinance

# Make `from app.data import ...` work when running this file directly.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.data import all_tickers, load_plan  # noqa: E402

YEARS_OF_HISTORY = "6y"  # 5-year metrics need 5 years, plus a buffer for older quarter-ends
RETRIES = 3


def download_one_ticker(ticker: str):
    """
    Download ~6 years of daily adjusted closes for one ticker.

    "Adjusted" means dividends are folded into the price (auto_adjust=True), so
    price changes equal total return. Retries a few times because Yahoo
    occasionally rate-limits. Returns a DataFrame with columns date,close, or
    None if every attempt failed or returned no rows.
    """
    for attempt in range(1, RETRIES + 1):
        try:
            history = yfinance.Ticker(ticker).history(
                period=YEARS_OF_HISTORY, interval="1d", auto_adjust=True
            )
            if not history.empty:
                closes = history["Close"].dropna()
                frame = closes.rename("close").to_frame()
                # Yahoo gives timezone-aware timestamps; keep just the calendar date.
                frame.index = frame.index.tz_localize(None).normalize()
                frame.index.name = "date"
                return frame.reset_index()
        except Exception as error:  # network errors, rate limits, bad symbols
            print(f"  {ticker}: attempt {attempt} failed ({error})")
        time.sleep(2 * attempt)  # wait a little longer after each failure
    return None


def main() -> int:
    """Download every ticker in the plan, save CSVs, print a summary. Returns exit code."""
    prices_folder = BACKEND_DIR / "prices"
    prices_folder.mkdir(exist_ok=True)

    failed = []
    print(f"{'ticker':<10} {'first date':<12} {'last date':<12} {'rows':>5}")
    for ticker in all_tickers(load_plan()):
        frame = download_one_ticker(ticker)
        if frame is None:
            failed.append(ticker)
            print(f"{ticker:<10} FAILED")
            continue
        frame["close"] = frame["close"].round(4)
        frame.to_csv(prices_folder / f"{ticker}.csv", index=False)
        first_date = frame["date"].iloc[0].date()
        last_date = frame["date"].iloc[-1].date()
        print(f"{ticker:<10} {first_date!s:<12} {last_date!s:<12} {len(frame):>5}")

    if failed:
        print(f"\nFAILED tickers (old CSVs, if any, were left untouched): {', '.join(failed)}")
        return 1
    print("\nAll tickers downloaded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
