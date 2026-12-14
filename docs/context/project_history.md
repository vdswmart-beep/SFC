# Project history: SFC and ls_backtest

The written record of the claude.ai project "Smart Beta model", as of 08/12/2026: what was
built, what was decided, what was measured, and what Martin asked. Claude Code cannot read the
chats themselves; this file stands in for them. Dates are in 2026.

## Thesis context
- Mémoire: *From Smart Beta to Active Management: Integrating Quantitative Factor Signals and
  Fundamental Analysis into Long/Short Equity Portfolio Construction*. Master en Sciences
  Commerciales (SCICOM HD), ICHEC, academic year 2026-27; interviews with industry experts are
  required.
- Tied to Martin's work at LFMP, where he develops a systematic strategy. Aim: find what lets a
  long/short strategy reach a Sharpe ratio above 1.5 while staying robust across market regimes
  and stress periods; study the limits of quant approaches and the persistence of factor alpha.
- Base framework: an equitized long/short portfolio (index exposure plus a market-neutral
  pocket). The thesis deliberately excludes ESG: a pure market focus.
- Hypotheses (thesis README, section 8): H1 factor alpha and the exclusion rule; H2 the Piotroski
  F-score (roadmap); H3 costs and short-selling constraints; H4 regimes and stress periods.
- Data plan: the EURO STOXX 50 on Yahoo Finance first, then the STOXX Europe 600 on Bloomberg
  through the terminal's Excel add-in. ls_backtest must stay as simple and understandable as
  possible, but correct: readability matters most. Everything in the project is in English.
- In October Martin considered dropping the short leg to run the fund long-only with 16 lines.

## Timeline
- 05/10: first version (in French). 10/10: explicit loops. 11/10: pairs inside each sector
  (12 positions) and the Yahoo connector.
- 12/10: V1 in English: spread-weighted pairs, beta hedge on the pocket's own past beta,
  long-only smart beta reference, hold-out 2021-2025, Jobson-Korkie-Memmel Sharpe test, market
  regimes, stress tests, cost grid, charts, positions, Excel report, and the Bloomberg STOXX
  Europe 600 extraction workbook with its converter.
