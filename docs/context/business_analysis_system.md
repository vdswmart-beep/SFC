# Business Analysis → PowerPoint (Equity research workbooks)

Built 17-Nov-2026 from Martin's "Business Analysis" framework image. Goal: a one-page company snapshot per name to build fundamental views (L/S analyst track).

## Data source (since 19-Nov-2026): Bloomberg only
- Martin asked for no Python and no source other than Bloomberg. Workbooks have 16 sheets: README, Dashboard, Control, BBG_Page, BBG_Data, PM_View, Business, Model, Segments, Valuation, Risk, Comps, Prices, Data, Export, Log.
- BBG_Page = Bloomberg formulas (BDP with FUND_PER=Y / EQY_FUND_YEAR for 4 reported years, BEst consensus 1FY-3FY, peers, BDH daily prices, BDS segments). BBG_Data = same cells as values. Named range BBG_BLOCK (BBG_Page!A1:AG1101) is pasted as values onto BBG_Data!A1, by macro FreezeBloomberg or manual paste-special values.
- Layout: feed A:N (v1..v7 in E:K, field names L/M, scale N), status O9, prices P:W, FX tickers and BDH dates X2:X8, segments Y:AG (values AC:AF, Bloomberg segment name AG, profit rows can carry their own name); BBG_Data AI:AL = manual segment entry, priority, never overwritten. BDS staging outside the block: AL8 (revenue) and AL30 (profit), cleaned names in AT.
- Since 23-Nov-2026 (template fix after the TSMC refresh): BDH window = 3 years (X6 = TODAY()-1095) so that 6-day calendars fit the 1,100 price rows; benchmark and FX BDH are staged with their own dates in BBG_Page AW:BB (outside the block) and matched on the stock's dates in S, V, W (MATCH type 1 = previous value). Prices sheet: weekend rows (Bloomberg repeats Friday's close on Saturdays for Taiwan) carry no return and are excluded from the 1Y/2Y windows (L, M); weekday returns are measured against the last weekday row; running peak/drawdown (N:Q) use the stock alone over every row of the window. Weekly (Friday) returns in U:Y; Risk rows 30-31 = weekly beta and correlation vs benchmark, with a benchmark lag input in Risk!C34 (1 = stock closes before the index, e.g. Taiwan vs SOX).
- Control: C5 code (file names), C6 ticker Bloomberg, C8 benchmark, C9 investor ccy, C11 last reported FY (2026 for March year-ends 5802.T and NG.L — confirmed correct on the terminal), D15 risk-free rate. Martin pulls data on Windows at the terminal and analyses on a MacBook Air.
- The Python generator (build_template.py and helpers) lived in an earlier Claude workspace that no longer exists (lost before 30-Nov-2026). From then on, workbooks are updated by editing the xlsm XML in place (cells of BBG_Data and PM_View; fullCalcOnLoad), which keeps VBA, buttons and charts. Rebuilding a template from scratch would need the generator rewritten.

