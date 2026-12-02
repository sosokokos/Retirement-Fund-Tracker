"""
test_rules.py - checks rules.py: each rule, edge cases, and the 0/1/2/3-breach status.

Run with:  cd backend && pytest tests/test_rules.py -v
"""

from app.rules import evaluate_fund

RULES = {"max_excess_shortfall_3y": -0.005, "max_sharpe_shortfall_3y": -0.20, "max_mer": 0.0075}

GOOD_FUND = {"annualized_return_3y": 0.08, "sharpe_3y": 0.60}
GOOD_BENCH = {"annualized_return_3y": 0.08, "sharpe_3y": 0.60}


def result_of(evaluation, rule):
    """Return the 'result' ('breach'/'pass'/'n/a') of one named check."""
    return next(check["result"] for check in evaluation["checks"] if check["rule"] == rule)


def test_zero_breaches_is_pass():
    # excess 0.00 (limit -0.005), Sharpe diff 0.00 (limit -0.20), MER 0.25% (limit 0.75%)
    evaluation = evaluate_fund(GOOD_FUND, GOOD_BENCH, 0.0025, RULES, fees_only=False)
    assert evaluation["status"] == "Pass"
    assert [check["result"] for check in evaluation["checks"]] == ["pass", "pass", "pass"]


def test_one_breach_is_watch():
    # Only the fee is too high: 1.00% > 0.75%.
    evaluation = evaluate_fund(GOOD_FUND, GOOD_BENCH, 0.01, RULES, fees_only=False)
    assert evaluation["status"] == "Watch"
    assert result_of(evaluation, "mer") == "breach"


def test_two_breaches_is_fail():
    # Return trails by 0.97% (limit 0.50%) and fee is too high; Sharpe is fine.
    fund = {"annualized_return_3y": 0.0603, "sharpe_3y": 0.60}
    bench = {"annualized_return_3y": 0.0700, "sharpe_3y": 0.60}
    evaluation = evaluate_fund(fund, bench, 0.01, RULES, fees_only=False)
    assert evaluation["status"] == "Fail"
    assert result_of(evaluation, "excess_return_3y") == "breach"
    assert result_of(evaluation, "sharpe_3y") == "pass"


def test_three_breaches_is_still_fail():
    fund = {"annualized_return_3y": 0.04, "sharpe_3y": 0.10}
    bench = {"annualized_return_3y": 0.08, "sharpe_3y": 0.60}
    evaluation = evaluate_fund(fund, bench, 0.02, RULES, fees_only=False)
    assert evaluation["status"] == "Fail"


def test_excess_return_explanation_text():
    # 0.0603 - 0.0700 = -0.0097 -> "0.97%"; limit 0.005 -> "0.50%"
    fund = {"annualized_return_3y": 0.0603, "sharpe_3y": 0.60}
    bench = {"annualized_return_3y": 0.0700, "sharpe_3y": 0.60}
    evaluation = evaluate_fund(fund, bench, 0.0025, RULES, fees_only=False)
    check = evaluation["checks"][0]
    assert check["value"] == -0.0097
    assert check["explanation"] == "Trailed its benchmark by 0.97%/yr over 3 years (limit 0.50%)."


def test_exactly_at_the_limit_is_not_a_breach():
    # excess = 0.0750 - 0.0800 = -0.005, exactly the limit: only BELOW the limit breaches.
    fund = {"annualized_return_3y": 0.075, "sharpe_3y": 0.40}
    bench = {"annualized_return_3y": 0.080, "sharpe_3y": 0.60}  # Sharpe diff exactly -0.20
    evaluation = evaluate_fund(fund, bench, 0.0075, RULES, fees_only=False)  # MER exactly at limit
    assert evaluation["status"] == "Pass"


def test_null_mer_is_not_applicable():
    evaluation = evaluate_fund(GOOD_FUND, GOOD_BENCH, None, RULES, fees_only=False)
    assert result_of(evaluation, "mer") == "n/a"
    assert evaluation["status"] == "Pass"
    assert evaluation["checks"][2]["value"] is None


def test_not_enough_history_is_not_applicable():
    fund = {"annualized_return_3y": None, "sharpe_3y": None}
    bench = {"annualized_return_3y": None, "sharpe_3y": None}
    evaluation = evaluate_fund(fund, bench, 0.0025, RULES, fees_only=False)
    assert result_of(evaluation, "excess_return_3y") == "n/a"
    assert result_of(evaluation, "sharpe_3y") == "n/a"
    assert evaluation["status"] == "Pass"


def test_missing_sharpe_alone_is_not_applicable():
    # Zero volatility makes a Sharpe ratio None; the return check still runs.
    fund = {"annualized_return_3y": 0.04, "sharpe_3y": None}
    bench = {"annualized_return_3y": 0.04, "sharpe_3y": 0.5}
    evaluation = evaluate_fund(fund, bench, 0.0025, RULES, fees_only=False)
    assert result_of(evaluation, "sharpe_3y") == "n/a"
    assert result_of(evaluation, "excess_return_3y") == "pass"


def test_fees_only_fund_skips_performance_rules():
    # Terrible performance numbers are ignored for a fees-only fund.
    fund = {"annualized_return_3y": -0.50, "sharpe_3y": -5}
    bench = {"annualized_return_3y": 0.10, "sharpe_3y": 1}
    evaluation = evaluate_fund(fund, bench, 0.0011, RULES, fees_only=True)
    assert result_of(evaluation, "excess_return_3y") == "n/a"
    assert result_of(evaluation, "sharpe_3y") == "n/a"
    assert result_of(evaluation, "mer") == "pass"
    assert evaluation["status"] == "Pass"


def test_fees_only_fund_can_still_breach_on_fee():
    evaluation = evaluate_fund(GOOD_FUND, GOOD_BENCH, 0.02, RULES, fees_only=True)
    assert evaluation["status"] == "Watch"
