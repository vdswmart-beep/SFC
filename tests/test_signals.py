"""Tests of the signals and the selection rules, with numbers worked out by hand."""
import numpy as np
import pandas as pd
import pytest

from src.portfolio import book_at_date
from src.scores import sector_zscores
from src.signals import sector_residuals, winsorize


def test_winsorize_by_hand() -> None:
    """Check that 1..5 clipped at 25 %/75 % gives 2, 2, 3, 4, 4."""
    result = winsorize(pd.Series([1.0, 2, 3, 4, 5]), 0.25)
    assert list(result) == [2, 2, 3, 4, 4]


def test_residuals_by_hand() -> None:
    """Check the OLS line of y = 0, 2, 1 on x = 0, 1, 2: y = 0.5 + 0.5 x, residuals -0.5, 1, -0.5.

    Slope = sum((x - 1)(y - 1)) / sum((x - 1)^2) = (1 + 0 + 0) / 2 = 0.5; intercept = 1 - 0.5.
    The 4th stock is in a sector of 1 stock (below the minimum of 3): no residual.
    """
    tickers = ["A", "B", "C", "D"]
    log_pb = pd.Series([0.0, 2.0, 1.0, 5.0], index=tickers)
    roe = pd.Series([0.0, 1.0, 2.0, 1.0], index=tickers)
    sector = pd.Series(["S1", "S1", "S1", "S2"], index=tickers)
    result = sector_residuals(log_pb, roe, sector, 3, 0.0)
    assert result[["A", "B", "C"]].tolist() == pytest.approx([-0.5, 1.0, -0.5])
    assert np.isnan(result["D"])


def test_zscores_by_hand() -> None:
    """Check z of 1, 2, 3 = -1, 0, 1 (mean 2, sd 1) and the cap: (10 - 2) / sqrt(20) -> 1.5."""
    sector = pd.Series(["S"] * 3, index=list("ABC"))
    z = sector_zscores(pd.Series([1.0, 2, 3], index=list("ABC")), sector, 3, 3.0)
    assert z.tolist() == pytest.approx([-1.0, 0.0, 1.0])
    sector = pd.Series(["S"] * 5, index=list("ABCDE"))
    values = pd.Series([0.0, 0, 0, 0, 10], index=list("ABCDE"))
    assert sector_zscores(values, sector, 3, 1.5)["E"] == 1.5


def sample_book(excl: float) -> pd.Series:
    """Six stocks in two sectors: 2 LONGs (1 per sector at most), 1 SHORT."""
    tickers = list("ABCDEF")
    score = pd.Series([3.0, 2.0, 1.0, 0.5, -1.0, -2.0], index=tickers)
    sector = pd.Series(["X", "X", "Y", "Y", "Y", "X"], index=tickers)
    z_value = pd.Series([-2.0, 0, 0, 0, 0, 0], index=tickers)
    return book_at_date(score, [z_value], sector, 2, 1, 0.5, excl, 6)


def test_selection_by_hand() -> None:
    """Check the sector cap and the weights: LONG A and C (B is a 2nd X), SHORT F at -1/2."""
    weights = sample_book(excl=10.0)
    assert weights[weights > 0].index.tolist() == ["A", "C"]
    assert weights["A"] == 0.5
    assert weights[weights < 0].index.tolist() == ["F"]
    assert weights["F"] == -0.5


def test_exclusion_rule() -> None:
    """Check that A (a z of -2, below -1) cannot be LONG: B takes its place in sector X."""
    weights = sample_book(excl=1.0)
    assert weights[weights > 0].index.tolist() == ["B", "C"]


def test_too_few_stocks_not_invested() -> None:
    """Check that a month with fewer scored stocks than the minimum holds nothing."""
    score = pd.Series([1.0, 2.0], index=["A", "B"])
    sector = pd.Series(["X", "X"], index=["A", "B"])
    assert (book_at_date(score, [], sector, 1, 1, 1.0, 1.0, 50) == 0).all()


def test_buffer_by_hand() -> None:
    """Scores A 4 > B 3 > ... > H -3, one sector; last month LONG C and D, SHORT G.

    2 LONGs, buffer 1.5: C (rank 3 <= 3) stays, D (rank 4) leaves, A fills the slot: C, A.
    Plain re-ranking (buffer 1): A, B. Buffer 2 (limit 4): C and D both stay. 1 SHORT: G
    (rank 2) leaves at buffer 1.5 (limit floor(1.5) = 1) and stays at buffer 2 (limit 2).
    """
    tickers = list("ABCDEFGH")
    score = pd.Series([4.0, 3, 2, 1, 0, -1, -2, -3], index=tickers)
    sector = pd.Series(["S"] * 8, index=tickers)
    previous = pd.Series([0, 0, 0.5, 0.5, 0, 0, -0.5, 0], index=tickers)

    def held(buffer: float) -> tuple[list[str], list[str]]:
        """Return the LONGs (sorted) and the SHORTs for one buffer."""
        w = book_at_date(score, [], sector, 2, 1, 1.0, 10.0, 6, previous, buffer)
        return sorted(w.index[w > 0]), list(w.index[w < 0])

    assert held(1.5) == (["A", "C"], ["H"])
    assert held(1.0) == (["A", "B"], ["H"])
    assert held(2.0) == (["C", "D"], ["G"])
