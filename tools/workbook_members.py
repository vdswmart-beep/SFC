"""Step 1 workbook: the STOXX Europe 600 members at each month-end (one BDS per month)."""
from openpyxl import Workbook
from openpyxl.utils import get_column_letter as col

from src.bloomberg import STEP

N_MONTHS = 289                  # 2001-12-31 to 2025-12-31: 2001-12 gives the first return


def add_readme(book: Workbook, lines: list[str]) -> None:
    """Write the README sheet, one line per row."""
    ws = book.active
    ws.title = "README"
    for line in lines:
        ws.append([line])
    ws.column_dimensions["A"].width = 110


def add_params_dates(book: Workbook) -> None:
    """Write the Params sheet with the first and last month-ends."""
    ws = book.create_sheet("Params")
    ws.append(["Setting", "Value", "Comment"])
    ws.append(["Start (month-end)", "=DATE(2001,12,31)", "Do not change: 289 month columns"])
    ws.append(["End (month-end)", "=DATE(2025,12,31)", "Hold-out 2021-2025 stays hidden in code"])
    for cell in ["B2", "B3"]:
        ws[cell].number_format = "yyyy-mm-dd"


def add_members_formulas(book: Workbook) -> None:
    """Write one BDS of the index members per month-end, STEP columns apart."""
    ws = book.create_sheet("Members")
    for m in range(N_MONTHS):
        c = col(STEP * m + 1)
        ws[f"{c}1"] = f"=EOMONTH(Params!$B$2,{m})"
        ws[f"{c}1"].number_format = "yyyy-mm-dd"
        ws[f"{c}2"] = f'=TEXT({c}1,"yyyymmdd")'
        ws[f"{c}3"] = f'=BDS("SXXP Index","INDX_MWEIGHT_HIST","END_DATE_OVERRIDE",{c}2)'


def add_members_values(book: Workbook, members: dict) -> None:
    """Copy the refreshed members (date -> tickers) as plain values into a Members sheet."""
    ws = book.create_sheet("Members")
    for m, date in enumerate(sorted(members)):
        c = STEP * m + 1
        ws.cell(row=1, column=c, value=date.to_pydatetime()).number_format = "yyyy-mm-dd"
        ws.cell(row=2, column=c, value=f"{date:%Y%m%d}")
        for i, ticker in enumerate(sorted(members[date])):
            ws.cell(row=3 + i, column=c, value=ticker)
