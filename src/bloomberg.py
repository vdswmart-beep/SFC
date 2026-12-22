"""Layout of the Bloomberg extraction workbook and the parsing of its refreshed values.

Every Bloomberg block sits STEP columns apart: block k starts in column STEP x k (0-based).
Members: month-end date in row 1, its yyyymmdd text in row 2, the BDS output from row 3.
Field sheets (FIELDS) and Bench: the ticker in row 1, the BDH output (date, value) from row 3.
"""
from datetime import datetime

import pandas as pd
from openpyxl.utils.datetime import from_excel

STEP = 3                        # columns between two Bloomberg blocks (2 used + 1 empty)
FIRST_ROW = 3                   # first row of every BDS / BDH output (1-based)
N_SLOTS = 200                   # ticker slots in each field sheet
UNIVERSE_ROWS = 2500            # rows for the tickers ever a member (Universe sheet)
CORE_FIELDS = {"TR": "TOT_RETURN_INDEX_GROSS_DVDS", "PB": "PX_TO_BOOK_RATIO",
               "ROE": "RETURN_COM_EQY"}
# Fields for the next fundamental signals (Martin, 22/12: loaded now, tested one at a time).
# Names from memory: to confirm with FLDS on the terminal before the load.
EXTRA_FIELDS = {"PE": "PE_RATIO", "EVEBITDA": "EV_TO_T12M_EBITDA", "DY": "EQY_DVD_YLD_12M",
                "NI": "NET_INCOME", "CFO": "CF_CASH_FROM_OPER", "TA": "BS_TOT_ASSET"}
FIELDS = {**CORE_FIELDS, **EXTRA_FIELDS}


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


def as_month_end(value: object) -> pd.Timestamp | None:
    """Return a date cell (a date or an Excel serial number) as its month-end, else None."""
    if isinstance(value, datetime):
        return pd.Timestamp(value) + pd.offsets.MonthEnd(0)
    number = as_number(value)
    if number is None or not 1 <= number <= 100000:
        return None
    return pd.Timestamp(from_excel(number)) + pd.offsets.MonthEnd(0)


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
            date, value = as_month_end(row[col]), as_number(row[col + 1])
            if date is not None and value is not None:
                points[date] = value
        series[ticker] = pd.Series(points, dtype=float)
    return series


def parse_members(rows: list[list]) -> dict[pd.Timestamp, set[str]]:
    """Read the members of the index at each month-end from the Members sheet."""
    members = {}
    for col in range(0, len(rows[0]), STEP):
        date = as_month_end(rows[0][col])
        if date is None:
            continue
        tickers = set()
        for row in rows[FIRST_ROW - 1:]:
            ticker = clean_ticker(row[col]) if col < len(row) else None
            if ticker is not None:
                tickers.add(ticker)
        members[date] = tickers
    return members


def parse_selected(rows: list[list]) -> pd.Series:
    """Read the selected tickers and their sector (Universe sheet, columns E and F)."""
    sector = {}
    for row in rows[1:]:
        ticker = clean_ticker(row[4]) if len(row) > 5 else None
        if ticker is not None and isinstance(row[5], str) and not row[5].startswith("#"):
            sector[ticker] = row[5]
    return pd.Series(sector, name="sector", dtype=object)
