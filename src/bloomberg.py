"""Layout of the Bloomberg extraction workbook and the parsing of its refreshed values.

Every Bloomberg block sits STEP columns apart: block k starts in column STEP x k (0-based).
Members: month-end date in row 1, its yyyymmdd text in row 2, the BDS output from row 3.
TR, PB, ROE, Bench: the ticker in row 1, the BDH output (date, value) from row 3.
"""
from datetime import datetime

import pandas as pd

STEP = 3                        # columns between two Bloomberg blocks (2 used + 1 empty)
FIRST_ROW = 3                   # first row of every BDS / BDH output (1-based)
N_SLOTS = 200                   # ticker slots in the TR, PB and ROE sheets
UNIVERSE_ROWS = 1500            # rows kept for the unique tickers of the Universe sheet
FIELDS = {"TR": "TOT_RETURN_INDEX_GROSS_DVDS", "PB": "PX_TO_BOOK_RATIO",
          "ROE": "RETURN_COM_EQY"}


def clean_ticker(value: object) -> str | None:
    """Return 'NESN SE' from 'NESN SE' or 'NESN SE Equity'; None for blanks and errors."""
    if not isinstance(value, str) or value.strip() == "" or value.startswith("#"):
        return None
    ticker = value.removesuffix(" Equity").strip()
    return ticker if ticker else None


def as_number(value: object) -> float | None:
    """Return a cell as a float, or None for blanks, texts and Bloomberg errors."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_blocks(rows: list[list]) -> dict[str, pd.Series]:
    """Read every (date, value) block of a sheet into one series per ticker of row 1."""
    series = {}
    for col in range(0, len(rows[0]), STEP):
        ticker = clean_ticker(rows[0][col])
        if ticker is None:
            continue
        points = {}
        for row in rows[FIRST_ROW - 1:]:
            if col + 1 >= len(row):
                break
            value = as_number(row[col + 1])
            if isinstance(row[col], datetime) and value is not None:
                points[pd.Timestamp(row[col]) + pd.offsets.MonthEnd(0)] = value
        series[ticker] = pd.Series(points, dtype=float)
    return series


def parse_members(rows: list[list]) -> dict[pd.Timestamp, set[str]]:
    """Read the members of the index at each month-end from the Members sheet."""
    members = {}
    for col in range(0, len(rows[0]), STEP):
        date = rows[0][col]
        if date is None or isinstance(date, str):
            continue
        tickers = set()
        for row in rows[FIRST_ROW - 1:]:
            ticker = clean_ticker(row[col]) if col < len(row) else None
            if ticker is not None:
                tickers.add(ticker)
        members[pd.Timestamp(date) + pd.offsets.MonthEnd(0)] = tickers
    return members


def parse_selected(rows: list[list]) -> pd.Series:
    """Read the selected tickers and their sector (Universe sheet, columns E and F)."""
    sector = {}
    for row in rows[1:]:
        ticker = clean_ticker(row[4]) if len(row) > 5 else None
        if ticker is not None and isinstance(row[5], str) and not row[5].startswith("#"):
            sector[ticker] = row[5]
    return pd.Series(sector, name="sector", dtype=object)
