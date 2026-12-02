# Learning Guide

A path for understanding this project well enough to explain and extend it. Work backwards from what you can see to where the data comes from. Tick each box as you go.

## Step 1: Use it like an advisor (15 min)
- [ ] Run the app (see the README). Change the as-of date, sort the table, open a Watch fund, and download the deck.
- [ ] Explain out loud, without code: what problem does this solve, and for whom?

## Step 2: Frontend → API (45 min)
- [ ] Open `LineupTable.vue`. Find where its rows come from, follow that to `App.vue`, then `api.js`, then the URL it calls.
- [ ] Open http://localhost:8000/docs and call `/api/lineup` yourself. Match each JSON field to a table column.
- [ ] Answer: where is the Pass/Watch/Fail colour decided? (The colour in `StatusBadge.vue`; the status itself comes from the backend.)
- [ ] Open the drawer and find which file fetches the chart data and when it refetches.

## Step 3: API → rules (30 min)
- [ ] In `main.py`, follow `build_lineup` line by line.
- [ ] Read `rules.py`. Pick one Watch fund and work out its status by hand from the JSON numbers.
- [ ] Answer: why do the rules return explanations, not just a status?
- [ ] Answer: why is landing exactly on a limit not a breach?

## Step 4: Rules → metrics (45 min, the most important step)
- [ ] Redo each docstring example in `metrics.py` on paper or in a spreadsheet.
- [ ] Run `pytest tests/test_metrics.py -v` and read each test's hand calculation.
- [ ] Explain without notes: annualized return, volatility, Sharpe ratio, and why 252 trading days and √252.

Worked check for annualized return: 100 → 120 over 730 calendar days. Total return 20%. Years = 730 / 365.25 ≈ 1.9986. Annualized = 1.2^(1/1.9986) − 1 ≈ 9.55%.

Worked check for Sharpe: return 8%, risk-free 3%, volatility 10% gives (0.08 − 0.03) / 0.10 = 0.5.

## Step 5: Metrics → data (20 min)
- [ ] Read `data.py` and `scripts/refresh_prices.py`. Open one CSV in `backend/prices/`.
- [ ] Answer: why are prices saved to files instead of fetched on every request?
- [ ] Answer: what does `trailing_window` do when a date falls on a weekend, or history is too short?

## Step 6: Break it and fix it (30 min)
- [ ] Change `max_mer` in `plan.json` to `0.0010`. Predict which funds change status before reloading, then check.
- [ ] Change `252` to `365` in `metrics.py`. Predict what changes, run the tests, see which fail and why. Revert it.
- [ ] Verify three MERs in `plan.json` against the `mer_source` links yourself.
- [ ] Set a fund's `mer` to `null`. Predict how the table, drawer and fee rule respond.

## Step 7: Make it yours (1–2 hours)
Add a **5-year excess-return rule** end to end:
- [ ] A new check function in `rules.py` (follow `check_excess_return`), included in `evaluate_fund`.
- [ ] A threshold in `plan.json` under `rules`.
- [ ] Tests in `test_rules.py` for 0, 1 and 2 breaches including the new rule.
- [ ] `window_metrics` in `main.py` already returns `return_5y`; pass it into the rule.
- [ ] A column in `LineupTable.vue`, if you want it visible.
- [ ] Commit it with a clear message. Think about what status counts mean now that three performance checks exist.

## Step 8: Interview prep
- [ ] Read `git log` and `docs/TECHNICAL_REFERENCE.md`. Be able to say why each design choice was made.
- [ ] Practise a 2-minute walkthrough: the problem → the data flow → one design decision → one thing you'd improve.
- [ ] Be ready for:
  - How is the Sharpe ratio calculated, and what does a negative one mean?
  - Why compare against a benchmark instead of just looking at returns?
  - What would you change to use real group-plan fund data?
  - How would you handle 50 client plans instead of one?
  - What happens if Yahoo Finance is down?
  - Why FastAPI and Vue?
  - What are the weaknesses of this method? (ETF proxies, flat risk-free rate, MERs that lag fee changes, three years of history.)

## Glossary
- **DC pension / Group RRSP:** workplace retirement plans where members pick from a lineup chosen by the employer.
- **Plan sponsor:** the employer. **Advisor:** reviews the lineup with the sponsor, usually quarterly.
- **Benchmark / excess return / Sharpe / MER / default fund:** see the README's Key concepts.
- **Rebased to 100:** both lines divided by their first value × 100, so growth can be compared visually.
- **Fees-only fund:** a fund (here, money market) judged only on fees, since its return is just interest.

## Reading order for the code
1. `backend/plan.json`
2. `backend/app/metrics.py` and `tests/test_metrics.py`
3. `backend/app/rules.py` and `tests/test_rules.py`
4. `backend/app/data.py`, then `main.py`
5. `frontend/src/api.js`, `App.vue`, then each component
6. `backend/app/report.py`
