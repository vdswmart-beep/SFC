"""Tests of the Bloomberg workbook: its layout, the parsing and the conversion by hand."""
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

from bloomberg_to_csv import main
from src.bloomberg import as_month_end, clean_ticker
from src.convert import assemble, coverage
from src.data import load_data
from tests.bbg_sample import sample_sheets
from tools.build_workbook import build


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


def test_serial_dates_by_hand() -> None:
    """Check that a frozen date read as the Excel serial 38383 is 2005-01-31."""
    assert as_month_end(38383) == pd.Timestamp("2005-01-31")
    assert as_month_end(datetime(2005, 1, 28)) == pd.Timestamp("2005-01-31")
    assert as_month_end("Date") is None
    sheets = sample_sheets()
    sheets["TR"][2][0] = 38383.0
    assert assemble(sheets)["tr"].loc["2005-01-31", "AAA NA"] == 100.0


def test_workbook_layout(tmp_path: Path) -> None:
    """Check the formulas where the macros and the converter expect them."""
    path = tmp_path / "template.xlsx"
    build(path)
    book = load_workbook(path)
    assert book["Params"]["B13"].value == "EURP600N Index"
    assert book["Params"]["B16"].value == "BICS_LEVEL_1_SECTOR_NAME"
    assert book["Params"]["F2"].value == "Communications"
    members = book["Members"]
    assert members["A3"].value == '=BDS(Params!$B$13,"INDX_MWEIGHT_HIST","END_DATE_OVERRIDE="&A2)'
    assert members["D1"].value == "=EOMONTH(Params!$B$2,1)"
    assert members.max_column == 3 * 288 + 1
    assert "Universe!E201" in book["ROE"].cell(row=1, column=3 * 199 + 1).value
    assert book["TR"]["B3"].value is None
    assert book["Bench"]["D1"].value == "=Params!$B$15"


def test_macros_file() -> None:
    """Check that the macro module holds the macros the README sheet names."""
    text = Path("bloomberg/ls_fund_macros.bas").read_text()
    assert text.startswith('Attribute VB_Name = "LsFund"')
    for name in ["FreezeValues", "UpdateUniverse", "FillTR", "FillPB", "FillROE",
                 "FillBench", "AddNewMonths", "UseBicsSectors"]:
        assert f"Public Sub {name}()" in text
    assert '"Currency=EUR"' in text
    assert '"GICS_SECTOR_NAME"' not in text
