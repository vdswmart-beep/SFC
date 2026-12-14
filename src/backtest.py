"""Backtest of the equitized fund: the index plus a beta-hedged long/short pocket, net of costs.

Time convention: weights set at the end of month t earn the return from t to t+1; the costs and
the hedge decided at t are charged in month t+1. A missing stock return counts as 0.
"""
import numpy as np
import pandas as pd


def pocket_before_hedge(weights: pd.DataFrame, returns: pd.DataFrame, bench: pd.Series,
                        tc_bps: float, borrow_bps_yr: float) -> pd.DataFrame:
    """Monthly pocket return net of costs: stocks held minus the index sold for the net weight."""
    held = weights.shift(1).fillna(0.0)
    stocks = (held * returns.fillna(0.0)).sum(axis=1)
    net = held.sum(axis=1)
    turnover = (weights - weights.shift(1).fillna(0.0)).abs().sum(axis=1).shift(1).fillna(0.0)
    short = -held.clip(upper=0.0).sum(axis=1)
    costs = turnover * tc_bps / 1e4 + short * borrow_bps_yr / 1e4 / 12
    return pd.DataFrame({"stocks": stocks, "net_weight": net, "index_offset": -net * bench,
                         "turnover": turnover, "costs": costs,
                         "before_hedge": stocks - net * bench - costs})


def past_beta(pocket: pd.Series, bench: pd.Series, window: int, minimum: int) -> pd.Series:
    """Beta of the pocket on the index over its past months, known at each month-end."""
    betas = pd.Series(np.nan, index=pocket.index)
    invested = pocket != 0
    for i in range(len(pocket)):
        start = max(0, i + 1 - window)
        mask = invested.iloc[start:i + 1]
        y, x = pocket.iloc[start:i + 1][mask], bench.iloc[start:i + 1][mask]
        if len(y) >= minimum and x.var() > 0:
            betas.iloc[i] = y.cov(x) / x.var()
    return betas


def run_backtest(weights: pd.DataFrame, returns: pd.DataFrame, bench: pd.Series,
                 tc_bps: float, borrow_bps_yr: float, window: int,
                 minimum: int) -> pd.DataFrame:
    """Return the monthly pocket (hedged), the index and the total fund = index + pocket."""
    table = pocket_before_hedge(weights, returns, bench, tc_bps, borrow_bps_yr)
    beta = past_beta(table["before_hedge"], bench, window, minimum)
    table["hedge_beta"] = beta.shift(1).fillna(0.0)
    table["pocket"] = table["before_hedge"] - table["hedge_beta"] * bench
    table["index"] = bench
    table["total"] = bench + table["pocket"]
    return table
