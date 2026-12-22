# Decisions and settings record

Martin's decisions, in order. They override the brief (`docs/specs/intrinsic_value_factor_fund.md`)
where the two differ. Every setting tried on the data is added to the log at the bottom, so that
data snooping stays visible (guardrail of the thesis).

## 08/12/2026: the draft model (KISS first, optimise later)
| # | Topic | Decision | Options set aside |
|---|---|---|---|
| 1 | Fundamental factor | **D: P/B against ROE** in the backtest; residual income (B) in the report only | A value composite; C implied cost of capital |
| 2 | Factors | **Minimal "SPICE core": valuation + quality**, 50/50 | thesis 4 factors; analyst-driven package |
| 3 | ESG / stakeholder pillars | **Dropped** | ESG filter; small ESG tilt |
| 4 | Consensus data | **Reported accounts only in the backtest**; current BEst EPS FY1-FY3 in the report, today's names only (Bloomberg daily data cap) | BEst history in the backtest |
| 5 | Quality factor | **ROE only** (as in the thesis) | ROE + stability + leverage; Piotroski F-score |
| 6 | Sell process | **Buffer**: enter in the top N, leave below rank 1.5 x N (LONG 45 -> 68; SHORT mirror 15 -> 23) | pure re-ranking; valuation target; thesis break; stop-loss; minimum holding |
| 7 | Book | **Equitized, 45 LONG / 15 SHORT**, sector cap 20 % of each side | market-neutral pocket; 30/30 |
| 8 | Rebalancing | **Monthly** | quarterly |
| 9 | Factor D regression | In each sector and month, **at least 10 scored stocks**, ROE and log(P/B) **winsorized at 1 %/99 %**, negative book excluded | 5 stocks without winsorizing; pooled with sector dummies |
| 10 | Build order | **Buy, then sell, then risk**, each short and simple; optimisation and theory later | |
| 11 | Where | Built in a Claude Code cloud session, pushed to GitHub `vdswmart-beep/SFC` (public, 15/12) | |
| 12 | First real data | **2-3 whole sectors, about 100 names**, every member at each month-end (no survivorship bias inside them), 2001-12 to 2025-12; hold-out hidden in code | random 100 past members; 100 largest today |
| 13 | Sector classification (14/12) | **BICS level 1 for every name** (`BICS_LEVEL_1_SECTOR_NAME`): on the first load, GICS had no sector for 624 of the 1,655 tickers ever in EURP600N, mostly delisted ones (280 of 623 members in 2003); BICS answered for a delisted name tested | GICS with BICS mapped for the gaps; coverage test first |
| 14 | Book size for the test on ~100 names (15/12) | **15 LONG / 5 SHORT** (as in the thesis); 45 / 15 stays the setting for the 600 names | a higher sector cap; both |
| 15 | Status of the project (15/12) | **Personal, not tied to LFMP; the repository is public to share the findings**. Bloomberg data stay out of it (licence): findings in aggregate form only | private repository with LFMP approval (brief) |
| 16 | Sector cap for the test on 3 sectors (15/12) | **34 % of each side per sector**: 5 LONG per sector (15 on 3 sectors) but 1 SHORT per sector (3 SHORTs on 3 sectors, not 5); 20 % stays the setting for the 600 names | 40 % (6 LONG, 2 SHORT per sector) |
| 17 | Sector cap for the test on 3 sectors, revised (15/12) | **40 % of each side per sector**: 6 LONG and 2 SHORT per sector, so 15 LONG / 5 SHORT on 3 sectors (34 % gave only 3 SHORTs); 20 % stays the setting for the 600 names | 34 % |
| 18 | Signal structure, inspired by Quoniam (22/12) | **Path 3**: a factor -> sub-factor -> signal tree, equal weights inside each level. Built now: Value / accounting (P/B against ROE), Quality / profitability (ROE) and safety (low volatility, 36 months), Sentiment / price (momentum 12-1). Then one fundamental sub-factor at a time, kept only if its rank IC holds (t near 3) before the hold-out | path 1 (price signals only), path 2 (fundamentals only); AI weighting and about 60 signals ruled out (data snooping on ~100 names) |
| 19 | Factor weights (22/12) | **Value 50 %, Quality 25 %, Sentiment 25 %**: keeps the SPICE emphasis on valuation. A fixed tilt, logged as a setting | equal thirds |
| 20 | Fields for the next signals (22/12) | **Loaded now**, with TR, P/B and ROE, in one load: P/E, EV/EBITDA, dividend yield, net income, cash from operations, total assets (sheets PE, EVEBITDA, DY, NI, CFO, TA; field names confirmed with FLDS by Martin, 22/12). Not used by the model until each signal is tested | load later |
| 21 | Sell rule details (22/12) | **A held name that breaks a buy rule leaves at once**, whatever its rank (below its sector's mean, beyond the exclusion threshold, sector cap); SHORTs mirror the LONG buffer (not objected to) | keep it while inside the buffer |
| 22 | Scope of M3, the risk report (22/12) | **Core only**, with the data already loaded: exposures (names, gross, net), net weight per sector, the pocket's past beta before the hedge, historical VaR and CVaR at 95 % of its monthly returns, worst month. Liquidity (needs volume data and a fund size) and hard-to-borrow (no history on Bloomberg Excel) left out; the 50 bps/yr borrow cost stays the proxy | core plus liquidity (a volume sheet in the workbook) |

### Bloomberg extraction (brought forward from M4)
One workbook, `SXXP_ls_fund.xlsm`, with macros (14/12): members of `EURP600N Index` (the
STOXX Europe 600 is not available to Martin; ticker in Params), every ticker ever a member with
today's BICS sector, sector choice, then TR in EUR, P/B, ROE, benchmark and rf. Loaded values
are frozen, and AddNewMonths downloads only the missing month-ends each month.
Limits: today's sector over the whole history; delisted tickers may return #N/A; BDH of
accounts gives the figure by fiscal period, hence the 3-month lag; the benchmark ticker
(B14, EURP600N Index for now) is to confirm, ideally a gross return version.

### The factor tree, as built (22/12)
Each signal becomes a z-score inside its sector (members only, capped at +/-3). A sub-factor is
the mean of its signals' z-scores; a factor the mean of its sub-factors, z-scored again inside
the sector so that every factor has the same spread; score = 0.50 Value + 0.25 Quality + 0.25
Sentiment, for stocks with every factor. On fake data (no premium): IR 0.02, t-stat 0.10,
turnover 8.3x a year (4.9x before: momentum moves faster than value).
Limits: momentum crashes in sharp rebounds (2009); low volatility needs 24 months of returns, so
newly listed names get no score for 2 years; with one signal per sub-factor the tree is still
thin, and the extra turnover costs about 0.3 %/yr more at 10 bps.
Next fundamental signals, from the fields loaded now: E/P (accounting), EBITDA/EV (operations),
dividend yield (yield), accruals = (net income - cash from operations) / total assets
(earnings), asset growth over 12 months (hubris). P/E <= 0 and EV/EBITDA <= 0 are dropped, so
loss-making names get no E/P or EBITDA/EV signal rather than a bad one.

### Factor D, as built in M1
For each month t and sector s (BICS level 1), on index members with P/B > 0 and both figures lagged
`FUND_LAG` = 3 months:
- regress log(P/B) on ROE: log(P/B)_i = a_s + b_s x ROE_i + e_i;
- valuation signal = -e_i (a stock below its sector's line is cheap for its ROE);
- z-score inside the sector, capped at +/-3.

By construction of least squares, e_i is uncorrelated with ROE inside each sector and month, so
the valuation and quality factors do not count the same information twice.

### The sell rule, as built in M2 (22/12)
Each month, a LONG held last month stays while its rank among all scored stocks is within
BUFFER_MULT x N_LONG (1.5 x 15 = 22) and it still passes the buy rules (above its sector's
mean, exclusion, sector cap); the freed slots go to the best new names. SHORTs mirror it from
the bottom (1.5 x 5 = 7). BUFFER_MULT = 1 is plain re-ranking.
On fake data (no premium), 2003-02 to 2020-12:

| Buffer | Turnover x/yr | Costs %/yr | LONGs kept per month | IR | t-stat |
|---|---|---|---|---|---|
| 1.0 (plain re-ranking) | 8.25 | 0.99 | 11.1 of 15 | 0.02 | 0.08 |
| **1.5 (the setting)** | 5.80 | 0.75 | 12.3 of 15 | 0.17 | 0.73 |
| 2.0 | 4.05 | 0.57 | 13.1 of 15 | 0.18 | 0.75 |

The cost saving is real; the IR gap is noise (t < 1 on data with no premium).
Limits: a held name breaking a buy rule leaves at once, whatever its rank (decision 21); floor(1.5 x 5) = 7 gives the SHORTs a
narrower buffer than the LONGs in names; a wider buffer keeps names whose signal has faded,
which only real data can price.

## Milestones (one session, one commit each)
| Step | Content | Status |
|---|---|---|
| M0 | Scaffold: config, fake data with no premium, CSV loader, first tests, rules checker, git | done |
| M1 | Buy: factor D + ROE z-scores, 50/50 score, thesis selection rules, equal weights, beta hedge, costs, backtest, look-ahead test | done 14/12 (fake data: IR 0.03) |
| M2 | Sell: the buffer; turnover and costs against plain re-ranking | done 22/12 (fake data: turnover 8.3 -> 5.8x/yr) |
| M3 | Risk (simple): exposures, beta, sector nets, liquidity, historical VaR/CVaR, hard-to-borrow flag | done 22/12, core only (decision 22): fake data VaR 95 % 5.2 %, CVaR 6.2 % a month |
| M4 | Bloomberg: minimal extraction workbook, converter, coverage report | |
| M5 | Evaluation on Bloomberg data, hold-out hidden; go or no-go with Martin | |
| M6 | Report: residual income per company (value, upside, implied ROE, bear/base/bull) | |
| M7 | The 2021-2025 hold-out, once | |
| M8 | Monthly run (target book, trades, risk report, log); paper trading | |

## Settings tried on real data (log)
| Date | Data | Settings changed from config.py | Result kept? |
|---|---|---|---|
| | | | |
