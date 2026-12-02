"""
test_metrics.py - checks metrics.py against answers worked out on paper.

Each test shows its hand calculation in a comment so you can redo it yourself.
Run with:  cd backend && pytest tests/test_metrics.py -v
"""

import math
from datetime import date

import pandas as pd
import pytest

from app.metrics import (
    annualized_return,
    annualized_volatility,
    sharpe_ratio,
    total_return,
    trailing_window,
)


def make_prices(values, start="2024-01-01", freq="D"):
    """Build a price Series from a plain list, one price per day starting at `start`."""
    index = pd.date_range(start, periods=len(values), freq=freq)
    return pd.Series(values, index=index, dtype=float)


# Prices 100, 110, 99, 120 on four consecutive days.
WILD_PRICES = make_prices([100, 110, 99, 120])


def test_total_return():
    # 120 / 100 - 1 = 0.20
    assert total_return(WILD_PRICES) == pytest.approx(0.20)


def test_total_return_negative():
    # 80 / 100 - 1 = -0.20
    assert total_return(make_prices([100, 90, 80])) == pytest.approx(-0.20)


def test_annualized_return_two_years():
    # Dates 2022-01-01 -> 2024-01-01 = 730 calendar days. Total return 20%.
    # years = 730 / 365.25 = 1.99863; annualized = 1.2 ^ (1 / 1.99863) - 1 = 0.09555
    prices = pd.Series([100.0, 120.0], index=pd.to_datetime(["2022-01-01", "2024-01-01"]))
    assert annualized_return(prices) == pytest.approx(1.2 ** (365.25 / 730) - 1)
    assert annualized_return(prices) == pytest.approx(0.0955, abs=0.0001)


def test_annualized_return_one_year_equals_total_return():
    # Exactly 365.25 days is hard to hit, but 365 days is close: 10% over 365 days
    # = 1.1 ^ (365.25 / 365) - 1 = 0.10007, within rounding of 10%.
    prices = pd.Series([100.0, 110.0], index=pd.to_datetime(["2023-01-01", "2024-01-01"]))
    assert annualized_return(prices) == pytest.approx(0.10, abs=0.001)


def test_volatility_hand_calculation():
    # Daily changes: 110/100-1 = 0.10, 99/110-1 = -0.10, 120/99-1 = 0.212121
    # mean = (0.10 - 0.10 + 0.212121) / 3 = 0.070707
    # squared gaps from the mean: 0.000858, 0.029140, 0.019998 -> sum 0.049996
    # sample variance = 0.049996 / (3 - 1) = 0.024998; std = 0.158108
    # annualized = 0.158108 * sqrt(252) = 2.5099
    assert annualized_volatility(WILD_PRICES) == pytest.approx(0.158108 * math.sqrt(252), rel=1e-4)


def test_volatility_zero_for_flat_prices():
    # Every daily change is 0, so there is no variation at all.
    assert annualized_volatility(make_prices([50, 50, 50, 50])) == 0


def test_sharpe_hand_calculation():
    # Dates are 3 days apart: 2024-01-01 -> 2024-01-04, so calendar days = 3
    # annualized return = 1.2 ^ (365.25 / 3) - 1 (huge, since it's 3 days);
    # we just check the formula: (return - 0.03) / volatility.
    expected = (annualized_return(WILD_PRICES) - 0.03) / annualized_volatility(WILD_PRICES)
    assert sharpe_ratio(WILD_PRICES) == pytest.approx(expected)


def test_sharpe_with_custom_risk_free_rate():
    # Same prices, risk-free rate 0 instead of 0.03: the numerator is just the
    # annualized return, so Sharpe = annualized return / volatility.
    expected = annualized_return(WILD_PRICES) / annualized_volatility(WILD_PRICES)
    assert sharpe_ratio(WILD_PRICES, risk_free=0.0) == pytest.approx(expected)


def test_sharpe_is_none_when_volatility_is_zero():
    # Flat prices -> volatility 0 -> we cannot divide, so None.
    assert sharpe_ratio(make_prices([50, 50, 50, 50])) is None


def test_sharpe_is_none_with_single_price():
    # One price has no daily changes, so volatility is NaN -> None.
    assert sharpe_ratio(make_prices([100])) is None


def test_sharpe_negative_when_return_below_risk_free():
    # Prices fall, so annualized return is far below 3% and Sharpe is negative.
    assert sharpe_ratio(make_prices([100, 99, 98, 97, 96])) < 0


# ---- trailing_window -----------------------------------------------------

# Weekday prices from 2020-01-01 through 2026-12-31 (price = running number).
LONG_PRICES = pd.Series(
    range(len(pd.bdate_range("2020-01-01", "2026-12-31"))),
    index=pd.bdate_range("2020-01-01", "2026-12-31"),
    dtype=float,
)


def test_trailing_window_three_years():
    # as_of 2026-09-30 (Wednesday) -> end 2026-09-30.
    # Start target 2023-09-30 is a Saturday -> use Friday 2023-09-29.
    window = trailing_window(LONG_PRICES, date(2026, 9, 30), years=3)
    assert window.index[0] == pd.Timestamp("2023-09-29")
    assert window.index[-1] == pd.Timestamp("2026-09-30")


def test_trailing_window_end_uses_last_price_on_or_before():
    # 2026-06-30 is a Tuesday so it is used directly. For a Saturday as_of
    # (2026-05-30), the window ends on Friday 2026-05-29.
    window = trailing_window(LONG_PRICES, date(2026, 5, 30), years=1)
    assert window.index[-1] == pd.Timestamp("2026-05-29")


def test_trailing_window_not_enough_history():
    # History starts 2020-01-01, so a 7-year window ending 2026-09-30 would
    # need data from 2019-09-30: not available.
    assert trailing_window(LONG_PRICES, date(2026, 9, 30), years=7) is None


def test_trailing_window_exactly_enough_history():
    # Start target 2023-01-02 (Monday) exists exactly, so the window is allowed.
    window = trailing_window(LONG_PRICES, date(2026, 1, 2), years=3)
    assert window is not None
    assert window.index[0] == pd.Timestamp("2023-01-02")
