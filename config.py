"""Every parameter of the model, each with a comment. src/ never reads this file.

The choices are Martin's, recorded in docs/decisions.md (08/12/2026).
"""

# --- Fake data (built to hold no premium) ---
FAKE_SEED = 42                  # random seed: the same fake data at every run
FAKE_N_STOCKS = 700             # tickers ever in the fake universe
FAKE_N_MEMBERS = 600            # index members at each month-end, like the STOXX Europe 600
FAKE_START = "2002-01-31"       # first month-end (prices start 3 years before signals)
FAKE_END = "2025-12-31"         # last month-end
FAKE_SWAP_SHARE = 0.01          # share of members replaced each month
SECTORS = [                     # the 11 BICS level 1 sectors (Martin, 14/12: BICS for all)
    "Communications", "Consumer Discretionary", "Consumer Staples", "Energy", "Financials",
    "Health Care", "Industrials", "Materials", "Real Estate", "Technology", "Utilities",
]

# --- Signals (M1) ---
FUND_LAG = 3                    # months between a fiscal figure and its use (publication delay)
Z_CAP = 3.0                     # z-scores capped at +/- this value
MIN_SECTOR_SIZE = 10            # a sector with fewer scored stocks gets no score
WINSOR = 0.01                   # ROE and log(P/B) winsorized at 1 % / 99 % before the regression
WEIGHT_VALUE = 0.5              # weight of the valuation factor (P/B against ROE) in the score
WEIGHT_QUALITY = 0.5            # weight of the quality factor (ROE) in the score

# --- Buy process (M1) ---
N_LONG = 15                     # number of LONGs (test on ~100 names; 45 for the 600)
N_SHORT = 5                     # number of SHORTs (test on ~100 names; 15 for the 600)
MAX_SECTOR_SHARE = 0.34         # share of each side one sector may hold (test on 3 sectors)
EXCL_THRESHOLD = 1.0            # no LONG with a z below -1, no SHORT with a z above +1
MIN_STOCKS_DATE = 50            # a month with fewer scored stocks is not invested

# --- Sell process (M2) ---
BUFFER_MULT = 1.5               # a LONG leaves below rank 1.5 x N_LONG, a SHORT mirrors it

# --- Book, hedge and costs ---
STRUCTURE = "equitized"         # index futures + beta-hedged long/short pocket
REBALANCE_MONTHS = 1            # rebalancing every month
BETA_WINDOW = 36                # months of the pocket's own past returns for its beta
BETA_MIN = 12                   # fewer months: no hedge
TC_BPS = 10                     # transaction cost, bps per unit of turnover
BORROW_BPS_YR = 50              # borrow fee on the SHORTs, bps a year
COST_GRID_TC = [0, 10, 20]      # cost grid: transaction costs (bps)
COST_GRID_BORROW = [0, 50, 100]  # cost grid: borrow fees (bps a year)

# --- Evaluation ---
HOLDOUT_START = "2021-01-31"    # 2021-2025: the final test, used once
SHOW_HOLDOUT = False            # keep False until the final test (M7)
