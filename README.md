# ls_fund

A long/short equity model on the STOXX Europe 600, built from scratch with Claude Code. The
draft is a "SPICE core": a factor tree (inspired by Quoniam) where valuation weighs 50 % (P/B
against ROE inside each sector), quality 25 % (ROE, low volatility) and sentiment 25 %
(momentum) drives an equitized long/short book designed as in Martin's master's thesis, then a
sell rule (a buffer) and a simple risk layer. Martin's decisions: `docs/decisions.md`. The
original brief: `docs/specs/intrinsic_value_factor_fund.md`. Rules for Claude Code: `CLAUDE.md`.

A personal project, public to share its findings. Data are never versioned: Bloomberg data
are licensed, so only aggregate results are shared.

## Status (14/12/2026)
- Done: M0 scaffold (config, fake data with no premium, CSV loader, tests) and the first
  Bloomberg extraction (two workbooks for about 100 names in 2-3 whole sectors, and the
  converter with a coverage report). 11 tests pass; `tools/check_rules.py`: RULES OK.
- Waiting: Martin's first load of `SXXP_ls_fund.xlsm` on the terminal.
- Done: M1, the buy process, on fake data (`python main.py`): IR 0.03 and t-stat 0.13 over
  2002-2020, as expected on data with no premium. 24 tests pass, including the look-ahead test; web app (3 pages).
- Done (22/12): the factor tree (Value 50 %, Quality 25 %, Sentiment 25 %) with momentum and
  low volatility from the TR; IR 0.02, t-stat 0.10 on fake data. Six extra fields (P/E,
  EV/EBITDA, dividend yield, net income, cash from operations, total assets) join the workbook
  for the next signals, tested one at a time. 29 tests pass.
- Done (22/12): M2, the sell process (buffer 1.5 x N): turnover 8.3 -> 5.8x a year and costs
  0.99 -> 0.75 %/yr against plain re-ranking on fake data. 30 tests pass.
- Done (22/12): M3, the risk report (core): exposures, sector nets, past beta, historical
  VaR / CVaR 95 % of the pocket; Risk page in the app, `output/risk.csv`. 34 tests pass.
- Next: Martin's full Bloomberg load, then M5, the evaluation on real data. Milestones and decisions: `docs/decisions.md`.

