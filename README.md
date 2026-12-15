# ls_fund

A long/short equity model on the STOXX Europe 600, built from scratch with Claude Code. The
draft is a "SPICE core": a valuation factor (P/B against ROE inside each sector) and a quality
factor (ROE) drive an equitized long/short book designed as in Martin's master's thesis, then a
sell rule (a buffer) and a simple risk layer. Martin's decisions: `docs/decisions.md`. The
original brief: `docs/specs/intrinsic_value_factor_fund.md`. Rules for Claude Code: `CLAUDE.md`.

A personal project, public to share its findings. Data are never versioned: Bloomberg data
are licensed, so only aggregate results are shared.

The GitHub repository `vdswmart-beep/SFC` holds this project since 14/12/2026 (its earlier
content, the thesis model `ls_backtest`, was removed with its history; it stays on Martin's Mac in
`~/Finance Bro/SFC/ls_backtest`).

## Status (14/12/2026)
- Done: M0 scaffold (config, fake data with no premium, CSV loader, tests) and the first
  Bloomberg extraction (two workbooks for about 100 names in 2-3 whole sectors, and the
  converter with a coverage report). 11 tests pass; `tools/check_rules.py`: RULES OK.
- Waiting: Martin's first load of `SXXP_ls_fund.xlsm` on the terminal.
- Done: M1, the buy process, on fake data (`python main.py`): IR 0.03 and t-stat 0.13 over
  2002-2020, as expected on data with no premium. 24 tests pass, including the look-ahead test; web app (3 pages).
- Next: M2, the sell process (the buffer). Milestones and decisions: `docs/decisions.md`.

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
Performance (summary, growth of 1, drawdown, monthly table). The sidebar picks the fake data or
any folder of `data/` holding the CSV files.

`main.py` prints the summary of the main strategy (the hold-out 2021-2025 stays hidden while
`SHOW_HOLDOUT = False`) and the last book, and writes `output/summary.csv`, `monthly.csv`
(pocket, costs, hedge, index, total fund) and `weights.csv`.

## The model (M1, the buy process)
1. Signals, each month, on index members, accounts lagged 3 months: valuation = minus the
   residual of log(P/B) on ROE inside the sector (winsorized 1 %, 10 stocks at least); quality =
   ROE. Both become z-scores inside the sector, capped at +/-3; score = 50/50.
2. Book: all scored stocks ranked together; the 15 best LONG and the 5 worst SHORT (45 / 15 for the 600 names), at most
   40 % of a side per sector (20 % for the 600 names), a LONG above its sector's average
   and a SHORT below, no LONG with
   a z below -1 and no SHORT with a z above +1; each line 1/15. A month with fewer than 50
   scored stocks is not invested.
3. Fund: index (futures) + pocket. The pocket's net weight is offset by selling the index; its
   own beta over the past 36 months (12 at least) is hedged the next month; costs: 10 bps per
   unit of turnover and 50 bps a year on the SHORTs. Weights set at t earn t to t+1.

## Bloomberg extraction (2-3 whole sectors, about 100 names)
`bloomberg/SXXP_ls_fund.xlsx` (formulas only) and `bloomberg/ls_fund_macros.bas` (macros). On
the terminal: import the macros (Alt+F11, File > Import File), save as `.xlsm`, then follow its
README sheet. The members come from `EURP600N Index` (Params!B13; benchmark B14, rate B15).
- **FreezeValues** turns loaded Bloomberg cells into values: nothing is downloaded twice.
- **UpdateUniverse** lists every ticker ever a member with its BICS sector (BDP).
- **UseBicsSectors** switches a workbook built before 14/12 from GICS to BICS sectors.
- **FillTR / FillPB / FillROE / FillBench** request the full history of names with no data yet.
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
| `app.py`, `app_pages/` | web app: data choice, How it works, Portfolio, Performance |
| `tests/test_app.py` | every page of the app runs on the fake data |
| `main.py` | command line: runs the model, prints the summary, writes output/ |
| `model.py` | the model in one call; the only reader of config.py |
| `src/signals.py` | P/B against ROE residuals, sector z-scores, the score |
| `src/portfolio.py` | LONGs and SHORTs: ranking, sector cap, exclusion, weights |
| `src/backtest.py` | pocket net of costs, index offset, beta hedge, total fund |
| `src/metrics.py` | active return, TE, IR, t-stat, drawdown, beta, turnover, Sharpe |
| `tests/test_signals.py` | residuals, z-scores and selection rules by hand |
| `tests/test_backtest.py` | pocket, offset, beta, drawdown by hand; the look-ahead test |
| `src/bloomberg.py` | layout of the extraction workbooks; parses their saved values |
| `src/convert.py` | parsed workbook -> the six data sets; coverage by year |
| `bloomberg_to_csv.py` | command line: refreshed workbook -> CSV files + checks |
| `tools/build_workbook.py` | builds the extraction workbook (formulas only, no data) |
| `bloomberg/ls_fund_macros.bas` | VBA macros: freeze, universe, fill, add new months |
| `tests/test_bloomberg.py` | workbook layout, parsing and conversion with numbers by hand |
| `tests/test_data.py` | returns by hand, fake data shapes, no premium, CSV round trip |
| `tools/check_rules.py` | KISS checker: files <= 120 lines, functions <= 40, docstrings, hints |

## Data files (`data/<source>/`, git-ignored)
First column = month-end date, then one column per ticker, unless stated.

| File | Content | Bloomberg |
|---|---|---|
| `tr_index.csv` | gross total return index per stock | `TOT_RETURN_INDEX_GROSS_DVDS`, EUR |
| `book_to_price.csv` | book equity / market value | 1 / `PX_TO_BOOK_RATIO` |
| `roe.csv` | return on equity, decimal | `RETURN_COM_EQY` / 100 |
| `member.csv` | 1 if in the index at that month-end | `INDX_MWEIGHT_HIST` on `SXXP Index` |
| `sector.csv` | columns `ticker, sector` | `BICS_LEVEL_1_SECTOR_NAME` (today's) |
| `bench.csv` | columns `date, bench, rf` | `SXXGR Index`, `EUR001M Index` |

The fake data have no premium: every strategy should show about zero alpha on them, and
`test_fake_has_no_premium` checks that lagged B/P and ROE do not forecast returns (|t| < 3).
