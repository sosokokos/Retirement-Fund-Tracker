"""
test_api.py - calls each API endpoint through FastAPI's TestClient (no real server needed).

Uses the fixture data in tests/fixtures/ (see conftest.py).
Run with:  cd backend && pytest tests/test_api.py -v
"""

from io import BytesIO

from fastapi.testclient import TestClient
from pptx import Presentation

from app.main import app

client = TestClient(app)


def get_fund(lineup_json, fund_code):
    """Pick one fund's dict out of the /api/lineup response."""
    return next(fund for fund in lineup_json["funds"] if fund["fund_code"] == fund_code)


def test_plan_endpoint():
    response = client.get("/api/plan")
    assert response.status_code == 200
    body = response.json()
    assert body["sponsor_name"] == "Test Sponsor Ltd."
    assert body["default_fund"] == "GOOD_FUND"
    assert body["mer_as_of"] == "2026-12-01"
    assert len(body["as_of_options"]) == 4
    # Newest first, and each option is a quarter-end (month-day is one of four).
    assert body["as_of_options"] == sorted(body["as_of_options"], reverse=True)
    assert all(day[5:] in {"03-31", "06-30", "09-30", "12-31"} for day in body["as_of_options"])


def test_lineup_endpoint():
    response = client.get("/api/lineup?as_of=2026-09-30")
    assert response.status_code == 200
    body = response.json()
    assert body["as_of"] == "2026-09-30"
    assert body["summary"] == {"total": 3, "pass": 2, "watch": 0, "fail": 1,
                               "last_price_date": "2026-12-31"}

    good = get_fund(body, "GOOD_FUND")
    assert good["status"] == "Pass"
    assert good["is_default"] is True
    assert good["excess_return_3y"] == 0.0  # identical to its benchmark
    assert good["return_5y"] is not None

    bad = get_fund(body, "BAD_FUND")
    assert bad["status"] == "Fail"
    assert bad["excess_return_3y"] < -0.005
    assert [check["result"] for check in bad["checks"]] == ["breach", "breach", "breach"]
    assert bad["mer"] == 0.015


def test_lineup_handles_short_history_and_fees_only():
    money_market = get_fund(client.get("/api/lineup?as_of=2026-09-30").json(), "MM")
    assert money_market["return_5y"] is None        # data starts in 2022
    assert money_market["return_3y"] is not None
    assert money_market["mer"] is None
    assert [check["result"] for check in money_market["checks"]] == ["n/a", "n/a", "n/a"]


def test_lineup_rates_are_rounded_to_four_places():
    bad = get_fund(client.get("/api/lineup?as_of=2026-09-30").json(), "BAD_FUND")
    assert bad["return_3y"] == round(bad["return_3y"], 4)


def test_lineup_rejects_date_that_is_not_a_quarter_end():
    assert client.get("/api/lineup?as_of=2026-09-29").status_code == 422


def test_lineup_rejects_garbage_date():
    assert client.get("/api/lineup?as_of=not-a-date").status_code == 422


def test_lineup_default_as_of_is_a_quarter_end():
    response = client.get("/api/lineup")
    assert response.status_code == 200
    assert response.json()["as_of"][5:] in {"03-31", "06-30", "09-30", "12-31"}


def test_history_endpoint_rebased_to_100():
    response = client.get("/api/history/BAD_FUND?as_of=2026-09-30&years=3")
    assert response.status_code == 200
    body = response.json()
    assert body["fund"][0] == 100 and body["benchmark"][0] == 100
    assert len(body["dates"]) == len(body["fund"]) == len(body["benchmark"])
    assert body["dates"][0] <= "2023-09-30" and body["dates"][-1] == "2026-09-30"
    assert body["truncated"] is False
    assert body["fund"][-1] < body["benchmark"][-1]  # the bad fund ended up behind


def test_history_truncated_when_not_enough_history():
    body = client.get("/api/history/MM?as_of=2026-09-30&years=5").json()
    assert body["truncated"] is True
    assert body["dates"][0] >= "2022-01-01"


def test_history_unknown_fund_is_404():
    assert client.get("/api/history/NOPE?as_of=2026-09-30").status_code == 404


def test_history_rejects_bad_years_and_date():
    assert client.get("/api/history/BAD_FUND?years=9").status_code == 422
    assert client.get("/api/history/BAD_FUND?as_of=2026-09-29").status_code == 422


def test_report_is_a_valid_four_slide_deck():
    response = client.get("/api/report.pptx?as_of=2026-09-30")
    assert response.status_code == 200
    assert response.headers["content-type"].endswith("presentationml.presentation")
    assert "attachment" in response.headers["content-disposition"]

    deck = Presentation(BytesIO(response.content))
    assert len(deck.slides) == 4
    # Slide 2 has a native table (header + 3 funds); slide 3 has a native chart.
    assert any(shape.has_table and len(shape.table.rows) == 4 for shape in deck.slides[1].shapes)
    assert any(shape.has_chart for shape in deck.slides[2].shapes)


def test_report_rejects_bad_date():
    assert client.get("/api/report.pptx?as_of=2026-09-29").status_code == 422
