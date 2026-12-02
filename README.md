# Fund Lineup Monitor

A dashboard a group retirement advisor could use to review the investment lineup of an employer's DC pension or Group RRSP plan. It pulls **real market data** for each fund, compares it to a benchmark, applies the plan's watchlist rules, and rates each fund **Pass / Watch / Fail**, with a plain-English reason for every flag. One click exports a **Plan Review PowerPoint** for the client meeting.

> Group plan funds aren't publicly traded, so each fund in the lineup is represented by a real Canadian ETF in the same asset class. The plan sponsor is fictional. Market data comes from Yahoo Finance via `yfinance` and may be delayed. For illustration only; not investment advice.

![Screenshot](docs/screenshot.png)

---

## Instructions for Claude Code (build spec)

**Goal:** a complete, working, polished project that the author will **learn by reading backwards from the finished code**, then defend in an interview. Build everything. Keep the backend thin and simple. Put the effort into a clean, professional frontend. Do not add libraries, layers or features beyond this spec.

**Write the code to be learned from:**
- Every file starts with a short comment block saying what the file does, where it fits in the data flow, and which other files call it.
- Every function has a docstring in plain English. For the finance math, include the formula and a tiny worked example in the docstring (e.g. "prices 100 → 120 over 2 years: total return 20%, annualized ≈ 9.54%").
- Use descriptive names over short ones, and avoid clever one-liners, metaprogramming and deep abstraction. A junior developer should be able to follow every line.
- Add a comment wherever a design choice was made (e.g. "# 252 = trading days in a year").

Work in this order, committing after each step with a clear conventional commit message (`feat:`, `test:`, `docs:`, `chore:`), so the git history can be read as a story of how the project was built:

1. Backend skeleton, `plan.json`, data download script
2. `metrics.py` + full tests
3. `rules.py` + full tests
4. API endpoints + API tests
5. Vue frontend
6. PowerPoint export
7. GitHub Actions CI, README polish

When finished, **move this "Instructions for Claude Code" section into `docs/BUILD_SPEC.md`** (don't delete it; it's part of the learning material) and leave the rest of the README in place.

### Tech stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn, pandas, `yfinance`, `python-pptx`
- **Frontend:** Vue 3 (`<script setup>`), Vite, Chart.js via `vue-chartjs`, plain CSS (no UI framework, no Tailwind)
- **Tests:** `pytest`, FastAPI `TestClient`
- **Lint:** `ruff`

### Repository layout (keep it this small)

```
fund-lineup-monitor/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app + all endpoints
│   │   ├── data.py          # download prices, read saved CSVs, load plan.json
│   │   ├── metrics.py       # returns, volatility, Sharpe
│   │   ├── rules.py         # watchlist rules -> Pass/Watch/Fail
│   │   └── report.py        # builds the PowerPoint
│   ├── plan.json            # the plan lineup, MERs, benchmarks, rule thresholds
│   ├── prices/              # saved daily prices, one CSV per ticker (committed to git)
│   ├── scripts/
│   │   └── refresh_prices.py
│   ├── tests/
│   │   ├── fixtures/        # tiny hand-made price CSVs for tests
│   │   ├── test_metrics.py
│   │   ├── test_rules.py
│   │   └── test_api.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── api.js
│   │   ├── styles.css       # design tokens (colours, spacing, fonts) as CSS variables
│   │   └── components/
│   │       ├── KpiCards.vue
│   │       ├── LineupTable.vue
│   │       ├── StatusBadge.vue
│   │       ├── FundDrawer.vue
│   │       ├── PerformanceChart.vue
│   │       └── FeeCalculator.vue
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
│   ├── screenshot.png       # author adds
│   └── BUILD_SPEC.md        # this spec, moved here when the build is done
├── .github/workflows/ci.yml
├── .gitignore
└── README.md
```

### `plan.json`

Use these **real tickers**. Each fund is compared with a closely matching index or peer ETF:

| fund_code | Lineup name | Asset class | Proxy ETF | Benchmark |
|---|---|---|---|---|
| MM | Money Market Fund | Cash | CASH.TO | CASH.TO (fees only) |
| CDN_BOND | Canadian Bond Fund | Fixed Income | ZAG.TO | XBB.TO |
| CDN_EQ | Canadian Equity Fund | Canadian Equity | XIU.TO | XIC.TO |
| US_EQ | US Equity Fund | US Equity | VFV.TO | XUS.TO |
| INTL_EQ | International Equity Fund | International Equity | XEF.TO | ZEA.TO |
| BAL_CONS | Conservative Portfolio | Asset Allocation | VCNS.TO | XCNS.TO |
| BAL_MOD | Balanced Portfolio (default fund) | Asset Allocation | VBAL.TO | XBAL.TO |
| BAL_GROWTH | Growth Portfolio | Asset Allocation | VGRO.TO | XGRO.TO |
| ALL_EQ | All-Equity Portfolio | Asset Allocation | VEQT.TO | XEQT.TO |

