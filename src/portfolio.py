"""Buy and sell process: the LONG and SHORT book at each month-end, with the thesis's rules.

All scored stocks are ranked together; the best go LONG and the worst SHORT, under a cap per
sector, above (LONG) or below (SHORT) their sector's average, with the exclusion rule. Every
line weighs 1 / n_long: the LONGs make +100 %, the SHORTs -n_short / n_long.
Sell process (buffer, Martin 08/12): a LONG held last month stays while its rank is within
buffer x n_long and it still passes the rules; the freed slots go to the best new names.
SHORTs mirror it from the bottom. buffer = 1 is plain re-ranking.
"""
import math

import pandas as pd


def pick(scores: pd.Series, sector: pd.Series, n: int, cap: int,
         allowed: pd.Series) -> list[str]:
    """Take stocks in the order of scores, skipping the not allowed and full sectors."""
    chosen, per_sector = [], {}
    for ticker in scores.index:
        if len(chosen) == n:
            break
        name = sector[ticker]
        if allowed[ticker] and per_sector.get(name, 0) < cap:
            chosen.append(ticker)
            per_sector[name] = per_sector.get(name, 0) + 1
    return chosen


def buffer_order(ranked: pd.Series, held: list[str], limit: int) -> pd.Series:
    """Put first the held stocks ranked within limit, then every stock in rank order."""
    top = list(ranked.index[:limit])
    keep = [ticker for ticker in top if ticker in held]
    rest = [ticker for ticker in ranked.index if ticker not in keep]
    return ranked[keep + rest]


def book_at_date(score: pd.Series, zs: list[pd.Series], sector: pd.Series, n_long: int,
                 n_short: int, share: float, excl: float, min_stocks: int,
                 previous: pd.Series | None = None, buffer: float = 1.0) -> pd.Series:
    """Return the weights of one month-end (0 for every stock not held)."""
    weights = pd.Series(0.0, index=score.index)
    scored = score.dropna()
    if len(scored) < min_stocks:
        return weights
    sector_mean = scored.groupby(sector[scored.index]).transform("mean")
    worst_z = pd.Series(float("inf"), index=scored.index)
    best_z = pd.Series(float("-inf"), index=scored.index)
    for z in zs:
        worst_z = worst_z.combine(z[scored.index], min)
        best_z = best_z.combine(z[scored.index], max)
    long_ok = (scored > sector_mean) & (worst_z >= -excl)
    short_ok = (scored < sector_mean) & (best_z <= excl)
    if previous is None:
        previous = pd.Series(0.0, index=score.index)
    held_long = list(previous.index[previous > 0])
    held_short = list(previous.index[previous < 0])
    longs = pick(buffer_order(scored.sort_values(ascending=False), held_long,
                              math.floor(buffer * n_long)),
                 sector, n_long, max(1, math.floor(share * n_long)), long_ok)
    shorts = pick(buffer_order(scored.sort_values(), held_short, math.floor(buffer * n_short)),
                  sector, n_short, max(1, math.floor(share * n_short)), short_ok)
    weights[longs] = 1 / n_long
    weights[shorts] = -1 / n_long
    return weights


def build_weights(score: pd.DataFrame, zs: list[pd.DataFrame], sector: pd.Series,
                  n_long: int, n_short: int, share: float, excl: float,
                  min_stocks: int, buffer: float = 1.0) -> pd.DataFrame:
    """Return the weights set at every month-end (date x ticker), each from the last book."""
    rows, previous = {}, None
    for date in score.index:
        z_today = [z.loc[date] for z in zs]
        rows[date] = book_at_date(score.loc[date], z_today, sector, n_long, n_short,
                                  share, excl, min_stocks, previous, buffer)
        previous = rows[date]
    return pd.DataFrame(rows).T
