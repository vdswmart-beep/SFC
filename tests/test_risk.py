"""Tests of the risk report with numbers worked out by hand."""
import pandas as pd
import pytest

from src.risk import exposures, risk_snapshot, sector_nets, var_cvar


def book() -> tuple[pd.Series, pd.Series]:
    """LONG A, B, C at 1/3 (sectors X, X, Y), SHORT D at -1/3 (sector Y)."""
    weights = pd.Series([1 / 3, 1 / 3, 1 / 3, -1 / 3], index=list("ABCD"),
                        name=pd.Timestamp("2020-12-31"))
    return weights, pd.Series(["X", "X", "Y", "Y"], index=list("ABCD"))


def test_exposures_by_hand() -> None:
    """3 LONGs, 1 SHORT: long 1, short -1/3, gross 4/3, net 2/3."""
    row = exposures(book()[0].to_frame().T).iloc[0]
    assert (row["n_long"], row["n_short"]) == (3, 1)
    assert row["gross"] == pytest.approx(4 / 3)
    assert row["net"] == pytest.approx(2 / 3)


def test_sector_nets_by_hand() -> None:
    """Sector X: 1/3 + 1/3 = 2/3; sector Y: 1/3 - 1/3 = 0."""
    weights, sector = book()
    nets = sector_nets(weights.to_frame().T, sector).iloc[0]
    assert nets["X"] == pytest.approx(2 / 3)
    assert nets["Y"] == pytest.approx(0.0)


def test_var_cvar_by_hand() -> None:
    """Returns -5, -3, -1, 1, ..., 13 % (10 months), level 80 %: VaR from the 20 % quantile.

    numpy's linear quantile: position 0.2 x 9 = 1.8, between -3 and -1: -3 + 0.8 x 2 = -1.4 %;
    so VaR = 1.4 % and the tail (returns <= -1.4 %) is -5 and -3: CVaR = 4 %.
    """
    returns = pd.Series([-0.05, -0.03, -0.01, 0.01, 0.03, 0.05, 0.07, 0.09, 0.11, 0.13])
    var, cvar = var_cvar(returns, 0.80)
    assert var == pytest.approx(0.014)
    assert cvar == pytest.approx(0.04)


def test_snapshot_by_hand() -> None:
    """Gross 133.33 %, net 66.67 %, largest sector net X at 66.67 %, worst month -5 %."""
    weights, sector = book()
    pocket = pd.Series([-0.05, 0.02, 0.01])
    snap = risk_snapshot(weights, sector, pocket, 0.1, 0.95)
    assert snap["gross %"] == pytest.approx(400 / 3)
    assert snap["largest sector net %"] == pytest.approx(200 / 3)
    assert snap["sector of largest net"] == "X"
    assert snap["worst month %"] == pytest.approx(-5.0)
    assert snap["book date"] == "2020-12"
