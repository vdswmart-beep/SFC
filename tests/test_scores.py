"""Tests of the price signals and the factor tree, with numbers worked out by hand."""
import numpy as np
import pandas as pd
import pytest

from src.scores import factor_tree, mean_of
from src.signals import low_vol, momentum


def test_momentum_by_hand() -> None:
    """TR 100, 110, 121, 90 with a 3-month lookback: at t3, TR(t2) / TR(t0) - 1 = +21 %."""
    tr = pd.DataFrame({"A": [100.0, 110.0, 121.0, 90.0]})
    result = momentum(tr, 3)["A"]
    assert np.isnan(result[2])
    assert result[3] == pytest.approx(0.21)


def test_low_vol_by_hand() -> None:
    """Returns 1 %, 3 %: sd = sqrt(((-1)^2 + 1^2) / 1) % = 1.414 %, so the signal is -1.414 %."""
    returns = pd.DataFrame({"A": [0.01, 0.03]})
    result = low_vol(returns, 2, 2)["A"]
    assert np.isnan(result[0])
    assert result[1] == pytest.approx(-0.01 * np.sqrt(2))


def test_mean_of_ignores_missing() -> None:
    """Mean of (1, NaN) and (3, 4) cell by cell: 2 and 4; (NaN, NaN) stays NaN."""
    a = pd.DataFrame({"A": [1.0, np.nan, np.nan]})
    b = pd.DataFrame({"A": [3.0, 4.0, np.nan]})
    assert mean_of([a, b])["A"].tolist()[:2] == [2.0, 4.0]
    assert np.isnan(mean_of([a, b])["A"][2])


def test_factor_tree_by_hand() -> None:
    """Three stocks, one sector, one date; signals s1 = 1, 2, 3 and s2 = 3, 2, 1.

    Factor F (weight 1) = mean of its two sub-factors' z: (-1 + 1) / 2 = 0 for all three, so
    its spread is 0 and it gets no z (NaN); factor G (weight 0.5) on s1 alone: z = -1, 0, 1,
    then score = 0.5 x z only where every factor is known: NaN here.
    """
    tickers = list("ABC")
    member = pd.DataFrame([[1, 1, 1]], columns=tickers)
    sector = pd.Series(["S"] * 3, index=tickers)
    raw = {"s1": pd.DataFrame([[1.0, 2, 3]], columns=tickers),
           "s2": pd.DataFrame([[3.0, 2, 1]], columns=tickers)}
    tree = {"F": {"weight": 1.0, "subfactors": {"a": ["s1"], "b": ["s2"]}},
            "G": {"weight": 0.5, "subfactors": {"c": ["s1"]}}}
    result = factor_tree(raw, tree, member, sector, 3, 3.0)
    assert result["F"].isna().all().all()
    assert result["G"].iloc[0].tolist() == pytest.approx([-1.0, 0.0, 1.0])
    assert result["score"].isna().all().all()
    tree["F"]["subfactors"] = {"a": ["s1"]}
    score = factor_tree(raw, tree, member, sector, 3, 3.0)["score"].iloc[0]
    assert score.tolist() == pytest.approx([-1.5, 0.0, 1.5])
