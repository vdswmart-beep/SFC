"""Raw signals, one date x ticker table each, higher = more attractive, known at each month-end.

pb_vs_roe (factor D, Martin 08/12): in each sector and month, regress log(P/B) on ROE; a stock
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


def pb_vs_roe(data: dict, lag: int, min_size: int, share: float) -> pd.DataFrame:
    """Minus the in-sector residual of log(P/B) on ROE, accounts lagged, members only."""
    book_to_price = data["book_to_price"].shift(lag)
    roe = data["roe"].shift(lag)
    out = pd.DataFrame(np.nan, index=roe.index, columns=roe.columns)
    for date in roe.index:
        member = data["member"].loc[date] == 1
        bp = book_to_price.loc[date].where(member & (book_to_price.loc[date] > 0))
        out.loc[date] = -sector_residuals(-np.log(bp), roe.loc[date].where(member),
                                          data["sector"], min_size, share)
    return out


def momentum(tr: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """Momentum 12-1: TR(t-1) / TR(t-lookback) - 1 (the last month, a reversal, skipped)."""
    return tr.shift(1) / tr.shift(lookback) - 1


def low_vol(returns: pd.DataFrame, window: int, minimum: int) -> pd.DataFrame:
    """Minus the standard deviation of the last monthly returns (NaN below the minimum)."""
    return -returns.rolling(window, min_periods=minimum).std()


def raw_signals(data: dict, returns: pd.DataFrame, lag: int, min_size: int, share: float,
                lookback: int, window: int, minimum: int) -> dict[str, pd.DataFrame]:
    """Build every raw signal the factor tree may name."""
    return {"pb_vs_roe": pb_vs_roe(data, lag, min_size, share),
            "roe": data["roe"].shift(lag),
            "low_vol": low_vol(returns, window, minimum),
            "momentum": momentum(data["tr"], lookback)}
