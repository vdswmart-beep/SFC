"""Page: the model as a recipe, with the current settings of config.py."""
import streamlit as st

import config

st.title("How it works")
st.markdown(f"""
**1. Signals** (each month-end, index members only, accounts lagged {config.FUND_LAG} months)
- *Valuation*: inside each sector, regress log(P/B) on ROE (values winsorized at
  {config.WINSOR:.0%}, at least {config.MIN_SECTOR_SIZE} stocks). A stock below the line is cheap
  for its ROE: the signal is minus its residual. `src/signals.py`
- *Quality*: ROE.
- Both become z-scores inside the sector, capped at +/-{config.Z_CAP:g}; the score is
  {config.WEIGHT_VALUE:.0%} valuation + {config.WEIGHT_QUALITY:.0%} quality.

**2. Book** (`src/portfolio.py`)
- All scored stocks ranked together: the {config.N_LONG} best go LONG, the {config.N_SHORT}
  worst SHORT; at most {config.MAX_SECTOR_SHARE:.0%} of a side in one sector.
- A LONG scores above its sector's average, a SHORT below; no LONG with a z below
  -{config.EXCL_THRESHOLD:g}, no SHORT with a z above +{config.EXCL_THRESHOLD:g}.
- Every line weighs 1/{config.N_LONG}; a month with fewer than {config.MIN_STOCKS_DATE} scored
  stocks is not invested.

**3. Fund** (`src/backtest.py`): index (futures) + the pocket. The pocket's net weight is
offset by selling the index; its own beta over the past {config.BETA_WINDOW} months
({config.BETA_MIN} at least) is hedged the next month. Costs: {config.TC_BPS} bps per unit of
turnover, {config.BORROW_BPS_YR} bps a year on the SHORTs. Weights set at the end of month t
earn the return from t to t+1.

**Not built yet**: the sell rule (buffer at {config.BUFFER_MULT:g} x N, M2) and the risk
report (M3). Hold-out from {config.HOLDOUT_START}: {"shown" if config.SHOW_HOLDOUT else "hidden"}.
""")
