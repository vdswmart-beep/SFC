"""Summary statistics of the fund against its index (monthly returns, annualized x 12)."""
import numpy as np
import pandas as pd


def max_drawdown(returns: pd.Series) -> float:
    """Largest fall of the growth of 1 from a past peak (the start counts as a peak)."""
    growth = pd.concat([pd.Series([1.0]), (1 + returns).cumprod()], ignore_index=True)
    return float((growth / growth.cummax() - 1).min())


def sharpe(returns: pd.Series, rf: pd.Series) -> float:
    """Annualized Sharpe ratio: mean excess return / its standard deviation x sqrt(12)."""
    excess = returns - rf
    return float(excess.mean() / excess.std() * np.sqrt(12))


def summary(table: pd.DataFrame, rf: pd.Series) -> dict:
    """Active return, tracking error, IR, t-stat, drawdown, beta, turnover and Sharpe ratios."""
    active = table["pocket"]
    n = len(active)
    beta = active.cov(table["index"]) / table["index"].var()
    return {"months": n,
            "first month": f"{active.index[0]:%Y-%m}",
            "last month": f"{active.index[-1]:%Y-%m}",
            "active return %/yr": 100 * active.mean() * 12,
            "tracking error %/yr": 100 * active.std() * np.sqrt(12),
            "information ratio": active.mean() / active.std() * np.sqrt(12),
            "t-stat": active.mean() / active.std() * np.sqrt(n),
            "max drawdown of active %": 100 * max_drawdown(active),
            "active beta": beta,
            "turnover x/yr": table["turnover"].mean() * 12,
            "costs %/yr": 100 * table["costs"].mean() * 12,
            "Sharpe fund": sharpe(table["total"], rf),
            "Sharpe index": sharpe(table["index"], rf)}
