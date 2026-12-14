"""Page: the summary of the run, growth of 1, drawdown of the pocket and the monthly table."""
import pandas as pd
import streamlit as st

import config
from app_pages.common import current

data, result = current()
window = result["window"]
st.title("Performance")
if not config.SHOW_HOLDOUT:
    st.caption(f"The hold-out from {config.HOLDOUT_START} stays hidden (SHOW_HOLDOUT = False).")
if len(window) < 2:
    st.warning("Not enough invested months with these data.")
    st.stop()
summary = pd.Series(result["summary"]).map(lambda v: f"{v:.2f}" if isinstance(v, float) else v)
st.dataframe(summary.rename("value"), width="stretch")
st.subheader("Growth of 1")
growth = pd.DataFrame({"Fund (index + pocket)": (1 + window["total"]).cumprod(),
                       "Index": (1 + window["index"]).cumprod(),
                       "Pocket (active)": (1 + window["pocket"]).cumprod()})
st.line_chart(growth)
st.subheader("Drawdown of the pocket")
pocket = growth["Pocket (active)"]
st.area_chart(pocket / pocket.cummax().clip(lower=1.0) - 1)
st.subheader("Monthly table")
st.dataframe(window.round(4), width="stretch")
