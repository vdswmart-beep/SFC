"""Tests of the Bloomberg workbook: its layout, the parsing and the conversion by hand."""
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook

from bloomberg_to_csv import main
from src.bloomberg import as_month_end, clean_ticker
from src.convert import assemble, coverage
from src.data import load_data
from tests.bbg_sample import JAN, sample_sheets


def test_clean_ticker() -> None:
    """Check that ' Equity' is dropped and blanks and errors give None."""
    assert clean_ticker("NESN SE Equity") == "NESN SE"
    assert clean_ticker("NESN SE") == "NESN SE"
    for bad in [None, "", " Equity", "#N/A N/A", 3.5]:
        assert clean_ticker(bad) is None


def test_assemble_by_hand() -> None:
    """Check members, B/P = 1 / P/B, ROE / 100, date snapping and skipped errors."""
    data = assemble(sample_sheets())
    assert list(data["tr"].columns) == ["AAA NA", "BBB GY"]
    assert list(data["member"]["BBB GY"]) == [1, 0]
    assert data["tr"].loc["2005-01-31", "BBB GY"] == 50.0
    assert np.isnan(data["tr"].loc["2005-02-28", "BBB GY"])
    assert data["book_to_price"].loc["2005-01-31", "AAA NA"] == pytest.approx(0.5)
    assert np.isnan(data["book_to_price"].loc["2005-01-31", "BBB GY"])
    assert data["roe"].loc["2005-02-28", "AAA NA"] == pytest.approx(0.12)
    assert data["bench"].loc["2005-02-28", "rf"] == pytest.approx(2.2)


def test_extra_fields_by_hand() -> None:
    """Check E/P = 1 / P/E (P/E <= 0 dropped), dividend yield 2.5 % -> 0.025, raw net income."""
    sheets = sample_sheets()
    head = sheets["PB"][0]
    sheets["PE"] = [head, ["PE"] * 6, [JAN, 20.0, None, JAN, -5.0, None]]
    sheets["DY"] = [head, ["DY"] * 6, [JAN, 2.5, None, JAN, 0.0, None]]
    sheets["NI"] = [head, ["NI"] * 6, [JAN, 150.0, None, JAN, -40.0, None]]
    data = assemble(sheets)
    assert data["earnings_yield"].loc["2005-01-31", "AAA NA"] == pytest.approx(0.05)
    assert np.isnan(data["earnings_yield"].loc["2005-01-31", "BBB GY"])
    assert data["dividend_yield"].loc["2005-01-31", "AAA NA"] == pytest.approx(0.025)
    assert data["net_income"].loc["2005-01-31", "BBB GY"] == -40.0
    assert "ebitda_yield" not in data
    assert "earnings_yield" not in assemble(sample_sheets())


def test_coverage_by_hand() -> None:
    """Check 2005: 3 member-months (avg 1.5); TR known 3/3; B/P known 1/3 (P/B < 0 dropped)."""
    row = coverage(assemble(sample_sheets())).loc[2005]
    assert row["members (avg)"] == 1.5
    assert row["tr %"] == 100.0
    assert row["book_to_price %"] == 33.3


def test_converter_end_to_end(tmp_path: Path) -> None:
    """Check that a saved workbook goes through bloomberg_to_csv into load_data."""
    book = Workbook()
    book.remove(book.active)
    for name, rows in sample_sheets().items():
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    path = tmp_path / "sample.xlsx"
    book.save(path)
    main(path)
    data = load_data(tmp_path)
    assert data["tr"].loc["2005-02-28", "AAA NA"] == 110.0
    assert data["sector"]["BBB GY"] == "Energy"
    assert "earnings_yield" not in data


def test_serial_dates_by_hand() -> None:
    """Check that a frozen date read as the Excel serial 38383 is 2005-01-31."""
    assert as_month_end(38383) == pd.Timestamp("2005-01-31")
    assert as_month_end(datetime(2005, 1, 28)) == pd.Timestamp("2005-01-31")
    assert as_month_end("Date") is None
    sheets = sample_sheets()
    sheets["TR"][2][0] = 38383.0
    assert assemble(sheets)["tr"].loc["2005-01-31", "AAA NA"] == 100.0
