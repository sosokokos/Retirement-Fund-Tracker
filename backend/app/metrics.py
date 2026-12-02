"""
metrics.py - the finance math: returns, volatility and Sharpe ratio.

Where it fits in the data flow:
    data.py (price Series) -> THIS FILE -> rules.py -> main.py

Every function takes a pandas Series of daily prices whose index is the date
and whose values are the closing prices (oldest first). No function here reads
files or calls the network, so each one can be tested with a tiny hand-made
price list.

Called by: main.py (to build each fund's numbers), rules.py (indirectly, via
the numbers main.py passes in), tests/test_metrics.py.
"""

import math
from datetime import date

import pandas as pd

TRADING_DAYS_PER_YEAR = 252  # the usual count of days markets are open in a year
CALENDAR_DAYS_PER_YEAR = 365.25  # the .25 accounts for leap years


def total_return(prices: pd.Series) -> float:
    """
    Growth from the first price to the last, as a decimal.

    Formula: last price / first price - 1
    Example: prices 100 -> 120 gives 120 / 100 - 1 = 0.20 (a 20% total return).
    """
    return float(prices.iloc[-1] / prices.iloc[0] - 1)


def annualized_return(prices: pd.Series) -> float:
    """
    The yearly growth rate that would produce the same total return.

    Formula: (1 + total return) ^ (365.25 / calendar days) - 1
    Example: prices 100 -> 120 over 2 years (730.5 days): total return 20%,
             annualized = 1.20 ^ (365.25 / 730.5) - 1 = 1.20 ^ 0.5 - 1 ≈ 9.54%.
    Annualizing lets us compare a 3-year fund with a 5-year fund fairly.
    """
    calendar_days = (prices.index[-1] - prices.index[0]).days
    years = calendar_days / CALENDAR_DAYS_PER_YEAR
    return float((1 + total_return(prices)) ** (1 / years) - 1)


def annualized_volatility(prices: pd.Series) -> float:
    """
    How much the price bounces around, scaled to a one-year figure.

    Formula: standard deviation of daily % changes x sqrt(252)
    Example: daily changes of +10%, -10%, +21.21% have a standard deviation of
             about 0.1581, so volatility = 0.1581 x sqrt(252) ≈ 2.51 (251%,
             a deliberately wild example; real funds are usually 5%-20%).
    We multiply by sqrt(252) (not 252) because random daily moves add up like
    the square root of time.
    """
    daily_changes = prices.pct_change().dropna()
    return float(daily_changes.std() * math.sqrt(TRADING_DAYS_PER_YEAR))


def sharpe_ratio(prices: pd.Series, risk_free: float = 0.03) -> float | None:
    """
    Return earned above a "safe" rate, per unit of volatility.

    Formula: (annualized return - risk-free rate) / annualized volatility
    Example: annualized return 8%, risk-free 3%, volatility 10%:
             (0.08 - 0.03) / 0.10 = 0.5.
    A negative Sharpe means the fund earned less than the risk-free rate.
    Returns None when volatility is 0 (or can't be computed) because dividing
    by zero is meaningless.
    """
    volatility = annualized_volatility(prices)
    if math.isnan(volatility) or volatility == 0:
        return None
    return (annualized_return(prices) - risk_free) / volatility


def trailing_window(prices: pd.Series, as_of: date, years: int) -> pd.Series | None:
    """
    Cut out the prices from (as_of minus `years`) up to as_of.

    Markets are closed on weekends and holidays, so each end of the window uses
    the last available price ON OR BEFORE the requested date.
    Example: as_of = 2026-09-30, years = 3 -> window starts at the last price
             on or before 2023-09-30 (Friday 2023-09-29, since the 30th was a
             Saturday) and ends at the last price on or before 2026-09-30.
    Returns None when the price history doesn't reach back far enough.
    """
    end_date = pd.Timestamp(as_of)
    start_date = end_date - pd.DateOffset(years=years)

    prices_up_to_end = prices.loc[:end_date]
    prices_up_to_start = prices.loc[:start_date]
    if prices_up_to_start.empty:
        return None  # history starts after the window would begin

    first_day_in_window = prices_up_to_start.index[-1]
    return prices_up_to_end.loc[first_day_in_window:]
