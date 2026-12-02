# Technical Reference

File-by-file detail on how Fund Lineup Monitor works. For setup and overview see the [README](../README.md).

## 1. Data flow

```
refresh_prices.py ─► prices/<TICKER>.csv ─► data.py ─► metrics.py ─► rules.py ─► main.py ─► JSON ─► Vue
                                                                              └─► report.py ─► .pptx
```

The API process never calls Yahoo Finance. Only `scripts/refresh_prices.py` does.

## 2. Configuration: `backend/plan.json`

| Field | Meaning |
|---|---|
| `plan_id`, `sponsor_name`, `plan_type` | Plan identity shown in the header and deck |
| `default_fund` | `fund_code` shown with a "Default" tag |
| `mer_as_of` | Date the MERs were checked (shown in the footer) |
| `rules.max_excess_shortfall_3y` | `-0.005`: a fund breaches if it trails its benchmark by more than 0.50%/yr |
| `rules.max_sharpe_shortfall_3y` | `-0.20`: breach if fund Sharpe is more than 0.20 below the benchmark's |
| `rules.max_mer` | `0.0075`: breach if MER is above 0.75% |
| `lineup[]` | One entry per fund: `fund_code`, `name`, `asset_class`, `proxy_ticker`, `benchmark_ticker`, `mer` (decimal or `null`), `mer_source` (URL), `fees_only` |

The nine funds, their proxy ETFs and benchmarks:

| fund_code | Proxy | Benchmark | MER |
|---|---|---|---|
| MM | CASH.TO | CASH.TO (fees only) | 0.11% |
| CDN_BOND | ZAG.TO | XBB.TO | 0.09% |
| CDN_EQ | XIU.TO | XIC.TO | 0.17% |
| US_EQ | VFV.TO | XUS.TO | 0.08% |
| INTL_EQ | XEF.TO | ZEA.TO | 0.22% |
| BAL_CONS | VCNS.TO | XCNS.TO | 0.22% |
| BAL_MOD (default) | VBAL.TO | XBAL.TO | 0.22% |
| BAL_GROWTH | VGRO.TO | XGRO.TO | 0.22% |
| ALL_EQ | VEQT.TO | XEQT.TO | 0.22% |

There are 17 distinct tickers (CASH.TO is both proxy and benchmark for MM). A `null` MER displays as "—" and the fee rule becomes `n/a`.

## 3. Backend modules

### `app/data.py`
- `data_dir()`: returns `backend/`, or the folder in the `FUND_DATA_DIR` environment variable. Tests set that variable to `tests/fixtures/`. It is read on every call so tests can change it at any time.
- `load_plan()`: parses `plan.json`.
- `load_prices(ticker)`: reads `prices/<ticker>.csv` (`date,close`) into a date-indexed, sorted `pandas.Series`.
- `all_tickers(plan)`: distinct proxy and benchmark tickers, in order (used by the refresh script).
- `last_quarter_end(today)`: most recent completed Mar 31 / Jun 30 / Sep 30 / Dec 31 on or before `today`.
- `recent_quarter_ends(today, count=4)`: newest first. Steps back by taking the last day of the month before the current quarter-end and asking `last_quarter_end` again.
- `is_quarter_end(day)`: true for the four quarter-end month/day pairs.

### `app/metrics.py`
All functions take a daily price Series.

| Function | Formula | Notes |
|---|---|---|
| `total_return` | last / first − 1 | |
| `annualized_return` | (1 + total)^(365.25 / calendar days) − 1 | 365.25 allows for leap years |
| `annualized_volatility` | std of daily % changes × √252 | sample std (pandas default, n−1); 252 trading days; √ because random daily moves add like √time |
| `sharpe_ratio` | (annualized return − 0.03) / volatility | `None` if volatility is 0 or NaN |
| `trailing_window(prices, as_of, years)` | start = as_of − `years` | each end uses the last price on or before the date; `None` if history starts after the start date |

Worked example (also in the tests): prices 100 → 120 over 730 days gives total return 20%, annualized = 1.2^(365.25/730) − 1 ≈ 9.55%.

### `app/rules.py`
- `check_excess_return`: value = fund 3-yr annualized return − benchmark's. Breach if `value < limit`. `n/a` for fees-only funds or missing data.
- `check_sharpe`: value = fund 3-yr Sharpe − benchmark's. Breach if `value < limit`. `n/a` for fees-only funds or missing data.
- `check_mer`: breach if `mer > max_mer`. `n/a` if MER is null. Applies to fees-only funds.
- `evaluate_fund(fund_metrics, bench_metrics, mer, rules, fees_only)`: runs the three checks; 0 breaches = Pass, 1 = Watch, 2+ = Fail. `n/a` never counts. Landing exactly on a limit is not a breach.

Each check is `{rule, label, value, limit, result: "breach"|"pass"|"n/a", explanation}`.