- 18/10: long-only switch (`LONG_ONLY`, or the app's toggle), `model.py` shared by `main.py` and
  the app, the Streamlit app (How it works, Code map, Portfolio, Performance), `src/explain.py`.
  The same day the pairs gave way to one ranking across sectors (10 LONG, 10 SHORT, at most 2
  per sector and side), a sector exposure tab and growth-of-1 charts of the stress periods;
  then N_LONG = 15, N_SHORT = 5 (each line the same size, the net long weight offset by index
  futures) and MAX_SECTOR_SHARE = 20 % of each side per sector. Last git commit seen: 96df527.
- 25/10: Ratios page (the total portfolios against the index for year to date, the last 1, 3 or
  5 years, since start or a calendar year; ex-ante volatility, Sharpe and tracking error over
  the 60 months before; CSV download; calendar-year returns). Max drawdown counts the start as
  a peak. Streamlit 1.56 or later.
- 26/10: VaR and CVaR page (`src/risk.py`, `app_pages/var_cvar.py`) with seven exercises
  (`app_pages/exercises.py`) checked against worked solutions.
- 20/11: the Ratios page grows to 42 ratios in six groups (return, risk, risk-adjusted, against
  the index, distribution, ex ante), each table followed by its formulas, Excel versions and
  settings, read from `RATIOS.md`; new `src/ratios.py` and `src/distribution.py`; series charts
  (base 100, drawdown, rolling return); settings `PERIODS_PER_YEAR`, `MAR_YR`, `VAR_LEVEL`;
  scipy added. 34 tests.
- 20/11 to 01/12: Martin regrouped his finance folders under `~/Finance Bro` (Equity research,
  Finance, SFC). The original `~/Finance/SFC` was emptied on 20/11 at 18:13 (no `.git`, `.venv`
  or `ls_backtest` left) and `~/Finance Bro/SFC` held only the 23 files of the last update, so
  the app failed (`ImportError` on `src/report.py`). On 01/12 the 24 missing files were written
  there: 47 files with the same checksums as the reference version, and 34 tests passed on
  them. The git history and the `data/` folder were not found (probably in the Mac's Bin).
- 08/12: the next build is decided. A new project, `ls_fund` (in `~/Finance Bro`, next to
  `SFC`), written from scratch with Claude Code: a SPICE-like intrinsic value model for the
  STOXX Europe 600, then a long/short model like the thesis one driven by it, then a monthly run
  to launch it (`docs/specs/intrinsic_value_factor_fund.md`). ls_backtest stays the thesis
  model and the reference.

## Measured results (Yahoo data, 2023-04 to 2026-09)
- Main strategy (Composite + exclusion, 15 LONG and 5 SHORT, long/short): active return
  +6.1 %/yr, information ratio 0.78, t-stat 1.5.
- Where the +6.1 comes from: +5.5 universe bias (today's members with their dividends against a
  price index, +8.4 %/yr, times a net exposure of about 65 %), +0.5 from the LONG selection,
  +0.7 from the SHORT selection (t-stats 0.2 to 0.3), -0.7 of costs.
- 16 lines long-only: +8.2 %/yr = +8.4 bias + 0.2 selection - 0.4 costs; 14.8 lines held on
  average (16 in 15 of the 42 months).
- The bias itself: today's 50 members, equally weighted with their dividends, beat the price
  index by 8.4 %/yr (+94 % against +45 %).
- Reading: on Yahoo data the result is almost all bias, and dropping the short leg only looks
  better because of it. Only Bloomberg's members at each date and gross-return index can show
  the real selection skill.

## Questions Martin asked, and the answers in short
- **The bias, simply (26/10).** The stocks are today's winners (they are in the index today) and
  carry their dividends, while the index is a price index: any portfolio that is net long
  beats it without skill.
- **Clear limits besides the data (26/10).** Settings chosen after seeing results (data
  snooping); a t-stat of 1.5, far from the t > 3 that Harvey, Liu and Zhu (2016) ask of a new
  factor; only 20 lines, so a few stocks drive the results; sector bets that the in-sector
  scores do not forecast; fewer SHORTs than LONGs, which flatters results on biased data; the
  hedge uses the pocket's realized beta (it lags, the first 12 months are not hedged, futures
  costs ignored); missing returns count as 0 (no delisting return); today's GICS sectors over
  the whole history; a Sharpe test that assumes independent normal returns (thesis README,
  section 10).
- **B/P and the t-stat (26/10).** Value = book-to-price = book equity / market value
  (Bloomberg: 1 / `PX_TO_BOOK_RATIO`), taken 3 months back (`FUND_LAG`) and turned into a
  z-score inside its sector. t-stat = average monthly active return / its standard deviation x
  square root of the number of months: about 2 for significance at 5 %, 3 for a new factor.
- **Which volatility (25/10).** The standard deviation of the monthly returns (`STDEV.S`) times
  the square root of 12.
- **The volatilities behind a VaR (26/10).** Historical (the last N months, equal weights),
  EWMA (lambda = 0.94), GARCH(1,1) (omega 0.0001, alpha 0.10, beta 0.85, given), implied (the
  VSTOXX for the index), ex ante from the holdings (square root of w'Sigma w). Normal VaR at
  95 % = 1.645 sigma - mu, CVaR = 2.063 sigma - mu (2.326 and 2.665 at 99 %); historical
  simulation needs no volatility.
- **Ratios (20/11).** Martin listed about 40 measures (NAV, absolute, relative, cumulative,
  total, annualized, arithmetic, excess and active return, TWR, MWR/IRR, base 100, rolling
  return, drawdowns, beta, Calmar, Omega, TE, VaR, IR, Sortino, Sharpe, Treynor, Jensen,
  Stutzer, Hurst, success, bull and bear ratios, skewness, kurtosis, Jarque-Bera) and asked,
  under each formula, how to change its window (1, 3, 5 years) or frequency (daily, weekly,
  monthly): all are on the Ratios page, documented in `RATIOS.md`.
- **The STOXX 50 as benchmark (25/10).** A table from 31/12/2025 to 30/09/2026 with YTD and
  annualized return, volatility, Sharpe, maximum loss, beta, TE, IR, cumulative gap and the
  ex-ante volatility and Sharpe of 2021-2025: the Ratios page.

## Other work in the same claude.ai project
- Equity research workbooks: one Bloomberg Excel model per company, a one-page Business
  Analysis exported to PowerPoint, four-page research notes (TSMC BUY, 23/11 and 30/11). See
  `business_analysis_system.md` next to this file. Martin's investment philosophy: bottom-up
  fundamental analysis, quantitative evidence with fundamental judgement, valuation-driven
  decisions, bear/base/bull scenarios, reverse valuation (what the market prices in), explicit
  catalysts, risks and invalidation criteria, honest conviction levels.

## Open items
- In `SFC`: recover `.git` and `data/` from the Bin, or start a new history (`git init`);
  publish the private GitHub repository; run `fetch_yahoo.py` again (the data folder is empty).
- Bloomberg extraction of the STOXX Europe 600 (the thesis workbook is ready: section 4.3 of
  the thesis README) and the Fama-French factors in EUR: needed by both projects.
- In `ls_fund`: the brief's milestones, starting with Martin's decisions.
