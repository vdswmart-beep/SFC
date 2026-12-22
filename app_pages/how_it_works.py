"""Page: the model as a recipe, with the current settings of config.py."""
import streamlit as st

import config



def tree_text() -> str:
    """Describe the factor tree of config.py, one line per factor."""
    lines = []
    for name, spec in config.FACTORS.items():
        parts = [f"{sub}: {', '.join(signals)}" for sub, signals in spec["subfactors"].items()]
        lines.append(f"- **{name.capitalize()} ({spec['weight']:.0%})**: {'; '.join(parts)}")
    return "\n".join(lines)


st.title("How it works")
st.markdown(f"""
**1. Signals -> sub-factors -> factors -> score** (each month-end, index members only;
accounts lagged {config.FUND_LAG} months). `src/signals.py`, `src/scores.py`
{tree_text()}
- *pb_vs_roe*: inside each sector, regress log(P/B) on ROE (winsorized at {config.WINSOR:.0%},
  at least {config.MIN_SECTOR_SIZE} stocks); a stock below the line is cheap for its ROE.
- *roe*: return on equity. *low_vol*: minus the volatility of the last {config.VOL_WINDOW}
  monthly returns. *momentum*: return from t-{config.MOM_LOOKBACK} to t-1.
- Each signal is a z-score inside its sector (capped at +/-{config.Z_CAP:g}); a sub-factor is
  the mean of its signals, a factor the mean of its sub-factors, z-scored again in the sector.

**2. Book** (`src/portfolio.py`)
- All scored stocks ranked together: the {config.N_LONG} best go LONG, the {config.N_SHORT}
  worst SHORT; at most {config.MAX_SECTOR_SHARE:.0%} of a side in one sector.
- A LONG scores above its sector's average, a SHORT below; no LONG with a z below
  -{config.EXCL_THRESHOLD:g}, no SHORT with a z above +{config.EXCL_THRESHOLD:g}.
- Sell rule (buffer): a LONG held last month stays while it ranks within the best
  {config.BUFFER_MULT:g} x {config.N_LONG} and still passes the rules above; the freed slots go
  to the best new names. SHORTs mirror it from the bottom.
- Every line weighs 1/{config.N_LONG}; a month with fewer than {config.MIN_STOCKS_DATE} scored
  stocks is not invested.

**3. Fund** (`src/backtest.py`): index (futures) + the pocket. The pocket's net weight is
offset by selling the index; its own beta over the past {config.BETA_WINDOW} months
({config.BETA_MIN} at least) is hedged the next month. Costs: {config.TC_BPS} bps per unit of
turnover, {config.BORROW_BPS_YR} bps a year on the SHORTs. Weights set at the end of month t
earn the return from t to t+1.

**4. Risk** (`src/risk.py`, Risk page): gross and net weight, net weight per sector, the
pocket's past beta before the hedge, historical VaR and CVaR at {config.VAR_LEVEL:.0%} of its
monthly returns. Not covered: liquidity and hard-to-borrow names.
Hold-out from {config.HOLDOUT_START}: {"shown" if config.SHOW_HOLDOUT else "hidden"}.
""")