### `app/main.py`
- `parse_as_of`: default is the last completed quarter-end; non-quarter-ends and future dates give 422.
- `window_metrics`: annualized return for 1/3/5 years plus 3-year volatility and Sharpe (each `None` if history is too short).
- `build_lineup(as_of)`: for every fund computes fund and benchmark metrics, calls `evaluate_fund`, and builds the summary. Shared by `/api/lineup` and `/api/report.pptx`.
- Rates are decimals rounded to 4 places. CORS allows `http://localhost:5173` only.

### `app/report.py`
`build_report(lineup, plan)` returns `.pptx` bytes (16:9). Slides: title; lineup table with a coloured Status cell; horizontal bar chart of 3-yr excess return (green positive, red negative); funds needing attention plus sources and disclaimer. Tables and charts are native PowerPoint objects.

## 4. API reference

| Endpoint | Parameters | Returns |
|---|---|---|
| `GET /api/plan` | none | `plan_id, sponsor_name, plan_type, default_fund, mer_as_of, as_of_options[4]` |
| `GET /api/lineup` | `as_of` (optional, quarter-end) | `{as_of, summary{total, pass, watch, fail, last_price_date}, funds[]}` |
| `GET /api/history/{fund_code}` | `as_of`, `years` 1–5 (default 3) | `{dates[], fund[], benchmark[], truncated}`, both series rebased to 100 |
| `GET /api/report.pptx` | `as_of` | PowerPoint download |

Errors: 422 for an invalid or non-quarter-end date or out-of-range `years`; 404 for an unknown `fund_code`.

Each entry in `funds[]` has: `fund_code, name, asset_class, proxy_ticker, benchmark_ticker, is_default, fees_only, mer, return_1y/3y/5y, benchmark_return_1y/3y/5y, excess_return_3y, volatility_3y, sharpe_3y, benchmark_sharpe_3y, status, checks[]`. Returns are annualized; any value is `null` when there is not enough history (for example the 5-year figures for `CASH.TO`, whose data starts in Nov 2021).

`/api/history` aligns fund and benchmark on common dates, then divides each by its first value × 100. If the window is longer than the available history it returns everything available and sets `truncated: true`.

## 5. Frontend

| File | Role |
|---|---|
| `main.js` | Mounts `App.vue`, imports `styles.css` |
| `api.js` | Only file that calls the backend: `getPlan`, `getLineup`, `getHistory`, `downloadReport` (fetches a blob, clicks a temporary link) |
| `format.js` | Decimal → text helpers (`formatPercent`, `formatSignedPercent`, `formatNumber`, `formatMoney`, `formatDate`) |
| `styles.css` | CSS variables for every colour, spacing step, radius; base styles; skeleton animation |
| `App.vue` | Page state (plan, lineup, as-of, selected fund, loading/error, download state); reloads when as-of changes |
| `KpiCards.vue` | Four summary cards; skeleton while loading |
| `LineupTable.vue` | Sortable table; null values always sort last; Status sorts by severity; row click emits `select` |
| `StatusBadge.vue` | Coloured pill; display only, the backend decides status |
| `FundDrawer.vue` | Side panel; closes on overlay click, ✕ or Esc; lists each check with ✓ / ⚠ / — |
| `PerformanceChart.vue` | Fetches history itself; 1Y/3Y/5Y toggle; tooltip shows both lines |
| `FeeCalculator.vue` | Browser-only compound-growth comparison of two MERs |

Fee calculator maths: each year `balance = balance × (1 + expected return − MER) + contribution`, for the chosen number of years. The "cost of the higher fee" is the difference between the two ending balances.

Design tokens: background `#F6F7F9`, primary navy `#1F3A5F`, Pass `#1E8E5A`, Watch `#C98A00`, Fail `#C0392B`, 12px card radius, Inter font with system fallbacks, tabular numerals so figures align.

## 6. Testing

| File | Covers |
|---|---|
| `test_metrics.py` | Each formula against hand-worked answers (e.g. `[100, 110, 99, 120]`), zero volatility, single price, window edge cases |
| `test_rules.py` | Each rule; exactly 0 / 1 / 2 / 3 breaches; exactly-at-limit; null MER; short history; fees-only |
| `test_api.py` | Each endpoint, 422 / 404 cases, short history and fees-only handling, valid 4-slide deck |

`tests/conftest.py` points `FUND_DATA_DIR` at `tests/fixtures/` before every test. The fixture prices are smooth made-up curves produced by `tests/fixtures/make_fixtures.py`: one fund identical to its benchmark (Pass), one that grows slower and is more volatile with a high MER (Fail), and one short-history fees-only fund.

CI (`.github/workflows/ci.yml`): backend job runs `ruff check` and `pytest`; frontend job runs `npm ci` and `npm run build`.

## 7. Known limitations

- ETF proxies stand in for group-plan funds, so results illustrate the method rather than a real plan.
- MERs reflect the latest published fund-year MER and lag recent fee changes (Vanguard's Nov 2025 cut to 0.17% is not yet in its reported MER).
- A flat 3% risk-free rate is used for Sharpe ratios; the money market fund's Sharpe is not meaningful because its volatility is tiny.
- Prices are adjusted closes from Yahoo and may be delayed or revised.
