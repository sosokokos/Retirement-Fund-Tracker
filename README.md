# Fund Lineup Monitor

A dashboard for reviewing the investment lineup of an employer's DC pension or Group RRSP plan. It pulls real market data for each fund, compares it to a benchmark, applies the plan's watchlist rules, and rates every fund **Pass / Watch / Fail** with a plain-English reason for each flag. One click exports a **Plan Review PowerPoint** for the client meeting.

> Group plan funds aren't publicly traded, so each fund in the lineup is represented by a real Canadian ETF in the same asset class. The plan sponsor is fictional. Market data comes from Yahoo Finance via `yfinance` and may be delayed. For illustration only; not investment advice.

![Screenshot](docs/screenshot.png)

## Features

- Nine-fund lineup (cash, bonds, equities, and four asset-allocation portfolios), each compared with a matching benchmark ETF
- Trailing 1 / 3 / 5-year returns, 3-year volatility and Sharpe ratio, for any of the last four quarter-ends
- Three watchlist rules (excess return, Sharpe, MER): 0 breaches = Pass, 1 = Watch, 2+ = Fail
- Sortable lineup table, fund detail drawer with a fund-vs-benchmark chart (1Y / 3Y / 5Y)
- Fee calculator showing what a higher MER costs a member over a career
- Editable four-slide PowerPoint export (native table and chart)

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.11+, FastAPI, pandas, yfinance, python-pptx |
| Frontend | Vue 3 (`<script setup>`), Vite, Chart.js (vue-chartjs), plain CSS |
| Tests / lint / CI | pytest, ruff, GitHub Actions |

## Getting started

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/refresh_prices.py     # optional: saved CSVs are already included
uvicorn app.main:app --reload        # API docs at http://localhost:8000/docs

# Frontend (new terminal)
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

Run the tests with `cd backend && pytest`. The frontend reads the API address from `VITE_API_URL` (default `http://localhost:8000`).

## How it works

```
refresh_prices.py ──► prices/*.csv ──► data.py ──► metrics.py ──► rules.py ──► FastAPI ──► Vue dashboard
   (Yahoo Finance)     (saved, committed)                                        └──► report.py ──► PowerPoint
```

1. Prices are downloaded once and saved as CSVs, so the app never depends on Yahoo being up.
2. For the selected quarter-end, each fund and its benchmark get trailing 1/3/5-year metrics.
3. The rules compare each fund to its benchmark and the plan's fee limit, then assign a status with reasons.
4. The dashboard displays the result; the same data builds the PowerPoint.

## Project layout

```
backend/   app/ (main, data, metrics, rules, report), plan.json, prices/, scripts/, tests/
frontend/  src/ (App.vue, api.js, format.js, styles.css, components/)
docs/      TECHNICAL_REFERENCE.md, LEARNING_GUIDE.md, BUILD_SPEC.md
```

More detail: [technical reference](docs/TECHNICAL_REFERENCE.md) · [learning guide](docs/LEARNING_GUIDE.md).

## Key concepts

- **Benchmark:** the index or comparable fund a fund is measured against.
- **Excess return:** fund return minus benchmark return; negative means the fund trailed.
- **Sharpe ratio:** return above a risk-free rate per unit of volatility.
- **MER:** management expense ratio, the annual fee. Small differences compound over decades.
- **Default fund:** where a member's money goes if they never choose.

## Design decisions

- **Save prices, then serve them:** the API only reads CSVs, so it is fast, reproducible and works offline.
- **Rules return explanations, not just a status:** an advisor has to justify a "Fail" to a plan committee.
- **Quarter-end dates:** plan reviews are reported quarterly.
- **Thin backend, polished frontend:** the audience is advisors and sponsors, so presentation matters.
- **Editable PowerPoint charts:** advisors adjust decks before client meetings.

## Notes

- MERs come from each ETF provider's official fund page (sources in `backend/plan.json`). They are as of the date in `mer_as_of` and change over time.
- AI assistance (Claude Code) was used during development; the original build instructions are in `docs/BUILD_SPEC.md`.

## What's next

- Use real group-plan fund data from a recordkeeper instead of ETF proxies
- Track status quarter over quarter (e.g. Fail only after two straight Watch quarters)
- Support multiple client plans with a plan picker
- Member data: participation, contribution rates, employer-match uptake
