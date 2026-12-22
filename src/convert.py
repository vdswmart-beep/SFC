"""Turns the parsed Bloomberg workbook into the data sets of the model, with coverage."""
import pandas as pd

from src.bloomberg import EXTRA_FIELDS, parse_blocks, parse_members, parse_selected


def blocks_to_frame(series: dict[str, pd.Series], dates: pd.DatetimeIndex,
                    tickers: pd.Index) -> pd.DataFrame:
    """Put one series per ticker into a date x ticker table (missing = NaN)."""
    frame = pd.DataFrame(index=dates, columns=tickers, dtype=float)
    for ticker in tickers:
        if ticker in series and len(series[ticker]) > 0:
            frame[ticker] = series[ticker].reindex(dates)
    return frame


def member_frame(members: dict[pd.Timestamp, set[str]], dates: pd.DatetimeIndex,
                 tickers: pd.Index) -> pd.DataFrame:
    """Turn the members of each month-end into a 0/1 date x ticker table."""
    frame = pd.DataFrame(0, index=dates, columns=tickers)
    for date in dates:
        for ticker in members[date]:
            if ticker in frame.columns:
                frame.loc[date, ticker] = 1
    return frame


def extra_fields(sheets: dict[str, list[list]], dates: pd.DatetimeIndex,
                 tickers: pd.Index) -> dict[str, pd.DataFrame]:
    """Turn the extra field sheets present into the model's units (yields as decimals)."""
    out = {}
    raw = {name: blocks_to_frame(parse_blocks(sheets[name]), dates, tickers)
           for name in EXTRA_FIELDS if name in sheets}
    if "PE" in raw:
        out["earnings_yield"] = (1 / raw["PE"]).where(raw["PE"] > 0)
    if "EVEBITDA" in raw:
        out["ebitda_yield"] = (1 / raw["EVEBITDA"]).where(raw["EVEBITDA"] > 0)
    if "DY" in raw:
        out["dividend_yield"] = raw["DY"] / 100
    for name, key in [("NI", "net_income"), ("CFO", "cfo"), ("TA", "total_assets")]:
        if name in raw:
            out[key] = raw[name]
    return out


def assemble(sheets: dict[str, list[list]]) -> dict:
    """Build the data sets of load_data from the values of the refreshed workbook."""
    sector = parse_selected(sheets["Universe"])
    tickers = pd.Index(sector.index)
    members = parse_members(sheets["Members"])
    dates = pd.DatetimeIndex(sorted(members), name="date")
    tr = blocks_to_frame(parse_blocks(sheets["TR"]), dates, tickers)
    pb = blocks_to_frame(parse_blocks(sheets["PB"]), dates, tickers)
    roe = blocks_to_frame(parse_blocks(sheets["ROE"]), dates, tickers) / 100
    bench_blocks = list(parse_blocks(sheets["Bench"]).values())
    bench = pd.DataFrame({"bench": bench_blocks[0], "rf": bench_blocks[1]})
    return {"tr": tr.where(tr > 0), "book_to_price": (1 / pb).where(pb > 0), "roe": roe,
            "member": member_frame(members, dates, tickers), "sector": sector,
            "bench": bench.reindex(dates).rename_axis("date"),
            **extra_fields(sheets, dates, tickers)}


def coverage(data: dict) -> pd.DataFrame:
    """Per year: average selected members, and the share of them with each data set."""
    member = data["member"] == 1
    rows = {}
    for year in sorted(set(member.index.year)):
        in_year = member.index.year == year
        held = member[in_year]
        n_held = held.sum().sum()
        row = {"members (avg)": held.sum(axis=1).mean()}
        for key in [k for k in data if k not in ("member", "sector", "bench")]:
            known = data[key][in_year].notna() & held
            row[f"{key} %"] = 100 * known.sum().sum() / n_held if n_held > 0 else 0.0
        rows[year] = row
    return pd.DataFrame(rows).T.round(1)
