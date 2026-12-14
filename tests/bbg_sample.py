"""A tiny refreshed workbook, as Bloomberg would fill it, with numbers to check by hand."""
from datetime import datetime

JAN, FEB = datetime(2005, 1, 31), datetime(2005, 2, 28)


def sample_sheets() -> dict[str, list[list]]:
    """Return the values of the six sheets: AAA and BBB selected (Energy), CCC not."""
    members = [[JAN, None, None, FEB, None, None],
               ["20050131", None, None, "20050228", None, None],
               ["AAA NA", 0.5, None, "AAA NA", 0.5, None],
               ["BBB GY", 0.3, None, "CCC FP", 0.2, None]]
    universe = [["Ticker", "Sector", None, None, "Selected", "Sector"],
                ["AAA NA", "Energy", None, None, "AAA NA", "Energy"],
                ["BBB GY", "Energy", None, None, "BBB GY", "Energy"],
                ["CCC FP", "Utilities", None, None, "#N/A", "#N/A"]]
    head = ["AAA NA Equity", None, None, "BBB GY Equity", None, None]
    tr = [head, ["TR"] * 6, [JAN, 100.0, None, datetime(2005, 1, 28), 50.0, None],
          [FEB, 110.0, None, "#N/A N/A", None, None]]
    pb = [head, ["PB"] * 6, [JAN, 2.0, None, JAN, -1.0, None]]
    roe = [head, ["ROE"] * 6, [JAN, 12.0, None, JAN, 8.0, None],
           [FEB, 12.0, None, FEB, 8.0, None]]
    bench = [["SXXGR Index", None, None, "EUR001M Index", None, None], ["PX_LAST"] * 6,
             [JAN, 300.0, None, JAN, 2.1, None], [FEB, 303.0, None, FEB, 2.2, None]]
    return {"Members": members, "Universe": universe, "TR": tr, "PB": pb, "ROE": roe,
            "Bench": bench}
