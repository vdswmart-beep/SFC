"""Builds the empty Bloomberg extraction workbook: bloomberg/SXXP_ls_fund.xlsx (no data).

Usage: python tools/build_workbook.py  (from the project folder). The workbook holds the
members' BDS formulas and classic Excel formulas only; the macros of bloomberg/ls_fund_macros.bas
write the BDP and BDH formulas when Martin runs them. The layout is what src/bloomberg.py parses.
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from src.bloomberg import FIELDS, N_SLOTS, STEP, UNIVERSE_ROWS  # noqa: E402
from tools.workbook_text import README  # noqa: E402

N_MONTHS = 289                  # 2001-12-31 to 2025-12-31: 2001-12 gives the first return
LAST = UNIVERSE_ROWS + 1        # last row of the Universe list


def add_params(book: Workbook) -> None:
    """Write the Params sheet: dates, sector dropdowns, counts per sector, slot check."""
    ws = book.create_sheet("Params")
    rows = [["Setting", "Value", "Comment"],
            ["Start (month-end)", "=DATE(2001,12,31)", "First month-end of every series"],
            ["End of first load", "=DATE(2025,12,31)", "Later months: macro AddNewMonths"],
            ["Sectors to extract", "", "Pick 2-3 sectors totalling about 100 names (F:G)"],
            ["Sector 1", "", "Choose from the list"], ["Sector 2", "", "Choose from the list"],
            ["Sector 3", "", "Choose from the list"], [],
            ["Selected tickers", f"=MAX(Universe!C2:C{LAST})", "Names to download"],
            ["Ticker slots", N_SLOTS, "Maximum the TR, PB and ROE sheets hold"],
            ["Check", '=IF(B9>B10,"TOO MANY: pick fewer sectors","OK")', ""], [],
            ["Index (members)", "EURP600N Index", "Its members at each month-end"],
            ["Benchmark", "EURP600N Index", "To confirm: the gross return version if any"],
            ["Risk-free rate", "EUR001M Index", "1-month Euribor, annual %"],
            ["Sector field", "BICS_LEVEL_1_SECTOR_NAME", "BICS: also covers delisted names"],
            ["Tickers in Universe", f"=COUNTA(Universe!A2:A{LAST})", ""],
            ["Tickers without a sector", f'=COUNTIF(Universe!B2:B{LAST},"#N/A*")', ""],
            ["Sector not in the list F2:F12 (must be 0)", "=B17-B18-SUM(G2:G12)", ""]]
    for row in rows:
        ws.append(row)
    ws["F1"], ws["G1"] = "BICS sector", "Names ever in the index"
    for i, sector in enumerate(config.SECTORS, start=2):
        ws[f"F{i}"], ws[f"G{i}"] = sector, f"=COUNTIF(Universe!$B$2:$B${LAST},F{i})"
    rule = DataValidation(type="list", formula1=f"=$F$2:$F${len(config.SECTORS) + 1}")
    ws.add_data_validation(rule)
    rule.add("B5:B7")
    for cell in ["B2", "B3"]:
        ws[cell].number_format = "yyyy-mm-dd"


def add_members(book: Workbook) -> None:
    """Write one BDS of the index members per month-end, STEP columns apart."""
    ws = book.create_sheet("Members")
    for m in range(N_MONTHS):
        c = col(STEP * m + 1)
        ws[f"{c}1"] = f"=EOMONTH(Params!$B$2,{m})"
        ws[f"{c}1"].number_format = "yyyy-mm-dd"
        ws[f"{c}2"] = f"=YEAR({c}1)*10000+MONTH({c}1)*100+DAY({c}1)"
        ws[f"{c}3"] = f'=BDS(Params!$B$13,"INDX_MWEIGHT_HIST","END_DATE_OVERRIDE="&{c}2)'


def add_universe(book: Workbook) -> None:
    """Write the selection formulas: number the tickers of the chosen sectors, list them."""
    ws = book.create_sheet("Universe")
    ws.append(["Ticker (ever a member)", "Sector", "Selection no.", "",
               "Selected ticker", "Sector"])
    for r in range(2, LAST + 1):
        chosen = f"AND(B{r}<>\"\",ISNUMBER(MATCH(B{r},Params!$B$5:$B$7,0)))"
        ws[f"C{r}"] = f'=IF({chosen},MAX(C$1:C{r - 1})+1,"")'
    for k in range(1, N_SLOTS + 1):
        r = k + 1
        ws[f"E{r}"] = f'=IFERROR(INDEX($A$2:$A${LAST},MATCH({k},$C$2:$C${LAST},0)),"")'
        ws[f"F{r}"] = f'=IF(E{r}="","",INDEX($B$2:$B${LAST},MATCH(E{r},$A$2:$A${LAST},0)))'


def add_field(book: Workbook, name: str, field: str) -> None:
    """Write the ticker slot headers (row 1) and the field name (row 2) of a data sheet."""
    ws = book.create_sheet(name)
    for k in range(N_SLOTS):
        c = col(STEP * k + 1)
        ws[f"{c}1"] = f'=IF(Universe!E{k + 2}="","",Universe!E{k + 2}&" Equity")'
        ws[f"{c}2"] = field


def add_bench(book: Workbook) -> None:
    """Write the benchmark and 1-month rate tickers (the macro FillBench loads them)."""
    ws = book.create_sheet("Bench")
    for c, row in [("A", 14), ("D", 15)]:
        ws[f"{c}1"], ws[f"{c}2"] = f"=Params!$B${row}", "PX_LAST"


def build(path: Path) -> None:
    """Build every sheet of the workbook and save it."""
    book = Workbook()
    book.active.title = "README"
    for line in README:
        book["README"].append([line])
    book["README"].column_dimensions["A"].width = 110
    add_params(book)
    add_members(book)
    add_universe(book)
    for name, field in FIELDS.items():
        add_field(book, name, field)
    add_bench(book)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


if __name__ == "__main__":
    build(Path("bloomberg/SXXP_ls_fund.xlsx"))
