# Brief: a SPICE-like intrinsic value model and a thesis-style long/short fund

Written on 08/12/2026 for Claude Code, which builds this project from scratch in this folder.
The thesis model (`docs/context/thesis_model_README.md`) is the reference for the long/short
design and the lessons, not code to reuse. The choices marked **[Martin]** are his to make before
the code that depends on them; everything else is a proposal to challenge.
**Update 08/12/2026:** Martin's decisions are in `docs/decisions.md` and override this brief
(draft = valuation + quality, no ESG, reported accounts only in the backtest;
personal project, public repository, not tied to LFMP).

## 1. The goal
1. **The intrinsic value of each STOXX Europe 600 company.** "SPICE-lite": a stakeholder score
   moves the cost of equity, a valuation gives the intrinsic value per share, the upside against
   the price and what the price implies (reverse valuation).
2. **A long/short model like the one Martin studies in his thesis**, with the intrinsic value as
   its core signal: ranking inside sectors, best names LONG and worst SHORT, sector caps, a
   beta-hedged pocket, costs, and the thesis's evaluation (regimes, stress periods, Sharpe test,
   hold-out). The thesis's aim applies: a Sharpe ratio above 1.5 that holds across market
   regimes and stress periods.
3. **Running it every month**: target book, trade list and risk report, paper-traded before any
   capital is committed.

## 2. What SPICE is (the reference, not a copy)
- Sycomore AM's fundamental analysis model rests on one conviction: a company creates
  sustainable value only if it shares that value with its stakeholders. There are five of them
  [1]:
  - **S, Society & Suppliers**: societal contribution of the products and of the company as an
    employer, citizenship, human rights, control of the subcontracting chain;
  - **P, People**: employee fulfilment, skills, engagement, diversity and equity;
  - **I, Investors**: strength of the business model, quality of governance, alignment of the
    stakeholders' interests, an attractive and sustainable return on equity;
  - **C, Clients**: added value of the products and services, consistency of the marketing
    strategy, product risks, digital responsibility;
  - **E, Environment**: environment in the strategy, direct and indirect impacts, transition and
    physical risks.
- As Torricelli and Torelli (2024) describe it [2]: more than 90 qualitative and quantitative
  criteria; each stakeholder rated from 1 to 5; a weighted average whose weights depend on the
  sector and business lines, by default 10 % Society, 15 % People, **50 % Investors**,
  15 % Clients and 10 % Environment (they cite Sycomore, 2022).
- The link to valuation: Sycomore's fund managers adjust the beta of the companies they value by
  the SPICE rating: A+ -20 %, A -10 %, B 0 %, C +10 %, C- +20 % (the paper cites the PRI) [2].
  A better-rated company gets a lower cost of capital, hence a higher value.
- The paper's caveat, from its Eni case: a beta adjustment alone does not capture the whole
  value of sustainability [2].
- Sycomore also uses proprietary metrics (Net Environmental Contribution, Societal Contribution,
  Responsible Employment Score, SACRE for well-being at work) [1]. They need its own research,
  so they are out of scope here.

## 3. SPICE-lite: the intrinsic value model
### 3.1 Five pillar scores from Bloomberg data
Each pillar holds a few measurable metrics. Each metric becomes a percentile inside the stock's
GICS sector at the date; a pillar is the average of its percentiles, scored from 1 to 5 by
quintile. Transparent, reproducible, and no analyst judgement inside the backtest.

| Pillar | Question | Candidate metrics (mnemonics to confirm with FLDS on the terminal) | Default weight |
|---|---|---|---|
| Society & Suppliers | Is it useful to society and fair with suppliers? | controversies; human-rights and supply-chain policies (ESG fields) | 10 % |
| People | Does it create good jobs? | headcount growth over 3 years (`NUM_OF_EMPLOYEES`); employee turnover; share of women in the workforce and in management | 15 % |
| Investors | Does it earn more than its cost of capital, durably? | ROIC - WACC (`RETURN_ON_INV_CAPITAL`, `WACC`); ROE level and stability (`RETURN_COM_EQY`); cash conversion (`CF_FREE_CASH_FLOW` / net income); net debt / EBITDA (`NET_DEBT`, `EBITDA`); board independence | 50 % |
| Clients | Do clients value what it sells? | gross margin level and stability (pricing power); stability of revenue growth; R&D / sales | 15 % |
| Environment | Does it limit its impact and its transition risk? | carbon intensity (scope 1 + 2 emissions / revenue) and its trend; environmental controversies | 10 % |

- ESG fields start late and cover fewer companies: a missing pillar is reweighted away, and the
  backtest reports the coverage per year.

### 3.2 From the score to the cost of equity
- Cost of equity k = rf + beta_adj x ERP, with beta_adj = beta x (1 + a(score)).
- a(score), Sycomore's grid mapped onto the 1-5 score (the mapping is ours, to calibrate):
  4.5 or more -20 %; 4.0 to 4.5 -10 %; 3.0 to 4.0 0 %; 2.5 to 3.0 +10 %; below 2.5 +20 %.
  Linear alternative: a = -0.10 x (score - 3), capped at +/-20 %. **[Martin]**
