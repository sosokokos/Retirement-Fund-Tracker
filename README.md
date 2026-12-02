# Fund Lineup Monitor

A dashboard a group retirement advisor could use to review the investment lineup of an employer's DC pension or Group RRSP plan. It pulls **real market data** for each fund, compares it to a benchmark, applies the plan's watchlist rules, and rates each fund **Pass / Watch / Fail**, with a plain-English reason for every flag. One click exports a **Plan Review PowerPoint** for the client meeting.

> Group plan funds aren't publicly traded, so each fund in the lineup is represented by a real Canadian ETF in the same asset class. The plan sponsor is fictional. Market data comes from Yahoo Finance via `yfinance` and may be delayed. For illustration only; not investment advice.

![Screenshot](docs/screenshot.png)

---

## Build spec

The original instructions used to build this project are in [`docs/BUILD_SPEC.md`](docs/BUILD_SPEC.md).

---

## Learning guide (reading the finished project backwards)

Start from what you can see, then work back to the data. Tick each step off as you go.

### Step 1: Use it like an advisor (15 min)
☐ Run the app. Change the as-of date, sort the table, open a Fail fund, and download the deck.
☐ Explain out loud, without code: *what problem does this solve, and for whom?*

### Step 2: Frontend → API (45 min)
☐ Open `LineupTable.vue`. Find where the rows come from, and follow it back to `api.js`, then to the URL it calls.
☐ Open http://localhost:8000/docs and call `/api/lineup` yourself. Match each JSON field to a table column.
☐ Answer: where is the Pass/Watch/Fail colour decided? (In `StatusBadge.vue`: the frontend only displays the status; the backend decides it.)

### Step 3: API → rules (30 min)
☐ In `main.py`, follow `/api/lineup` line by line.
☐ Read `rules.py`. Pick one Fail fund and work out its status by hand from the JSON numbers.
☐ Answer: why do the rules return explanations, not just a status?

### Step 4: Rules → metrics (45 min, the most important step)
☐ Read each function in `metrics.py` and redo its docstring example on paper or in a spreadsheet.
☐ Run `pytest tests/test_metrics.py -v` and read each test's hand calculation.
☐ Be able to explain without notes: annualized return, volatility, Sharpe ratio, and why 252.

### Step 5: Metrics → data (20 min)
☐ Read `data.py` and `refresh_prices.py`. Open one CSV in `prices/`.
☐ Answer: why are prices saved to files instead of fetched on every request?

### Step 6: Break it and fix it (30 min)
☐ Change `max_mer` in `plan.json` to `0.0010`. Predict which funds change status *before* refreshing, then check.
☐ Change `252` to `365` in `metrics.py`. Predict what changes, then run the tests and see which fail and why. Revert it.
☐ Verify three MERs in `plan.json` against the providers' sites yourself.

### Step 7: Make it yours (1–2 hours)
☐ **Add a 5-year excess-return rule** yourself: the function in `rules.py`, a test, a threshold in `plan.json`, and a column in the table. Ask AI to explain things, not to write it.
☐ Commit it with a clear message. This becomes your "here's a feature I added" story.

### Step 8: Interview prep
☐ Read `docs/BUILD_SPEC.md` and `git log`. Be able to say why each design choice was made.
☐ Practise a 2-minute walkthrough: the problem → the data flow (use the "How it works" diagram) → one design decision → one thing you'd improve.
☐ Be ready for these questions:
- How is the Sharpe ratio calculated, and what does a negative one mean?
- Why compare against a benchmark instead of just looking at returns?
- What would you change to use real group-plan fund data?
- How would you handle 50 client plans instead of one?
- What happens if Yahoo Finance is down?
- Why did you choose FastAPI and Vue?

## Getting started

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/refresh_prices.py     # download the latest prices (optional; saved CSVs are included)
uvicorn app.main:app --reload        # API docs at http://localhost:8000/docs

# Frontend (new terminal)
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

Tests: `cd backend && pytest`

## How it works

```
refresh_prices.py ──► prices/*.csv ──► data.py ──► metrics.py ──► rules.py ──► FastAPI ──► Vue dashboard
   (Yahoo Finance)     (saved, committed)                                        └──► report.py ──► PowerPoint
```

1. Prices are downloaded once and saved, so the app never depends on Yahoo being up during a demo.
2. For the selected quarter-end, each fund and its benchmark get trailing 1/3/5-year metrics.
3. The rules compare each fund to its benchmark and the plan's fee limit, then assign a status with reasons.
4. The dashboard shows the results; the same data builds the PowerPoint.

## Key concepts

- **DC pension / Group RRSP:** workplace retirement plans where members pick investments from a lineup chosen by the employer (the plan sponsor). The sponsor is expected to review that lineup regularly, usually with an advisor.
- **Benchmark:** what a fund is measured against: an index or a comparable fund in the same asset class.
- **Excess return:** fund return minus benchmark return. A negative number means the fund trailed.
- **Sharpe ratio:** return earned above a risk-free rate per unit of volatility. Higher is better risk-adjusted performance.
- **MER:** management expense ratio, the annual fee. Small differences compound into large dollar amounts over a career, which the fee calculator shows.
- **Default fund:** where a member's money goes if they never choose. Many members never change it, so it matters a lot.

## Design decisions

- **Save prices, then serve them:** separating data refresh from the API makes the app fast, reproducible and demo-safe.
- **Rules return explanations, not just a status:** an advisor has to justify a "Fail" to a plan committee.
- **Quarter-end dates:** plan reviews are reported quarterly.
- **Thin backend, polished frontend:** the audience is advisors and plan sponsors, so clarity of presentation matters as much as the math.
- **Editable PowerPoint charts:** advisors adjust decks before client meetings.

## How I used AI

I used Claude Code to build the first version from a detailed spec I wrote with AI help (see `docs/BUILD_SPEC.md`). I then studied the code end to end, checked the performance calculations by hand, verified the fee data against the providers' sites, and added the 5-year excess-return rule myself. I can walk through any part of the code.

## What I'd do next

- Use actual group-plan fund data from a recordkeeper instead of ETF proxies
- Track each fund's status quarter over quarter (e.g. Fail only after two straight quarters on Watch)
- Support multiple client plans with a plan picker
- A member-data pipeline: participation, contribution rates and employer-match uptake for a full Plan Review
