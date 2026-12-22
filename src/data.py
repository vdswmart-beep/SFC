"""Reads the CSV files written by the Bloomberg converter: the model's only contact with data.

Files (first column = month-end date, then one column per ticker, unless stated):
tr_index.csv (gross total return index), book_to_price.csv, roe.csv (decimal),
member.csv (1 if in the STOXX Europe 600 that month-end), sector.csv (ticker, sector),
bench.csv (date, bench, rf: benchmark level and 1-month rate in annual %).
Optional (read when present): earnings_yield.csv, ebitda_yield.csv, dividend_yield.csv
(decimals), net_income.csv, cash_from_operations.csv, total_assets.csv (local currency).
"""
from pathlib import Path

import pandas as pd

WIDE_FILES = {"tr": "tr_index.csv", "book_to_price": "book_to_price.csv",
              "roe": "roe.csv", "member": "member.csv"}
OPTIONAL_FILES = {"earnings_yield": "earnings_yield.csv", "ebitda_yield": "ebitda_yield.csv",
                  "dividend_yield": "dividend_yield.csv", "net_income": "net_income.csv",
                  "cfo": "cash_from_operations.csv", "total_assets": "total_assets.csv"}


def read_wide(path: Path) -> pd.DataFrame:
    """Read a date x ticker file and snap its dates to calendar month-ends."""
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    frame.index = frame.index + pd.offsets.MonthEnd(0)
    return frame.sort_index()


def load_data(folder: str | Path) -> dict:
    """Load the data sets of a folder, aligned on the same dates and tickers."""
    folder = Path(folder)
    data = {key: read_wide(folder / name) for key, name in WIDE_FILES.items()}
    sector = pd.read_csv(folder / "sector.csv", index_col="ticker")["sector"]
    bench = read_wide(folder / "bench.csv")
    tickers = data["tr"].columns
    dates = data["tr"].index
    for key, name in OPTIONAL_FILES.items():
        if (folder / name).exists():
            data[key] = read_wide(folder / name)
    for key in [k for k in data if k in WIDE_FILES or k in OPTIONAL_FILES]:
        data[key] = data[key].reindex(index=dates, columns=tickers)
    data["tr"] = data["tr"].where(data["tr"] > 0)
    data["member"] = data["member"].fillna(0).astype(int)
    data["sector"] = sector.reindex(tickers)
    data["bench"] = bench.reindex(dates)
    return data


def monthly_returns(tr: pd.DataFrame) -> pd.DataFrame:
    """Turn a total return index into monthly returns: r(t) = TR(t) / TR(t-1) - 1."""
    return tr / tr.shift(1) - 1