- beta: 60 monthly returns against the STOXX Europe 600 (`SXXGR Index`), shrunk toward 1 as
  Blume does (0.67 x beta + 0.33). rf: the 10-year Bund; ERP: one European equity risk premium
  in `config.py`. **[Martin]** the sources of rf and ERP.

### 3.3 Valuation: residual income first
- **Residual income, proposed as the engine for all 600 names, banks and insurers included:**
  V0 = B0 + sum over t = 1..T of (ROE_t - k) x B_(t-1) / (1 + k)^t, with the clean-surplus
  book value B_t = B_(t-1) + EPS_t - DPS_t.
  - Years 1 to 3: consensus EPS (BEst FY1 to FY3) and the payout ratio; then ROE fades linearly
    to k (or to the sector median) by year T = 12, with no value created after T.
    **[Martin]** T and the fade target.
  - Few inputs (book value, EPS forecasts, payout, k), defined for financials, and the classic
    academic set-up for a value-to-price signal (Frankel and Lee, 1998).
- **DCF (free cash flow to the firm, two stages) as a check for non-financials:** EV = sum of
  FCFF_t / (1 + WACC)^t + terminal value; equity = EV - net debt - minorities; per share. More
  inputs, so more noise across 600 names.
- **[Martin]** residual income as the engine and DCF as the check, or the reverse.

### 3.4 Outputs per company and month-end
Intrinsic value per share; upside = IV / price - 1; bear, base and bull values (for example the
fade target and k moved by one point); the **implied ROE**, the ROE the price prices in (reverse
valuation, solved numerically, e.g. with `scipy.optimize.brentq`); the five pillar scores.

## 4. The long/short model, as in the thesis
Rebuild the thesis model's design (`docs/context/thesis_model_README.md`, sections 6 and 8 to
10); change only what this brief or Martin changes.
- **Universe and benchmark:** the STOXX Europe 600 members at each month-end
  (`INDX_MWEIGHT_HIST` on `SXXP Index`), so no survivorship bias; benchmark `SXXGR Index`
  (gross return); risk-free rate `EUR001M Index`.
- **Signals:** the upside as a z-score inside its GICS sector at each date (index members only,
  capped at +/-3). **[Martin]** the upside alone, or in a composite with the thesis's four
  factors (value B/P, momentum 12-1, quality ROE, low volatility), and with which weights.
- **Selection:** all scored stocks ranked together; the N_LONG best go LONG and the N_SHORT
  worst SHORT; one sector holds at most a share of each side (20 % in the thesis); a LONG scores
  above its sector's average and a SHORT below; exclusion rule (no LONG with any z below -1, no
  SHORT with any z above +1); sectors with too few scored stocks left out; a month with too few
  scored stocks not invested.
- **Weights:** every line the same size, the LONGs +100 % and the SHORTs -N_SHORT/N_LONG; the
  net long weight offset by selling index futures.
- **Structure:** equitized (the index through futures plus the self-financing pocket), as in the
  thesis, or the market-neutral pocket alone. **[Martin]**
- **Hedge:** the pocket's beta, estimated on its own past 36 monthly returns (12 at least), sold
  with index futures the next month. The thesis found that single-stock betas over-hedge.
- **Costs:** 10 bps per unit of turnover and a 50 bps a year borrow fee on the SHORTs, with a
  cost grid (0/10/20 bps x 0/50/100 bps a year).
- **Time convention:** weights set at the end of month t with the data known then, earning the
  return from t to t+1; accounts lagged 3 months; regimes known a month ahead.