Structure:

```json
{
  "plan_id": "ACME01",
  "sponsor_name": "Acme Manufacturing Ltd.",
  "plan_type": "DC Pension Plan",
  "default_fund": "BAL_MOD",
  "mer_as_of": null,
  "rules": {
    "max_excess_shortfall_3y": -0.005,
    "max_sharpe_shortfall_3y": -0.20,
    "max_mer": 0.0075
  },
  "lineup": [
    {
      "fund_code": "CDN_EQ",
      "name": "Canadian Equity Fund",
      "asset_class": "Canadian Equity",
      "proxy_ticker": "XIU.TO",
      "benchmark_ticker": "XIC.TO",
      "mer": null,
      "fees_only": false
    }
  ]
}
```

- **Do not invent MER values.** Look each one up on the ETF provider's official fund page (iShares, Vanguard Canada, BMO, Global X) if you have web access, and add `"mer_source": "<url>"` to each fund. Set `mer_as_of` to the date checked. If you can't verify a fund's MER from an official page, leave it `null` and list it under "MERs to verify" at the end of your final message. The app must handle a `null` MER: show "—" in the UI and treat the fee rule as "not applicable".
- `MM` has `"fees_only": true`, so only the fee rule applies to it.

### Data (`data.py` + `scripts/refresh_prices.py`)

- `refresh_prices.py` downloads about 6 years of daily adjusted closes for every proxy and benchmark ticker with `yfinance`, and saves each as `prices/<TICKER>.csv` (columns `date,close`). It prints a short summary of the tickers, first/last dates and row counts, and clearly reports any ticker that failed.
- The API **only reads the saved CSVs** and never calls Yahoo during a request. This keeps the app fast, means the demo works offline, and makes results reproducible. Commit the CSVs.
- `data.py` has `load_plan()`, `load_prices(ticker) -> pandas.Series` and `last_quarter_end(today) -> date`.

### Calculation modules

**`metrics.py`.** Each function takes a pandas Series of daily prices for the period:

- `total_return(prices) -> float`: last ÷ first − 1
- `annualized_return(prices) -> float`: (1 + total return) ^ (365.25 ÷ calendar days) − 1
- `annualized_volatility(prices) -> float`: standard deviation of daily % changes × √252
- `sharpe_ratio(prices, risk_free=0.03) -> float | None`: (annualized return − risk-free) ÷ volatility; `None` if volatility is 0
- `trailing_window(prices, as_of, years) -> pandas.Series | None`: prices from `as_of − years` to `as_of` (using the last available price on or before each date); `None` if there isn't enough history

**`rules.py`:**

- `evaluate_fund(fund_metrics: dict, bench_metrics: dict, mer: float | None, rules: dict, fees_only: bool) -> dict` returns:
  ```json
  {
    "status": "Pass | Watch | Fail",
    "checks": [
      {"rule": "excess_return_3y", "label": "3-yr return vs benchmark",
       "value": -0.0097, "limit": -0.005, "result": "breach | pass | n/a",
       "explanation": "Trailed its benchmark by 0.97%/yr over 3 years (limit 0.50%)."}
    ]
  }
  ```
- Rules: `excess_return_3y` (fund 3-yr annualized return − benchmark), `sharpe_3y` (fund 3-yr Sharpe − benchmark 3-yr Sharpe), `mer` (fund MER vs `max_mer`).
- Status: 0 breaches = Pass, 1 = Watch, 2+ = Fail. `n/a` checks (fees-only funds, missing MER, not enough history) don't count.

**Tests:** use small hand-made price series where the answer can be worked out on paper (e.g. `[100, 110, 99, 120]`), with a comment showing the hand calculation for each expected value. Cover the edge cases: zero volatility, not enough history, null MER, fees-only funds, and exactly 0 / 1 / 2 breaches.

### API (`main.py`)

