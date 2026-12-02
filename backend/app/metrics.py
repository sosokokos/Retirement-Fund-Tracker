"""
metrics.py - the finance math: returns, volatility, Sharpe

Data flow: data.py (price Series) -> metrics.py -> rules.py -> main.py
Used by: main.py to build each fund's numbers, tests/test_metrics.py

Every function takes a pandas Series of daily prices (index = date, oldest first)
Nothing in here reads files or hits the network so each one is easy to test by hand
"""

import math
from datetime import date

import pandas as pd

TRADING_DAYS_PER_YEAR = 252  # roughly how many days the market is open in a year
CALENDAR_DAYS_PER_YEAR = 365.25  # the .25 covers leap years


def total_return(prices: pd.Series) -> float:
    """
    Growth from the first price to the last, as a decimal

    last / first - 1
    100 -> 120 gives 120 / 100 - 1 = 0.20 (20%)
    """
    return float(prices.iloc[-1] / prices.iloc[0] - 1)


def annualized_return(prices: pd.Series) -> float:
    """
    The yearly growth rate that gives the same total return

    (1 + total return) ^ (365.25 / calendar days) - 1
    100 -> 120 over 730.5 days (2 years): 1.20 ^ (365.25 / 730.5) - 1 = 1.20 ^ 0.5 - 1 ≈ 9.54%
    Annualizing lets a 3-year number sit next to a 5-year number fairly
    """
    calendar_days = (prices.index[-1] - prices.index[0]).days
    years = calendar_days / CALENDAR_DAYS_PER_YEAR
    return float((1 + total_return(prices)) ** (1 / years) - 1)


def annualized_volatility(prices: pd.Series) -> float:
    """
    How much the price bounces around, scaled up to one year

    standard deviation of daily % changes x sqrt(252)
    daily changes of +10%, -10%, +21.21% have a std of about 0.1581
    so volatility = 0.1581 x sqrt(252) ≈ 2.51 (a wild example, real funds are more like 5-20%)
    sqrt(252) and not 252 because random daily moves add up like the square root of time
    """
    daily_changes = prices.pct_change().dropna()
    return float(daily_changes.std() * math.sqrt(TRADING_DAYS_PER_YEAR))


def sharpe_ratio(prices: pd.Series, risk_free: float = 0.03) -> float | None:
    """
    Return above a "safe" rate, per unit of volatility

    (annualized return - risk-free rate) / annualized volatility
    8% return, 3% risk-free, 10% volatility -> (0.08 - 0.03) / 0.10 = 0.5
    Negative means the fund earned less than the risk-free rate
    Returns None when volatility is 0 (or can't be computed) since we can't divide by it
    """
    volatility = annualized_volatility(prices)
    if math.isnan(volatility) or volatility == 0:
        return None
    return (annualized_return(prices) - risk_free) / volatility


def trailing_window(prices: pd.Series, as_of: date, years: int) -> pd.Series | None:
    """
    Cut out the prices from (as_of minus `years`) up to as_of

    Markets close on weekends and holidays so each end of the window uses
    the last price on or before the date
    as_of = 2026-09-30, years = 3 -> starts at the last price on or before 2023-09-30
    (Friday 2023-09-29, since the 30th was a Saturday) and ends at the last price on or before 2026-09-30
    Returns None if the history doesn't go back far enough
    """
    end_date = pd.Timestamp(as_of)
    start_date = end_date - pd.DateOffset(years=years)

    prices_up_to_end = prices.loc[:end_date]
    prices_up_to_start = prices.loc[:start_date]
    if prices_up_to_start.empty:
        return None  # data starts after the window would begin

    first_day_in_window = prices_up_to_start.index[-1]
    return prices_up_to_end.loc[first_day_in_window:]