## Bloomberg Excel lessons (from Martin's terminal)
- BDH/BDS must not be nested inside IFERROR/IF: otherwise only the first cell is returned.
- BDH with relative dates "-4Y","" returned "#N/A Start Date" on his terminal; explicit date cells (TODAY()-N, TODAY()) work.
- One BDS(PG_REVENUE / PG_OPERATING_INCOME, "FUND_PER=Y", "EQY_FUND_YEAR=<last FY>") returns 7 columns: name, level, latest FY then 4 prior years. Several BDS side by side 3 columns apart collide (#SPILL!).
- BDS sub-segment names are indented with non-breaking spaces; missing years come back as about -2.4e-14 (treated as blank).
- Bloomberg segment names differ from reported names (5802: "Automotive Business", "Info-communications Business", "Environment & Energy Business"...); mapping uses exact (cleaned) then partial match.
- Coverage gaps seen: CEG only "Customer"/"Other" (regions manual); SU.PA no segment profit field (PG_OPERATING_INCOME = N/A); PRY sub-segment profit (I&C, Specialties, Other) missing for FY2025; ENI revenue only for combined lines (Enilive & Plenitude, Refining & Chemicals) and FY2022 on the old structure; 2330 TT product segments = "Semiconductor Chips" (by node) + "Others", no platform split, no segment profit.
- 2330 TT with "Days=W" returns Mondays to Saturdays (Saturday = Friday's close), while the SOX and FX return Mondays to Fridays: row-by-row alignment was wrong, 4 years overflowed the 1,100 rows (price date stuck), and Saturdays added zero returns (313 "days" a year, VaR understated). Fixed as above; Martin spotted the Prices L/M issue.
- On 30-Nov Martin refreshed the OLD TSMC workbook (pre-fix, 4-year window); the full BDH spill on BBG_Page let the series be rebuilt. Next refreshes should use the fixed workbook (delivered 1-Dec).
- LAST_UPDATE_DT came back as text; price date = last BDH date. CUR_MKT_CAP ignored the currency override → CRNCY_ADJ_MKT_CAP with EQY_FUND_CRNCY.
- "RefreshEntireWorkbook" macro may not exist in the new add-in: RefreshBloomberg falls back to Application.CalculateFull.
- 5802.T did a 4-for-1 split effective 1-Jul-2026; Bloomberg data are split-adjusted.

## Framework (27 items, 5 blocks + banner)
- Company Management: Quality, Track record, Incentives, Ownership and control, Board composition, Compliance (keys mgmt_quality, mgmt_track, mgmt_incent, mgmt_owner, mgmt_board, mgmt_compl)
- Market Dynamics: Market size, Growth rate, Competitive structure, Relationship with suppliers, Competitors, Pricing power (mkt_size, mkt_growth, mkt_struct, mkt_suppl, mkt_comp, mkt_pricing)
- Business Fundamentals: Products and services, Clients, Value proposition, Business model, Technology, Roadmap (bf_products, bf_clients, bf_value, bf_model, bf_tech, bf_roadmap)
- Governance & Regulation: Legal framework, Regulatory structures, Outlook and influence (reg_legal, reg_struct, reg_outlook)
- Financial Model: P&L, B/S, CF, ROCE, Capital allocation, Shareholder returns (fin_pl, fin_bs, fin_cf, fin_roce, fin_capal, fin_sh) — auto text from Model when data is loaded
- Banner: "Detailed understanding to form an edge over the broader market"

## Business sheet
- Columns: A key, B block, C item, D headline (slide 1), E detail, F source, G link, H auto (model), I PM signal (Positive/Neutral/Negative), J PM note, K shown, L length check.
- Rows 4-7: summary (research), PM edge (D5, PM only), open questions (research, neutral), research as-of. Items rows 10-36; key numbers 39-53; valuation snapshot 55-65; segment mix 67-75.
- Macros (module BAExport): ImportBusiness, ExportBusinessAnalysis (6 slides: schema, key numbers, 4 detail slides), ExportAllBusinessAnalysis (schema + key numbers for every ER_*.xlsm in folder). FreezeBloomberg also imports the research file.
- Macros never write PM columns (I, J) or the edge (D5).

## Research layer contract (what Claude delivers per company)
- File: Models/data/business_<CODE>.txt, ASCII, tab-separated: key, headline, detail, source label, url. Special keys _summary, _questions, _asof.
- Headline limits: 140 chars (280 for Governance & Regulation). Detail <= 330.
- Facts with sources only, English. No rating, no thesis, no signals; questions must be neutral.

## TSMC (2330.TW)
- 23-Nov-2026: BUY (from HOLD on 3-Nov), conviction Medium, 14x 12m-forward EPS, scenarios 25/56/14/5, estimates = model v2. Long 2330 TT vs short SOXX, beta-adjusted. Audience: hedge fund / recruitment. Deliverables: deck (Slides artifact, 13 slides) + 4-page note (DOCX/PDF, English).
- 30-Nov-2026 interview (Martin's decisions, after a Bloomberg refresh at NT$2,280): BUY kept, conviction Medium ("stress on AI valuations"); 14x kept; bear raised to 20% taken from base → scenarios 25/50/20/5; estimates = model v2 unchanged (consensus moved −0.3%/−0.4%); hedge 0.55x SOXX confirmed. No price trigger (a rally stays BUY on momentum); instead position at half size while reward-to-risk (target vs bear) < 1x, i.e. above NT$2,130, full size below. Exit BUY: 2027 guide < +20% US$ (context-dependent), NVIDIA order cuts / restatement / second Huang exit, military escalation around Taiwan or US measures wider than China revenue. SELL: gross margin < 64% for two quarters, any cause.
- 30-Nov numbers: PT NT$2,550 (14x × 182.8 = 2,559), +11.8% / +13.4% TR (below the +15% band, so Dashboard shows "diffère de la bande" — explained by sizing), PW NT$2,484 (+8.9%), bear NT$1,709 (−25%), reward-to-risk 0.47x. Weekly beta 2330 (US$) vs SOX 0.43–0.57 (mean 0.52), corr ~0.72, hedged vol ~23% vs 33%; spread +22% over 1Y, +6.7% since 23-Nov. BEst EPS 111.2 / 148.8 / 188.0, mean target NT$3,392 (41); peer P/E median 20.1x (NVDA 10.3x, AMD 28.7x). NVIDIA reinstated Huang on 23-Nov (Form 8-K); board investigation continues; Reuters-reported SEC accounting review still open.
- Deliverables 1-Dec-2026: workbook ER_2330.TW.xlsm (fixed template + 30-Nov data + PM view), note TSMC_BUY_note_1Dec2026 (DOCX/PDF, 4 pages), deck updated in place (same artifact).

## Status (1-Dec-2026)
- Bloomberg data loaded for 12 companies (TSMC on 30-Nov); Mac package (20-Nov) predates the template fixes above.
- Prysmian (PRY.MI) research layer done, as of 17-Nov-2026 (pilot).
- Pending research: GEV, CEG, SU.PA, 5802.T, ENI.MI, NEE, IBE.MC, SO, DUK, NG.L, 2330.TW.
