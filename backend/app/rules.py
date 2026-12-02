"""
rules.py - the watchlist rules that turn numbers into Pass / Watch / Fail

Data flow: metrics.py (numbers) -> main.py -> rules.py -> status + reasons -> API / PowerPoint
Used by: main.py (lineup endpoint), tests/test_rules.py

Three rules run on every fund
    excess_return_3y  fund's 3-year annualized return minus its benchmark's
    sharpe_3y         fund's 3-year Sharpe minus its benchmark's
    mer               fund's annual fee vs the plan's fee limit

Each check returns a plain-English explanation along with the verdict
An advisor has to be able to justify a "Fail" to a plan committee
"""


def format_percent(value: float, decimals: int = 2) -> str:
    """Decimal to percent text, 0.0097 -> '0.97%'"""
    return f"{abs(value) * 100:.{decimals}f}%"


def not_applicable_check(rule: str, label: str, limit: float, reason: str) -> dict:
    """Build a check that got skipped (no data, or the rule doesn't apply)"""
    return {
        "rule": rule,
        "label": label,
        "value": None,
        "limit": limit,
        "result": "n/a",
        "explanation": reason,
    }


def check_excess_return(fund_return, bench_return, limit: float, fees_only: bool) -> dict:
    """
    Rule 1: did the fund keep up with its benchmark over 3 years?

    value = fund 3-year annualized return - benchmark 3-year annualized return
    breach when value is below `limit` (negative, e.g. -0.005 = -0.50%)
    fund 6.03%, benchmark 7.00% -> value = -0.97%, limit -0.50% -> breach
    n/a for fees-only funds or when there's less than 3 years of history
    """
    rule, label = "excess_return_3y", "3-yr return vs benchmark"
    if fees_only:
        return not_applicable_check(rule, label, limit, "Fees-only fund: performance rules don't apply.")
    if fund_return is None or bench_return is None:
        return not_applicable_check(rule, label, limit, "Not enough price history for a 3-year comparison.")

    value = round(fund_return - bench_return, 4)
    if value < limit:
        result = "breach"
        explanation = (
            f"Trailed its benchmark by {format_percent(value)}/yr over 3 years "
            f"(limit {format_percent(limit)})."
        )
    else:
        result = "pass"
        direction = "Beat" if value >= 0 else "Trailed"
        explanation = (
            f"{direction} its benchmark by {format_percent(value)}/yr over 3 years "
            f"(trailing limit {format_percent(limit)})."
        )
    return {"rule": rule, "label": label, "value": value, "limit": limit,
            "result": result, "explanation": explanation}


def check_sharpe(fund_sharpe, bench_sharpe, limit: float, fees_only: bool) -> dict:
    """
    Rule 2: did the fund earn its return efficiently (return per unit of risk)?

    value = fund 3-year Sharpe - benchmark 3-year Sharpe
    breach when value is below `limit` (e.g. -0.20)
    fund Sharpe 0.45, benchmark 0.80 -> value = -0.35 -> breach
    n/a for fees-only funds or when either Sharpe is missing
    """
    rule, label = "sharpe_3y", "3-yr Sharpe vs benchmark"
    if fees_only:
        return not_applicable_check(rule, label, limit, "Fees-only fund: performance rules don't apply.")
    if fund_sharpe is None or bench_sharpe is None:
        return not_applicable_check(rule, label, limit, "Not enough data for a 3-year Sharpe comparison.")

    value = round(fund_sharpe - bench_sharpe, 2)
    if value < limit:
        result = "breach"
        explanation = (
            f"Risk-adjusted return (Sharpe) was {abs(value):.2f} below its benchmark's "
            f"over 3 years (limit {abs(limit):.2f})."
        )
    else:
        result = "pass"
        explanation = (
            f"Risk-adjusted return (Sharpe) was {value:+.2f} versus its benchmark "
            f"over 3 years (shortfall limit {abs(limit):.2f})."
        )
    return {"rule": rule, "label": label, "value": value, "limit": limit,
            "result": result, "explanation": explanation}


def check_mer(mer, max_mer: float) -> dict:
    """
    Rule 3: is the annual fee (MER) within the plan's limit?

    breach when the MER is above `max_mer`
    applies to every fund, fees-only ones included
    a missing (null) MER can't be judged so it's n/a
    MER 1.10%, limit 0.75% -> breach
    """
    rule, label = "mer", "Management fee (MER)"
    if mer is None:
        return not_applicable_check(rule, label, max_mer, "MER not available, so the fee rule was skipped.")

    if mer > max_mer:
        result = "breach"
        explanation = f"MER of {format_percent(mer)} is above the plan limit of {format_percent(max_mer)}."
    else:
        result = "pass"
        explanation = f"MER of {format_percent(mer)} is within the plan limit of {format_percent(max_mer)}."
    return {"rule": rule, "label": label, "value": mer, "limit": max_mer,
            "result": result, "explanation": explanation}


def evaluate_fund(
    fund_metrics: dict,
    bench_metrics: dict,
    mer: float | None,
    rules: dict,
    fees_only: bool,
) -> dict:
    """
    Run all three checks for one fund and give it a status

    fund_metrics / bench_metrics are dicts with "annualized_return_3y" and
    "sharpe_3y" (either can be None if history is too short)
    0 breaches = Pass, 1 = Watch, 2 or more = Fail
    "n/a" checks never count as breaches
    one breach (fee too high) and two passes -> "Watch"
    """
    checks = [
        check_excess_return(
            fund_metrics.get("annualized_return_3y"),
            bench_metrics.get("annualized_return_3y"),
            rules["max_excess_shortfall_3y"],
            fees_only,
        ),
        check_sharpe(
            fund_metrics.get("sharpe_3y"),
            bench_metrics.get("sharpe_3y"),
            rules["max_sharpe_shortfall_3y"],
            fees_only,
        ),
        check_mer(mer, rules["max_mer"]),
    ]

    breach_count = sum(1 for check in checks if check["result"] == "breach")
    if breach_count == 0:
        status = "Pass"
    elif breach_count == 1:
        status = "Watch"
    else:
        status = "Fail"
    return {"status": status, "checks": checks}
