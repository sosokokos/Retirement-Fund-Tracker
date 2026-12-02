"""
rules.py - the plan's watchlist rules: turns numbers into Pass / Watch / Fail.

Where it fits in the data flow:
    metrics.py (numbers) -> main.py -> THIS FILE -> status + reasons -> API / PowerPoint

Three rules are checked for every fund:
    excess_return_3y  fund's 3-year annualized return minus its benchmark's
    sharpe_3y         fund's 3-year Sharpe ratio minus its benchmark's
    mer               the fund's annual fee compared with the plan's fee limit

Each check returns a plain-English explanation, not just a verdict, because an
advisor has to justify a "Fail" to a plan committee.

Called by: main.py (lineup endpoint), tests/test_rules.py.
"""


def format_percent(value: float, decimals: int = 2) -> str:
    """Format a decimal as a percent string. Example: 0.0097 -> '0.97%'."""
    return f"{abs(value) * 100:.{decimals}f}%"


def not_applicable_check(rule: str, label: str, limit: float, reason: str) -> dict:
    """Build a check that was skipped (no data, or the rule doesn't apply)."""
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

    value = fund 3-year annualized return - benchmark 3-year annualized return.
    Breach when value is below `limit` (a negative number such as -0.005 = -0.50%).
    Example: fund 6.03%, benchmark 7.00% -> value = -0.97%, limit -0.50% -> breach.
    Not applicable to fees-only funds or when 3 years of history are missing.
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

    value = fund 3-year Sharpe - benchmark 3-year Sharpe.
    Breach when value is below `limit` (e.g. -0.20).
    Example: fund Sharpe 0.45, benchmark 0.80 -> value = -0.35 -> breach.
    Not applicable to fees-only funds or when either Sharpe ratio is missing.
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

    Breach when the MER is ABOVE `max_mer`. Applies to every fund, including
    fees-only funds. A missing (null) MER can't be judged, so it's n/a.
    Example: MER 1.10%, limit 0.75% -> breach.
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
    Run all three checks for one fund and assign its status.

    fund_metrics / bench_metrics: dicts with "annualized_return_3y" and
    "sharpe_3y" (either may be None when history is too short).
    Status: 0 breaches = Pass, 1 = Watch, 2 or more = Fail.
    "n/a" checks never count as breaches.
    Example: one breach (fee too high) and two passes -> "Watch".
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