| Method | Path | Returns |
|---|---|---|
| GET | `/api/plan` | Sponsor, plan type, default fund, MER date, and the available as-of quarter-ends (the last 4 completed) |
| GET | `/api/lineup?as_of=2026-09-30` | Per fund: 1/3/5-yr returns for the fund and benchmark, 3-yr excess return, 3-yr volatility, 3-yr Sharpe (fund and benchmark), MER, status, checks. Also a summary: Pass/Watch/Fail counts and the data's last price date |
| GET | `/api/history/{fund_code}?as_of=2026-09-30&years=3` | Fund and benchmark both rebased to 100, for the chart |
| GET | `/api/report.pptx?as_of=2026-09-30` | Downloads the Plan Review deck |

- `as_of` defaults to the last completed quarter-end and must be a quarter-end (422 otherwise). Return 404 for an unknown fund_code.
- Return rates as decimals rounded to 4 places; the frontend formats them.
- Allow CORS from `http://localhost:5173`.

### Frontend (put the effort here)

**Look and feel:** a calm, professional consulting dashboard rather than a trading app. Lots of white space, a neutral background (`#F6F7F9`), white cards with soft shadows and 12px radius, a deep navy primary (`#1F3A5F`), and the Inter font (Google Fonts) with system fallbacks. Use `font-variant-numeric: tabular-nums` so numbers line up. Status colours: Pass green `#1E8E5A`, Watch amber `#C98A00`, Fail red `#C0392B`, each on a light tinted background pill. Define every colour, spacing step and radius as CSS variables in `styles.css`. Fully responsive down to tablet width. Add subtle hover states and smooth transitions, nothing flashy.

**Layout (single page):**

1. **Header:** sponsor name and plan type, an "As of" quarter-end dropdown, and a primary **"Download Plan Review"** button that calls `/api/report.pptx` (show a spinner while it generates).
2. **KpiCards:** four cards showing funds in lineup, Pass, Watch and Fail counts, with the status counts in their colours.
3. **LineupTable:** columns are Fund (name plus a small "Default" tag for the default fund), Asset Class, MER, 1Y, 3Y, 5Y, 3Y vs Benchmark (green if positive, red if negative, with + or − sign), 3Y Sharpe, and Status (StatusBadge). Sortable columns with a sort arrow, and right-aligned numbers. Each row is clickable.
4. **FundDrawer:** a side panel that slides in when a row is clicked, showing the fund name, proxy and benchmark tickers, a `PerformanceChart` (fund vs benchmark rebased to 100, two lines, clean axes, a tooltip showing both values, and a 1Y/3Y/5Y toggle), and the checks list: each rule with a ✓ / ⚠ / — icon and its plain-English explanation.
5. **FeeCalculator** (a card at the bottom): "What do fees cost a member?" Inputs are starting balance ($50,000), annual contribution ($5,000), years (25), expected return (6%), and two MERs (0.25% and 1.25%). Show both ending balances and the **difference in large text**, plus a two-line Chart.js chart over time. This is computed in the browser; no backend call is needed.
6. **Footer:** "Prices: Yahoo Finance (last price date). MERs as of (date). ETF proxies used for illustration. Not investment advice."

Include loading skeletons for the cards and table, and a friendly error state if the API isn't running ("Start the backend with `uvicorn app.main:app`"). The API base URL comes from `VITE_API_URL` (default `http://localhost:8000`).

### PowerPoint export (`report.py`)

Use `python-pptx` with native (editable) charts and tables, in the same navy and status colours as the UI. Four slides:

1. **Title:** "Investment Lineup Review", sponsor, plan type, "As of September 30, 2026".
2. **Lineup summary:** a table with Fund, Asset Class, MER, 3Y return, 3Y vs benchmark and Status (with the status cell coloured).
3. **3-year excess return by fund:** a horizontal bar chart (green bars positive, red negative).
4. **Funds requiring attention:** a bullet per Watch or Fail fund with its explanations, then the data sources and disclaimer.

### Tests & CI

- `test_api.py` uses the fixture CSVs (point `data.py` at `tests/fixtures/` through an environment variable or a pytest fixture) and checks each endpoint, the 422 for a bad date, the 404 for an unknown fund, and that `/api/report.pptx` returns a valid 4-slide deck.
- `.github/workflows/ci.yml`: install, `ruff check`, `pytest`, `npm ci`, `npm run build`.

### Definition of done

- `refresh_prices.py` downloads real data for all 18 tickers (or clearly reports any that failed).
- `pytest` passes, `ruff check` is clean, and `npm run build` succeeds.
- The dashboard at http://localhost:5173 shows real results with working sorting, the drawer, the chart, the fee calculator and the deck download.
- The "Getting started" section below is accurate.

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
