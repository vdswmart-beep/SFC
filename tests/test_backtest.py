"""Tests of the backtest and the statistics, with numbers by hand, and the look-ahead test."""
import numpy as np
import pandas as pd
import pytest

from src.backtest import past_beta, pocket_before_hedge, run_backtest
from src.data import monthly_returns
from src.fake import fake_data
from src.metrics import max_drawdown
from src.portfolio import build_weights

DATES = pd.date_range("2020-01-31", periods=2, freq="ME")


def test_pocket_by_hand() -> None:
    """LONG A +1, SHORT B -1 set at t0; at t1 A +10 %, B +2 %, index +5 %.

    Stocks: 0.10 - 0.02 = 0.08; net weight 0, so no index offset; turnover 2 x 10 bps = 0.002;
    borrow 1 x 50 bps / 12 = 0.000417; pocket = 0.08 - 0.002417 = 0.077583.
    """
    weights = pd.DataFrame({"A": [1.0, 1.0], "B": [-1.0, -1.0]}, index=DATES)
    returns = pd.DataFrame({"A": [np.nan, 0.10], "B": [np.nan, 0.02]}, index=DATES)
    bench = pd.Series([np.nan, 0.05], index=DATES)
    table = pocket_before_hedge(weights, returns, bench, 10, 50)
    assert table["before_hedge"].iloc[1] == pytest.approx(0.08 - 0.002 - 0.005 / 12)


def test_net_long_offset_by_hand() -> None:
    """LONG A +1 alone: 0.10 from A minus 1 x 0.05 of index sold = 0.05 (no costs)."""
    weights = pd.DataFrame({"A": [1.0, 1.0]}, index=DATES)
    returns = pd.DataFrame({"A": [np.nan, 0.10]}, index=DATES)
    table = pocket_before_hedge(weights, returns, pd.Series([np.nan, 0.05], index=DATES), 0, 0)
    assert table["before_hedge"].iloc[1] == pytest.approx(0.05)


def test_past_beta_by_hand() -> None:
    """A pocket that moves exactly 2 x the index has a beta of 2 once 3 months are known."""
    bench = pd.Series([0.01, -0.02, 0.03, 0.01])
    betas = past_beta(2 * bench, bench, 36, 3)
    assert np.isnan(betas.iloc[1])
    assert betas.iloc[3] == pytest.approx(2.0)


def test_max_drawdown_by_hand() -> None:
    """Growth 1 -> 1.1 -> 0.55 -> 0.66: the worst fall is 0.55 / 1.1 - 1 = -50 %."""
    assert max_drawdown(pd.Series([0.1, -0.5, 0.2])) == pytest.approx(-0.5)


def information_ratio(score: pd.DataFrame, data: dict, returns: pd.DataFrame) -> float:
    """IR of the pocket of a score, with the model's mechanics (20 LONG, 10 SHORT)."""
    weights = build_weights(score, [], data["sector"], 20, 10, 1.0, 1.0, 50)
    bench = data["bench"]["bench"]
    table = run_backtest(weights, returns, bench / bench.shift(1) - 1, 10, 50, 36, 12)
    pocket = table["pocket"].iloc[13:]
    return pocket.mean() / pocket.std() * np.sqrt(12)


def test_no_lookahead() -> None:
    """A score that knows next month's return must look spectacular; one on the past must not."""
    data = fake_data(200, 150, "2005-01-31", "2012-12-31", ["S1", "S2", "S3"], 0.01, 7)
    returns = monthly_returns(data["tr"])
    members = data["member"] == 1
    future = returns.shift(-1).where(members)
    past = returns.where(members)
    assert information_ratio(future, data, returns) > 10
    assert abs(information_ratio(past, data, returns)) < 2
