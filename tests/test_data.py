"""Tests of the data layer: fake data, CSV round trip, monthly returns."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import config
from src.data import load_data, monthly_returns
from src.export import write_data
from src.fake import fake_data


@pytest.fixture(scope="module")
def fake() -> dict:
    """Build the fake data once for every test of this file."""
    return fake_data(config.FAKE_N_STOCKS, config.FAKE_N_MEMBERS, config.FAKE_START,
                     config.FAKE_END, config.SECTORS, config.FAKE_SWAP_SHARE, config.FAKE_SEED)


def test_monthly_returns_by_hand() -> None:
    """Check r(t) = TR(t) / TR(t-1) - 1 on 100 -> 110 -> 99: +10 %, then -10 %."""
    tr = pd.DataFrame({"A": [100.0, 110.0, 99.0]})
    result = monthly_returns(tr)["A"]
    assert np.isnan(result[0])
    assert result[1] == pytest.approx(0.10)
    assert result[2] == pytest.approx(-0.10)


def test_fake_shapes(fake: dict) -> None:
    """Check that the fake sets share dates and tickers, with 600 members every month."""
    for key in ["book_to_price", "roe", "member"]:
        assert fake[key].index.equals(fake["tr"].index)
        assert fake[key].columns.equals(fake["tr"].columns)
    assert (fake["member"].sum(axis=1) == config.FAKE_N_MEMBERS).all()
    assert set(fake["sector"]) <= set(config.SECTORS)
    assert fake["bench"].index.equals(fake["tr"].index)


def test_fake_has_no_premium(fake: dict) -> None:
    """Check that lagged B/P and ROE do not forecast next month's return (|t| < 3)."""
    future = monthly_returns(fake["tr"]).shift(-1)
    for key in ["book_to_price", "roe"]:
        signal = fake[key].shift(config.FUND_LAG)
        ics = []
        for date in fake["tr"].index[config.FUND_LAG:-1]:
            members = fake["member"].loc[date] == 1
            pair = pd.DataFrame({"s": signal.loc[date], "r": future.loc[date]})[members]
            ics.append(pair["s"].corr(pair["r"], method="spearman"))
        ics = pd.Series(ics)
        t_stat = ics.mean() / ics.std() * np.sqrt(len(ics))
        assert abs(t_stat) < 3, f"{key}: t = {t_stat:.2f}"


def test_csv_round_trip(fake: dict, tmp_path: Path) -> None:
    """Check that write_data then load_data gives back the same data."""
    write_data(fake, tmp_path)
    loaded = load_data(tmp_path)
    pd.testing.assert_frame_equal(loaded["tr"], fake["tr"], check_freq=False)
    pd.testing.assert_frame_equal(loaded["member"], fake["member"], check_freq=False)
    assert (loaded["sector"] == fake["sector"]).all()


def test_load_snaps_dates_and_drops_bad_prices(tmp_path: Path) -> None:
    """Check that a last business day becomes the month-end and a non-positive TR is missing."""
    dates = pd.to_datetime(["2025-01-30", "2025-02-28"])
    tr = pd.DataFrame({"A": [100.0, -1.0]}, index=dates)
    one = pd.DataFrame({"A": [1.0, 1.0]}, index=dates)
    data = {"tr": tr, "book_to_price": one, "roe": one, "member": one.astype(int),
            "sector": pd.Series({"A": "Energy"}, name="sector"),
            "bench": pd.DataFrame({"bench": [100.0, 101.0], "rf": [2.0, 2.0]}, index=dates)}
    write_data(data, tmp_path)
    loaded = load_data(tmp_path)
    assert loaded["tr"].index[0] == pd.Timestamp("2025-01-31")
    assert np.isnan(loaded["tr"].loc["2025-02-28", "A"])
