"""
main.py - the FastAPI app: every HTTP endpoint lives here.

Where it fits in the data flow:
    data.py -> metrics.py -> rules.py -> THIS FILE -> JSON -> Vue dashboard (api.js)
                                                 \\-> report.py -> PowerPoint

Endpoints:
    GET /api/plan                     sponsor info + the quarter-ends you can pick
    GET /api/lineup?as_of=...         every fund's numbers, status and reasons
    GET /api/history/{fund_code}      fund vs benchmark rebased to 100 (for the chart)
    GET /api/report.pptx?as_of=...    the Plan Review PowerPoint 

Called by: uvicorn (the web server), frontend/src/api.js, tests/test_api.py.
"""

from datetime import date

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from app.data import is_quarter_end, last_quarter_end, load_plan, load_prices, recent_quarter_ends
from app.metrics import annualized_return, annualized_volatility, sharpe_ratio, trailing_window
from app.report import build_report
from app.rules import evaluate_fund

app = FastAPI(title="Fund Lineup Monitor")

# Only the Vite dev server (the Vue frontend) may call this API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DECIMALS = 4  # rates are returned as decimals rounded to 4 places; the frontend formats them
WINDOW_YEARS = (1, 3, 5)


def round_or_none(value: float | None) -> float | None:
    """Round to 4 decimals, passing None through (used for missing metrics)."""
    return None if value is None else round(value, DECIMALS)


def parse_as_of(as_of: date | None) -> date:
    """
    Turn the optional ?as_of= query value into a valid review date.

    Defaults to the last completed quarter-end. Anything that isn't a quarter-end
    (Mar 31, Jun 30, Sep 30, Dec 31), or is in the future, is rejected with 422.
    """
    if as_of is None:
        return last_quarter_end(date.today())
    if not is_quarter_end(as_of):
        raise HTTPException(422, f"as_of must be a quarter-end (Mar 31, Jun 30, Sep 30, Dec 31): {as_of}")
    if as_of > date.today():
        raise HTTPException(422, f"as_of is in the future: {as_of}")
    return as_of


def window_metrics(prices: pd.Series, as_of: date) -> dict:
    """
    Compute annualized return for 1/3/5 years, plus 3-year volatility and Sharpe.

    Any value is None when there isn't enough price history for that window.
    Keys: return_1y, return_3y, return_5y, volatility_3y, sharpe_3y.
    """
    metrics = {}
    for years in WINDOW_YEARS:
        window = trailing_window(prices, as_of, years)
        metrics[f"return_{years}y"] = None if window is None else annualized_return(window)

    three_year_window = trailing_window(prices, as_of, 3)
    if three_year_window is None:
        metrics["volatility_3y"] = None
        metrics["sharpe_3y"] = None
    else:
        metrics["volatility_3y"] = annualized_volatility(three_year_window)
        metrics["sharpe_3y"] = sharpe_ratio(three_year_window)
    return metrics