- **Evaluation:** first the rank IC of the signal with the next 1, 3 and 12-month returns and
  the returns of its quintiles; then active return, tracking error, information ratio, t-stat,
  maximum drawdown of the active return, active beta and turnover; the Sharpe test against the
  benchmark (Jobson-Korkie with Memmel's correction); the alpha against the Fama-French five
  factors plus momentum (Newey-West); the information ratio by regime (bull or bear x high or
  low volatility); the stress periods (GFC 2008-09, euro crisis 2011-12, Covid 2020, inflation
  2022); the factsheet ratios (`docs/context/RATIOS.md`).
- **Size:** 15 LONG and 5 SHORT on the EURO STOXX 50 in the thesis; 45 and 15 suggested for 600
  names. **[Martin]**

## 5. Running it every month
- Data: Martin refreshes the Bloomberg workbook on the terminal; the converter writes the CSVs.
- Model: intrinsic values and signals; the target book (LONGs and SHORTs with their weights,
  the index futures to sell for the hedge), its expected turnover and costs.
- Trades: the list that moves the current book to the target book.
- Risk report: gross and net exposure, beta, net weight per sector, liquidity (days to trade at
  a share of the average daily volume), VaR and CVaR, names that may be hard to borrow.
- Every run logged (inputs, settings, outputs), so that live results can be compared with the
  backtest.
- Paper trading first, for a period fixed in advance, with stop rules written beforehand
  (drawdown, tracking error). **[Martin]**
- The run proposes; Martin decides and places any order. No automated execution.

## 6. Code layout (proposal)
```
ls_fund/
├── CLAUDE.md, README.md, requirements.txt, config.py
├── bloomberg/                extraction workbook (template only; refreshed copies go to data/)
├── data/  output/            git-ignored
├── src/
│   ├── data.py               reads the CSV files; fake data that hold no premium
│   ├── pillars.py            metrics -> sector percentiles -> pillar scores 1-5 -> score
│   ├── discount.py           beta, its adjustment by the score, cost of equity
│   ├── valuation.py          residual income (and DCF): value, upside, implied ROE
│   ├── signals.py            sector z-scores and the composite
│   ├── portfolio.py          LONG and SHORT selection, sector caps, weights
│   ├── backtest.py           pocket, hedge, costs, total portfolio
│   ├── metrics.py            statistics and tests of section 4
│   ├── risk.py               exposures, liquidity, VaR and CVaR
│   └── monthly_run.py        target book, trades, risk report, run log
├── tests/
└── app.py, app_pages/        later: one company, portfolio, performance, risk
```
The extraction workbook of the thesis (`~/Finance Bro/SFC/ls_backtest/bloomberg/
SXXP_extraction.xlsx`, with members, total return, P/B, ROE and benchmark sheets and a README
sheet) and its converter are the starting point for the new fields.

## 7. Milestones (one Claude Code session and one commit each)
- **M0. Scaffold:** folders, `requirements.txt`, `config.py`, fake data, the first tests,
  `tools/check_rules.py` OK, a git history.
- **M1. Valuation core on fake data:** residual income, clean surplus, fade, implied ROE; tests
  with hand-worked numbers.
- **M2. Cost of equity:** beta, Blume shrinkage, the score adjustment; tests.
- **M3. Pillars:** metrics, sector percentiles, 1-5 scores, missing pillars reweighted; tests.
- **M4. Bloomberg extraction:** the workbook sheets for the new fields, the converter, a
  coverage report; Martin refreshes on the terminal.
- **M5. One company:** a view of one company (pillars, cost of equity, value, scenarios,
  implied ROE), checked on a few names against Martin's equity research workbooks.
- **M6. The long/short model on fake data:** signals, selection, weights, hedge, costs,
  backtest; the look-ahead test.
- **M7. Evaluation on Bloomberg data, hold-out hidden:** IC and quintiles, then section 4's
  tables; go or no-go with Martin.
- **M8. Final test:** the 2021-2025 hold-out, once.
- **M9. Monthly run:** target book, trades, risk report, log; paper trading starts.
- **M10. Launch:** Martin's decision.

## 8. Decisions for Martin before M1
1. **Scope.** The thesis deliberately excludes ESG, and SPICE-lite brings stakeholder and ESG
   data into the valuation. A separate project (LFMP or personal), an extension of the thesis,
   or SPICE-lite without its ESG pillars (Investors and Clients only)?
2. The valuation engine: residual income or DCF first.
3. The pillar weights: Sycomore's defaults (10/15/50/15/10), equal weights, or by sector.
4. The beta adjustment: grid or linear, and its size.
5. ESG data on his terminal: which fields, from which year, for how many STOXX 600 names.
6. The signals of the long/short model: the upside alone or in a composite, and the weights.
7. The book: equitized or market-neutral pocket; numbers of LONGs and SHORTs; sector cap;
   monthly or quarterly rebalancing (intrinsic values move slowly, and quarterly cuts costs).
8. Consensus estimates (BEst: closer to what analysts value) or reported accounts only (simpler,
   less look-ahead risk).
9. The launch: where (LFMP or his own account), capital, length of the paper trading, stop
   rules; LFMP's approval and the aggregate-only rule (CLAUDE.md).

## 9. Guardrails learned in the thesis
- Judge the signal on Bloomberg point-in-time data only: on Yahoo data, +5.5 of the +6.1 %/yr
  was bias.
- Fix one set of settings before looking at the hold-out, and record every setting tried: data
  snooping was a stated limit of the thesis model.
- Ask a new factor for a t-stat around 3 (Harvey, Liu and Zhu, 2016), not 2.
- Few lines make a few stocks drive the result; fewer SHORTs than LONGs flatter results on
  biased data; a realized-beta hedge lags.
- The model informs; Martin decides.

## Sources
1. Sycomore AM, "A responsible and engaged asset manager" (SPICE and its methodologies):
   https://en.sycomore-am.com/responsible-approach
2. Torricelli, C. and Torelli, A. (2024), "Different approaches to integrate sustainability in
   corporate valuation: the case of Eni S.p.A.", CEFIN Working Paper No 95, University of Modena
   and Reggio Emilia:
   https://iris.unimore.it/retrieve/2fa407a0-dc04-4227-b6ba-d13beb5d85df/CEFIN-WP95.pdf

Further reading: Frankel, R. and Lee, C. M. C. (1998), "Accounting valuation, market
expectation, and cross-sectional stock returns", *Journal of Accounting and Economics*;
Harvey, C. R., Liu, Y. and Zhu, H. (2016), "... and the Cross-Section of Expected Returns",
*Review of Financial Studies*.
