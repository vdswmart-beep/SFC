"""Signals of the buy process: valuation (P/B against ROE) and quality (ROE), as sector z-scores.

Valuation (factor D, Martin 08/12): in each sector and month, regress log(P/B) on ROE; a stock
below its sector's line is cheap for its ROE, so the signal is minus the residual.
"""
import numpy as np
import pandas as pd


def winsorize(x: pd.Series, share: float) -> pd.Series:
    """Clip a series at its share and 1 - share quantiles (extreme values pulled in)."""
    return x.clip(x.quantile(share), x.quantile(1 - share))


def sector_residuals(log_pb: pd.Series, roe: pd.Series, sector: pd.Series,
                     min_size: int, share: float) -> pd.Series:
    """Residual of log(P/B) on ROE inside each sector at one date; NaN in small sectors."""
    out = pd.Series(np.nan, index=log_pb.index)
    known = log_pb.notna() & roe.notna() & sector.notna()
    for name in sector[known].unique():
        in_sector = known & (sector == name)
        if in_sector.sum() < min_size:
            continue
        y = winsorize(log_pb[in_sector], share)
        x = winsorize(roe[in_sector], share)
        if x.std() == 0:
            continue
        slope, intercept = np.polyfit(x, y, 1)
        out[in_sector] = y - (intercept + slope * x)
    return out


def sector_zscores(values: pd.Series, sector: pd.Series, min_size: int,
                   cap: float) -> pd.Series:
    """Z-score of each value inside its sector, capped at +/- cap; NaN in small sectors."""
    out = pd.Series(np.nan, index=values.index)
    known = values.notna() & sector.notna()
    for name in sector[known].unique():
        in_sector = known & (sector == name)
        group = values[in_sector]
        if len(group) < min_size or group.std() == 0:
            continue
        out[in_sector] = ((group - group.mean()) / group.std()).clip(-cap, cap)
    return out


def compute_scores(data: dict, lag: int, min_size: int, share: float, cap: float,
                   w_value: float, w_quality: float) -> dict[str, pd.DataFrame]:
    """Build the value and quality z-scores and the score of every member at every date."""
    book_to_price = data["book_to_price"].shift(lag)
    roe = data["roe"].shift(lag)
    z_value = pd.DataFrame(np.nan, index=roe.index, columns=roe.columns)
    z_quality = z_value.copy()
    for date in roe.index:
        member = data["member"].loc[date] == 1
        bp = book_to_price.loc[date].where(member & (book_to_price.loc[date] > 0))
        r = roe.loc[date].where(member)
        value = -sector_residuals(-np.log(bp), r, data["sector"], min_size, share)
        z_value.loc[date] = sector_zscores(value, data["sector"], min_size, cap)
        z_quality.loc[date] = sector_zscores(r.where(value.notna()), data["sector"],
                                             min_size, cap)
    score = w_value * z_value + w_quality * z_quality
    return {"value": z_value, "quality": z_quality, "score": score}
