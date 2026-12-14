"""Shared by the pages: the run of the model, computed once per data source."""
from pathlib import Path

import streamlit as st

import config
from model import run_model
from src.data import load_data
from src.fake import fake_data

FAKE = "fake data"


def data_sources() -> list[str]:
    """List the fake data and every folder of data/ that holds the CSV files."""
    folders = sorted(str(path.parent) for path in Path("data").glob("*/tr_index.csv"))
    return [FAKE] + folders


@st.cache_resource(show_spinner="Running the model (about 30 seconds)...")
def run(source: str) -> tuple[dict, dict]:
    """Load the data of a source and run the model once; the pages read it from memory."""
    if source == FAKE:
        data = fake_data(config.FAKE_N_STOCKS, config.FAKE_N_MEMBERS, config.FAKE_START,
                         config.FAKE_END, config.SECTORS, config.FAKE_SWAP_SHARE,
                         config.FAKE_SEED)
    else:
        data = load_data(source)
    return data, run_model(data)


def current() -> tuple[dict, dict]:
    """Return the data and the run of the source chosen in the sidebar."""
    return run(st.session_state.get("source", FAKE))
