"""Tests of the Bloomberg workbook: its layout, the parsing and the conversion by hand."""
from pathlib import Path

import numpy as np
import pytest
from openpyxl import Workbook, load_workbook

from bloomberg_to_csv import main
from src.bloomberg import clean_ticker, parse_members
from src.convert import assemble, coverage
from src.data import load_data
from tests.bbg_sample import sample_sheets
from tools.build_workbook import build_data, build_members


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


def test_members_workbook_layout(tmp_path: Path) -> None:
    """Check the step 1 formulas: one BDS of the members per month-end, 3 columns apart."""
    path = tmp_path / "members.xlsx"
    build_members(path)
    ws = load_workbook(path)["Members"]
    assert "INDX_MWEIGHT_HIST" in ws["A3"].value
    assert ws["D1"].value == "=EOMONTH(Params!$B$2,1)"
    assert ws.max_column == 3 * 288 + 1


def test_data_workbook_layout(tmp_path: Path) -> None:
    """Check the step 2 workbook: union of members, members as values, BDH formulas."""
    path = tmp_path / "data.xlsx"
    build_data(parse_members(sample_sheets()["Members"]), path)
    book = load_workbook(path)
    universe = [book["Universe"][f"A{r}"].value for r in range(2, 5)]
    assert universe == ["AAA NA", "BBB GY", "CCC FP"]
    assert book["Members"]["D4"].value == "CCC FP"
    assert "TOT_RETURN_INDEX_GROSS_DVDS" in book["TR"]["A3"].value
    assert "Curr=EUR" in book["TR"]["A3"].value
    assert "Curr=EUR" not in book["PB"]["A3"].value
    assert "Universe!E201" in book["ROE"].cell(row=1, column=3 * 199 + 1).value
    assert book["Bench"]["A1"].value == "SXXGR Index"
