"""Risk report (M3, core): exposures, sector nets, pocket beta and historical VaR / CVaR.

Weights are those of the book (LONG > 0, SHORT < 0, the LONGs summing to +100 %). VaR and CVaR
are historical, on the monthly returns of the pocket, as positive losses.
"""
import pandas as pd


def exposures(weights: pd.DataFrame) -> pd.DataFrame:
    """Per month-end: number of LONGs and SHORTs, long, short, gross and net weight."""
    long = weights.clip(lower=0.0).sum(axis=1)
    short = weights.clip(upper=0.0).sum(axis=1)
    return pd.DataFrame({"n_long": (weights > 0).sum(axis=1),
                         "n_short": (weights < 0).sum(axis=1),
                         "long": long, "short": short,
                         "gross": long - short, "net": long + short})


def sector_nets(weights: pd.DataFrame, sector: pd.Series) -> pd.DataFrame:
    """Per month-end: the net weight (LONGs + SHORTs) of each sector."""
    nets = {}
    for name in sorted(sector.dropna().unique()):
        in_sector = sector.index[sector == name]
        nets[name] = weights[in_sector].sum(axis=1)
    return pd.DataFrame(nets, index=weights.index)


def var_cvar(returns: pd.Series, level: float) -> tuple[float, float]:
    """Historical VaR and CVaR at a level: the loss not exceeded, and the mean loss beyond."""
    cut = returns.quantile(1 - level)
    tail = returns[returns <= cut]
    return -float(cut), -float(tail.mean())


def risk_snapshot(weights: pd.Series, sector: pd.Series, pocket: pd.Series, beta: float,
                  level: float) -> dict:
    """Risk of one book with the pocket's past returns: the figures of the risk report."""
    expo = exposures(weights.to_frame().T).iloc[0]
    nets = sector_nets(weights.to_frame().T, sector).iloc[0]
    var, cvar = var_cvar(pocket, level) if len(pocket) > 1 else (float("nan"),) * 2
    return {"book date": f"{weights.name:%Y-%m}",
            "LONGs": int(expo["n_long"]), "SHORTs": int(expo["n_short"]),
            "gross %": 100 * expo["gross"], "net %": 100 * expo["net"],
            "largest sector net %": 100 * nets.abs().max() if len(nets) else 0.0,
            "sector of largest net": nets.abs().idxmax() if len(nets) else "",
            "pocket beta before hedge (past)": beta,
            f"VaR {level:.0%} monthly %": 100 * var,
            f"CVaR {level:.0%} monthly %": 100 * cvar,
            "worst month %": 100 * float(pocket.min()) if len(pocket) else float("nan"),
            "months of returns": len(pocket)}
