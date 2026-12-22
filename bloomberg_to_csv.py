"""Converter: refreshed Bloomberg workbook -> the CSV files of the model, plus a coverage report.

Usage: python bloomberg_to_csv.py data/bloomberg/SXXP_data.xlsx
The CSV files are written next to the workbook (data/ is git-ignored: the data are licensed).
"""
import sys
from pathlib import Path

from openpyxl import load_workbook

from src.bloomberg import FIELDS
from src.convert import assemble, coverage
from src.export import write_data

SHEETS = ["Universe", "Members", *FIELDS, "Bench"]


def read_sheets(path: Path, names: list[str]) -> dict[str, list[list]]:
    """Read the saved values of the sheets present of a workbook as lists of rows."""
    book = load_workbook(path, data_only=True, read_only=True)
    sheets = {}
    for name in [n for n in names if n in book.sheetnames]:
        sheets[name] = [list(row) for row in book[name].iter_rows(values_only=True)]
    book.close()
    return sheets


def main(path: Path) -> None:
    """Convert the workbook, write the CSV files and print the checks."""
    data = assemble(read_sheets(path, SHEETS))
    write_data(data, path.parent)
    tr = data["tr"]
    print(f"Months: {len(tr)} ({tr.index[0]:%Y-%m} to {tr.index[-1]:%Y-%m})")
    print(f"Selected tickers: {tr.shape[1]}")
    print(f"Tickers without any TR: {list(tr.columns[tr.isna().all()])}")
    print(f"Months without benchmark: {int(data['bench']['bench'].isna().sum())}")
    print("Selected members per sector, last month:")
    last = data["member"].iloc[-1] == 1
    print(data["sector"][last].value_counts().to_string())
    print("Coverage by year (% of selected member-months with data):")
    print(coverage(data).to_string())
    print(f"CSV files written to {path.parent}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
