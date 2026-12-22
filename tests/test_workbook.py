"""Tests of the Bloomberg extraction workbook and its macro module (layout, names)."""
from pathlib import Path

from openpyxl import load_workbook

from src.bloomberg import EXTRA_FIELDS, FIELDS
from tools.build_workbook import build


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
    assert book["TA"]["A2"].value == "BS_TOT_ASSET"
    assert book.sheetnames[-1] == "Bench"
    assert book["Bench"]["D1"].value == "=Params!$B$15"


def test_macros_file() -> None:
    """Check that the macro module holds the macros the README sheet names."""
    text = Path("bloomberg/ls_fund_macros.bas").read_text()
    assert text.startswith('Attribute VB_Name = "LsFund"')
    for name in ["FreezeValues", "UpdateUniverse", "FillTR", "FillPB", "FillROE",
                 "FillBench", "AddNewMonths", "UseBicsSectors", "AddFieldSheets",
                 "FillAllFields", *[f"Fill{sheet}" for sheet in EXTRA_FIELDS]]:
        assert f"Public Sub {name}()" in text
    sheets = text.split('FIELD_SHEETS As String = "')[1].split('"')[0]
    assert sheets.split(",") == list(FIELDS)
    for sheet, field in EXTRA_FIELDS.items():
        assert f"{sheet}={field}" in text
    assert '"Currency=EUR"' in text
    assert '"GICS_SECTOR_NAME"' not in text
