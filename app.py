"""Web app: pick the data in the sidebar, then a page. Run: streamlit run app.py"""
import streamlit as st

from app_pages.common import data_sources

st.set_page_config(page_title="ls_fund", layout="wide")
st.sidebar.title("ls_fund")
st.sidebar.selectbox("Data", data_sources(), key="source")
st.sidebar.caption("Fake data hold no premium: expect an IR close to 0. "
                   "After a change to config.py, restart the app.")
page = st.navigation([
    st.Page("app_pages/how_it_works.py", title="How it works", icon=":material/menu_book:"),
    st.Page("app_pages/portfolio.py", title="Portfolio", icon=":material/list:"),
    st.Page("app_pages/performance.py", title="Performance", icon=":material/show_chart:"),
    st.Page("app_pages/risk.py", title="Risk", icon=":material/shield:"),
])
page.run()
