"""Page: the LONGs and SHORTs of a month-end, with their scores, and the lines per sector."""
import numpy as np
import pandas as pd
import streamlit as st

from app_pages.common import current

data, result = current()
weights, scores = result["weights"], result["scores"]
invested = list(weights.index[(weights != 0).any(axis=1)])
st.title("Portfolio")
if not invested:
    st.warning("No month is invested with these data.")
    st.stop()
date = st.select_slider("Month-end", options=invested, value=invested[-1],
                        format_func=lambda d: f"{d:%Y-%m}")
held = weights.loc[date][weights.loc[date] != 0]
table = pd.DataFrame({"side": np.where(held > 0, "LONG", "SHORT"),
                      "weight %": (100 * held).round(2),
                      "sector": data["sector"][held.index],
                      "score": scores["score"].loc[date, held.index].round(2),
                      "z valuation": scores["value"].loc[date, held.index].round(2),
                      "z quality": scores["quality"].loc[date, held.index].round(2)})
table = table.sort_values(["side", "score"], ascending=[True, False])
longs, shorts = (held > 0).sum(), (held < 0).sum()
st.caption(f"{longs} LONG, {shorts} SHORT; net weight {100 * held.sum():.1f} % "
           "(offset by selling the index)")
st.dataframe(table, width="stretch")
st.subheader("Lines per sector")
st.bar_chart(table.groupby(["sector", "side"]).size().unstack(fill_value=0))