## Install and check
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
python tools/check_rules.py .
```

## Run the model
```bash
python main.py                  # fake data (no premium: expect an IR close to 0), ~30 s
python main.py data/bloomberg   # the CSV files written by bloomberg_to_csv.py
```
Web app: `streamlit run app.py` opens http://localhost:8501 in the browser (Ctrl+C to stop).
Pages: How it works, Portfolio (LONGs and SHORTs of any month-end, lines per sector),
Performance (summary, growth of 1, drawdown, monthly table), Risk (the risk report). The sidebar picks the fake data or
any folder of `data/` holding the CSV files.

`main.py` prints the summary of the main strategy (the hold-out 2021-2025 stays hidden while
`SHOW_HOLDOUT = False`) and the last book, and writes `output/summary.csv`, `monthly.csv`
(pocket, costs, hedge, index, total fund), `weights.csv` and `risk.csv` (the risk report).

## The model (M1 buy, M2 sell, M3 risk)
1. Signals, each month, on index members, accounts lagged 3 months, in a tree (`config.FACTORS`):
   - Value 50 %: accounting = minus the residual of log(P/B) on ROE inside the sector
     (winsorized 1 %, 10 stocks at least);
   - Quality 25 %: profitability = ROE; safety = minus the volatility of 36 monthly returns;
   - Sentiment 25 %: price = momentum 12-1 (return from t-12 to t-1).
   Each signal is a z-score inside its sector, capped at +/-3; a sub-factor is the mean of its
   signals, a factor the mean of its sub-factors, z-scored again; score = weighted sum.
2. Book: all scored stocks ranked together; the 15 best LONG and the 5 worst SHORT (45 / 15 for the 600 names), at most
   40 % of a side per sector (20 % for the 600 names), a LONG above its sector's average
   and a SHORT below, no LONG with
   a z below -1 and no SHORT with a z above +1; each line 1/15. Sell rule (buffer): a LONG
   held last month stays while it ranks within the best 1.5 x 15 = 22 and still passes these
   rules; the freed slots go to the best new names; SHORTs mirror it (1.5 x 5 = 7). A month with fewer than 50
   scored stocks is not invested.
3. Fund: index (futures) + pocket. The pocket's net weight is offset by selling the index; its
   own beta over the past 36 months (12 at least) is hedged the next month; costs: 10 bps per
   unit of turnover and 50 bps a year on the SHORTs. Weights set at t earn t to t+1.
4. Risk report of the last book: number of names, gross and net weight, net weight per sector
   (and the largest), the pocket's past beta before the hedge, historical VaR and CVaR at 95 %
   of its monthly returns (evaluation window only) and its worst month. Not covered:
   liquidity and hard-to-borrow names.

## Bloomberg extraction (2-3 whole sectors, about 100 names)
`bloomberg/SXXP_ls_fund.xlsx` (formulas only) and `bloomberg/ls_fund_macros.bas` (macros). On
the terminal: import the macros (Alt+F11, File > Import File), save as `.xlsm`, then follow its
README sheet. The members come from `EURP600N Index` (Params!B13; benchmark B14, rate B15).
- **FreezeValues** turns loaded Bloomberg cells into values: nothing is downloaded twice.
- **UpdateUniverse** lists every ticker ever a member with its BICS sector (BDP).
- **UseBicsSectors** switches a workbook built before 14/12 from GICS to BICS sectors.
- **FillTR / FillPB / FillROE / FillBench** request the full history of names with no data yet.
- **AddFieldSheets** adds the six sheets of the next signals to a workbook built before 22/12;
  **FillPE, FillEVEBITDA, FillDY, FillNI, FillCFO, FillTA** load them; **FillAllFields** runs
  every Fill for the names new to the chosen sectors (each month).
- **AddNewMonths** adds only the missing month-ends: members, and one BDH of the new months
  under every series. Run it each month; a skipped month is caught up the next time.

Then `python bloomberg_to_csv.py data/bloomberg/SXXP_ls_fund.xlsm` writes the CSV files and
prints the coverage report.

## Code map
| File | Role |
|---|---|
| `config.py` | every parameter, with a comment |
| `src/data.py` | reads the CSV files (the only contact with the data); monthly returns |
| `src/fake.py` | fake data with the same shape as the Bloomberg files and no premium |
| `src/export.py` | writes files (the only side effects) |
| `app.py`, `app_pages/` | web app: data choice, How it works, Portfolio, Performance, Risk |
| `tests/test_app.py` | every page of the app runs on the fake data |
| `main.py` | command line: runs the model, prints the summary, writes output/ |
| `model.py` | the model in one call; the only reader of config.py |
| `src/signals.py` | raw signals: P/B against ROE, ROE, low volatility, momentum |
| `src/scores.py` | sector z-scores and the factor tree: sub-factors, factors, score |
| `src/portfolio.py` | LONGs and SHORTs: ranking, sector cap, exclusion, buffer, weights |
| `src/backtest.py` | pocket net of costs, index offset, beta hedge, total fund |
| `src/risk.py` | exposures, sector nets, historical VaR / CVaR, the risk snapshot |
| `src/metrics.py` | active return, TE, IR, t-stat, drawdown, beta, turnover, Sharpe |
| `tests/test_signals.py` | residuals, z-scores and selection rules by hand |
| `tests/test_scores.py` | momentum, volatility and the factor tree by hand |
| `tests/test_risk.py` | exposures, sector nets, VaR / CVaR by hand |
| `tests/test_backtest.py` | pocket, offset, beta, drawdown by hand; the look-ahead test |
| `src/bloomberg.py` | layout of the extraction workbooks; parses their saved values |
| `src/convert.py` | parsed workbook -> the data sets; coverage by year |
| `bloomberg_to_csv.py` | command line: refreshed workbook -> CSV files + checks |
| `tools/build_workbook.py` | builds the extraction workbook (formulas only, no data) |
| `bloomberg/ls_fund_macros.bas` | VBA macros: freeze, universe, fill, add new months |
| `tests/test_bloomberg.py` | parsing and conversion with numbers by hand |
| `tests/test_workbook.py` | workbook layout and the macro names |
| `tests/test_data.py` | returns by hand, fake data shapes, no premium, CSV round trip |
| `tools/check_rules.py` | KISS checker: files <= 120 lines, functions <= 40, docstrings, hints |

## Data files (`data/<source>/`, git-ignored)
First column = month-end date, then one column per ticker, unless stated.

| File | Content | Bloomberg |
|---|---|---|
| `tr_index.csv` | gross total return index per stock | `TOT_RETURN_INDEX_GROSS_DVDS`, EUR |
| `book_to_price.csv` | book equity / market value | 1 / `PX_TO_BOOK_RATIO` |
| `roe.csv` | return on equity, decimal | `RETURN_COM_EQY` / 100 |
| `member.csv` | 1 if in the index at that month-end | `INDX_MWEIGHT_HIST` on `EURP600N Index` |
| `sector.csv` | columns `ticker, sector` | `BICS_LEVEL_1_SECTOR_NAME` (today's) |
| `bench.csv` | columns `date, bench, rf` | `EURP600N Index` (to confirm: gross return), `EUR001M Index` |
| `earnings_yield.csv` (optional) | earnings / price | 1 / `PE_RATIO` (P/E > 0 only) |
| `ebitda_yield.csv` (optional) | EBITDA / EV | 1 / `EV_TO_T12M_EBITDA` (> 0 only) |
| `dividend_yield.csv` (optional) | trailing 12-month dividend yield, decimal | `EQY_DVD_YLD_12M` / 100 |
| `net_income.csv`, `cash_from_operations.csv`, `total_assets.csv` (optional) | local currency | `NET_INCOME`, `CF_CASH_FROM_OPER`, `BS_TOT_ASSET` |

The fake data have no premium: every strategy should show about zero alpha on them, and
`test_fake_has_no_premium` checks that lagged B/P and ROE do not forecast returns (|t| < 3).