def build_lineup(as_of: date) -> dict:
    """
    Build the full lineup result for one quarter-end: a list of funds plus a summary.

    For each fund: compute metrics for the fund and its benchmark, then ask
    rules.py for the status and checks. Used by /api/lineup and by report.py.
    """
    plan = load_plan()
    funds = []
    last_price_dates = []

    for fund in plan["lineup"]:
        fund_prices = load_prices(fund["proxy_ticker"])
        bench_prices = load_prices(fund["benchmark_ticker"])
        last_price_dates += [fund_prices.index[-1], bench_prices.index[-1]]

        fund_metrics = window_metrics(fund_prices, as_of)
        bench_metrics = window_metrics(bench_prices, as_of)

        # rules.py expects these two keys for the fund and for its benchmark.
        evaluation = evaluate_fund(
            {"annualized_return_3y": fund_metrics["return_3y"], "sharpe_3y": fund_metrics["sharpe_3y"]},
            {"annualized_return_3y": bench_metrics["return_3y"], "sharpe_3y": bench_metrics["sharpe_3y"]},
            fund["mer"],
            plan["rules"],
            fund["fees_only"],
        )

        excess_3y = None
        if fund_metrics["return_3y"] is not None and bench_metrics["return_3y"] is not None:
            excess_3y = fund_metrics["return_3y"] - bench_metrics["return_3y"]

        funds.append({
            "fund_code": fund["fund_code"],
            "name": fund["name"],
            "asset_class": fund["asset_class"],
            "proxy_ticker": fund["proxy_ticker"],
            "benchmark_ticker": fund["benchmark_ticker"],
            "is_default": fund["fund_code"] == plan["default_fund"],
            "fees_only": fund["fees_only"],
            "mer": fund["mer"],
            "return_1y": round_or_none(fund_metrics["return_1y"]),
            "return_3y": round_or_none(fund_metrics["return_3y"]),
            "return_5y": round_or_none(fund_metrics["return_5y"]),
            "benchmark_return_1y": round_or_none(bench_metrics["return_1y"]),
            "benchmark_return_3y": round_or_none(bench_metrics["return_3y"]),
            "benchmark_return_5y": round_or_none(bench_metrics["return_5y"]),
            "excess_return_3y": round_or_none(excess_3y),
            "volatility_3y": round_or_none(fund_metrics["volatility_3y"]),
            "sharpe_3y": round_or_none(fund_metrics["sharpe_3y"]),
            "benchmark_sharpe_3y": round_or_none(bench_metrics["sharpe_3y"]),
            "status": evaluation["status"],
            "checks": evaluation["checks"],
        })

    summary = {
        "total": len(funds),
        "pass": sum(1 for fund in funds if fund["status"] == "Pass"),
        "watch": sum(1 for fund in funds if fund["status"] == "Watch"),
        "fail": sum(1 for fund in funds if fund["status"] == "Fail"),
        "last_price_date": max(last_price_dates).date().isoformat(),
    }
    return {"as_of": as_of.isoformat(), "summary": summary, "funds": funds}


@app.get("/api/plan")
def get_plan():
    """Sponsor, plan type, default fund, MER date and the last 4 completed quarter-ends."""
    plan = load_plan()
    return {
        "plan_id": plan["plan_id"],
        "sponsor_name": plan["sponsor_name"],
        "plan_type": plan["plan_type"],
        "default_fund": plan["default_fund"],
        "mer_as_of": plan["mer_as_of"],
        "as_of_options": [day.isoformat() for day in recent_quarter_ends(date.today(), 4)],
    }


@app.get("/api/lineup")
def get_lineup(as_of: date | None = None):
    """Every fund's returns, risk, MER, status and rule checks as of a quarter-end."""
    return build_lineup(parse_as_of(as_of))


@app.get("/api/history/{fund_code}")
def get_history(fund_code: str, as_of: date | None = None, years: int = Query(3, ge=1, le=5)):
    """
    Fund and benchmark prices rebased to 100, for the performance chart.

    Rebasing means dividing every price by the first price and multiplying by
    100, so both lines start at 100 and the chart shows relative growth.
    Example: prices 20 -> 22 become 100 -> 110.
    If the fund has less history than `years`, all available history is
    returned and "truncated" is true.
    """
    as_of = parse_as_of(as_of)
    fund = next((f for f in load_plan()["lineup"] if f["fund_code"] == fund_code), None)
    if fund is None:
        raise HTTPException(404, f"Unknown fund_code: {fund_code}")

    fund_prices = load_prices(fund["proxy_ticker"]).rename("fund")
    bench_prices = load_prices(fund["benchmark_ticker"]).rename("bench")
    # Keep only days where both have a price, so the two lines start together.
    both = pd.concat([fund_prices, bench_prices], axis=1).dropna()

    window = trailing_window(both["fund"], as_of, years)
    truncated = window is None
    if truncated:
        window = both["fund"].loc[:pd.Timestamp(as_of)]
    both = both.loc[window.index[0]:window.index[-1]]

    return {
        "fund_code": fund_code,
        "as_of": as_of.isoformat(),
        "years": years,
        "truncated": truncated,
        "dates": [day.date().isoformat() for day in both.index],
        "fund": [round(value, 2) for value in both["fund"] / both["fund"].iloc[0] * 100],
        "benchmark": [round(value, 2) for value in both["bench"] / both["bench"].iloc[0] * 100],
    }


@app.get("/api/report.pptx")
def get_report(as_of: date | None = None):
    """Download the 4-slide Plan Review PowerPoint for one quarter-end."""
    as_of = parse_as_of(as_of)
    deck_bytes = build_report(build_lineup(as_of), load_plan())
    return Response(
        content=deck_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="Plan Review {as_of}.pptx"'},
    )
