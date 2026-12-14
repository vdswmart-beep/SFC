"""Builds the two Bloomberg extraction workbooks (formulas only, no data).

Step 1: python tools/build_workbook.py
        -> bloomberg/SXXP_members.xlsx (members at each month-end)
Step 2: python tools/build_workbook.py data/bloomberg/SXXP_members.xlsx
        -> data/bloomberg/SXXP_data.xlsx (every ticker ever a member, sectors, prices, accounts)
Only classic Excel formulas besides BDS, BDP and BDH. The layout is what src/bloomberg.py parses.
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from bloomberg_to_csv import read_sheets  # noqa: E402
from src.bloomberg import FIELDS, N_SLOTS, STEP, parse_members  # noqa: E402
from tools.workbook_members import (add_members_formulas, add_members_values,  # noqa: E402
                                    add_params_dates, add_readme)
from tools.workbook_text import README_DATA, README_MEMBERS  # noqa: E402

DATES = "Params!$B$2,Params!$B$3"


def add_sector_choice(book: Workbook, last: int) -> None:
    """Add to Params the sector dropdowns, the counts per sector and the slot check."""
    ws = book["Params"]
    ws.append(["Sectors to extract", "", "Pick 2-3 sectors totalling about 100 names (F:G)"])
    for i in range(3):
        ws.append([f"Sector {i + 1}", "", "Choose from the list"])
    ws.append([])
    ws.append(["Selected tickers", f"=MAX(Universe!C2:C{last})", "Names to download"])
    ws.append(["Ticker slots", N_SLOTS, "Maximum the TR, PB and ROE sheets hold"])
    ws.append(["Check", '=IF(B9>B10,"TOO MANY: pick fewer sectors","OK")', ""])
    ws["F1"], ws["G1"] = "GICS sector", "Names ever in the index (2001-2025)"
    for i, sector in enumerate(config.SECTORS, start=2):
        ws[f"F{i}"], ws[f"G{i}"] = sector, f"=COUNTIF(Universe!$B$2:$B${last},F{i})"
    rule = DataValidation(type="list", formula1=f"=$F$2:$F${len(config.SECTORS) + 1}")
    ws.add_data_validation(rule)
    rule.add("B5:B7")


def add_universe(book: Workbook, tickers: list[str]) -> int:
    """Write the tickers ever a member, their sector, and the selected ones; return last row."""
    ws = book.create_sheet("Universe")
    ws.append(["Ticker (ever a member)", "GICS sector", "Selection no.", "",
               "Selected ticker", "Sector"])
    last = len(tickers) + 1
    for r, ticker in enumerate(tickers, start=2):
        ws[f"A{r}"] = ticker
        ws[f"B{r}"] = f'=BDP(A{r}&" Equity","GICS_SECTOR_NAME")'
        ws[f"C{r}"] = f'=IF(ISNUMBER(MATCH(B{r},Params!$B$5:$B$7,0)),MAX(C$1:C{r - 1})+1,"")'
    for k in range(1, N_SLOTS + 1):
        r = k + 1
        ws[f"E{r}"] = f'=IFERROR(INDEX($A$2:$A${last},MATCH({k},$C$2:$C${last},0)),"")'
        ws[f"F{r}"] = f'=IF(E{r}="","",INDEX($B$2:$B${last},MATCH(E{r},$A$2:$A${last},0)))'
    return last


def add_field(book: Workbook, name: str, field: str) -> None:
    """Write one monthly BDH per selected ticker slot for one Bloomberg field."""
    ws = book.create_sheet(name)
    extra = ',"Curr=EUR"' if name == "TR" else ""
    for k in range(N_SLOTS):
        c = col(STEP * k + 1)
        ws[f"{c}1"] = f'=IF(Universe!E{k + 2}="","",Universe!E{k + 2}&" Equity")'
        ws[f"{c}2"] = field
        ws[f"{c}3"] = f'=BDH({c}1,"{field}",{DATES},"Per=M","Days=A","Fill=P"{extra})'


def add_bench(book: Workbook) -> None:
    """Write the benchmark (gross return index) and the 1-month rate, monthly."""
    ws = book.create_sheet("Bench")
    for c, ticker in [("A", "SXXGR Index"), ("D", "EUR001M Index")]:
        ws[f"{c}1"], ws[f"{c}2"] = ticker, "PX_LAST"
        ws[f"{c}3"] = f'=BDH({c}1,"PX_LAST",{DATES},"Per=M","Days=A","Fill=P")'


def build_members(path: Path) -> None:
    """Build and save the step 1 workbook (members only)."""
    book = Workbook()
    add_readme(book, README_MEMBERS)
    add_params_dates(book)
    add_members_formulas(book)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def build_data(members: dict, path: Path) -> None:
    """Build and save the step 2 workbook from the refreshed members (date -> tickers)."""
    tickers = sorted(set().union(*members.values()))
    book = Workbook()
    add_readme(book, README_DATA)
    add_params_dates(book)
    add_sector_choice(book, add_universe(book, tickers))
    add_members_values(book, members)
    for name, field in FIELDS.items():
        add_field(book, name, field)
    add_bench(book)
    book.save(path)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        build_members(Path("bloomberg/SXXP_members.xlsx"))
    else:
        source = Path(sys.argv[1])
        build_data(parse_members(read_sheets(source, ["Members"])["Members"]),
                   source.parent / "SXXP_data.xlsx")
