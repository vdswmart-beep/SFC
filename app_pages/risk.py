"""Page: the risk report of the last book, sector nets and exposures over time."""
import pandas as pd
import streamlit as st

import config
from app_pages.common import current
from src.risk import exposures, sector_nets

data, result = current()
weights, window = result["weights"], result["window"]
st.title("Risk")
st.caption(f"VaR and CVaR: historical, {config.VAR_LEVEL:.0%}, on the pocket's monthly returns "
           "of the evaluation window (hold-out hidden unless SHOW_HOLDOUT). Exposures: the "
           "last book. Liquidity and hard-to-borrow: not covered (decision 22, core only).")
risk = pd.Series(result["risk"]).map(lambda v: f"{v:.2f}" if isinstance(v, float) else v)
st.dataframe(risk.rename("value"), width="stretch")
st.subheader(f"Net weight per sector, last book ({weights.index[-1]:%Y-%m})")
st.bar_chart(sector_nets(weights.iloc[[-1]], data["sector"]).iloc[0].rename("net %") * 100)
if len(window) > 1:
    held = weights.loc[window.index]
    st.subheader("Net and gross weight of the book (%)")
    st.line_chart(exposures(held)[["gross", "net"]] * 100)
    st.subheader("Largest absolute sector net (%)")
    st.line_chart(sector_nets(held, data["sector"]).abs().max(axis=1).rename("largest") * 100)
