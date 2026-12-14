"""Fake data shaped like the Bloomberg CSV files, built to hold no premium.

Every stock has the same expected return: returns are drawn independently of book values,
ROE, sectors and betas, so any strategy should show about zero alpha on these data.
"""
import numpy as np
import pandas as pd


def fake_returns(rng: np.random.Generator, dates: pd.DatetimeIndex,
                 sector: pd.Series) -> tuple[pd.DataFrame, np.ndarray]:
    """Draw monthly returns = beta x market + sector shock + idiosyncratic noise."""
    n_months, tickers = len(dates), sector.index
    market = rng.normal(0.006, 0.045, n_months)
    sectors = sorted(sector.unique())
    shocks = pd.DataFrame(rng.normal(0.0, 0.02, (n_months, len(sectors))), columns=sectors)
    beta = rng.uniform(0.6, 1.4, len(tickers))
    idio_vol = rng.uniform(0.05, 0.12, len(tickers))
    returns = {}
    for i, ticker in enumerate(tickers):
        noise = rng.normal(0.0, idio_vol[i], n_months)
        returns[ticker] = beta[i] * market + shocks[sector[ticker]].to_numpy() + noise
    return pd.DataFrame(returns, index=dates), market


def fake_roe(rng: np.random.Generator, dates: pd.DatetimeIndex,
             tickers: pd.Index) -> pd.DataFrame:
    """Draw each stock's ROE as an AR(1) around its own long-run level, as a decimal."""
    long_run = rng.normal(0.10, 0.06, len(tickers))
    roe = np.zeros((len(dates), len(tickers)))
    roe[0] = long_run + rng.normal(0.0, 0.04, len(tickers))
    for t in range(1, len(dates)):
        shock = rng.normal(0.0, 0.01, len(tickers))
        roe[t] = long_run + 0.97 * (roe[t - 1] - long_run) + shock
    return pd.DataFrame(roe, index=dates, columns=tickers)


def fake_book_to_price(rng: np.random.Generator, tr: pd.DataFrame,
                       roe: pd.DataFrame) -> pd.DataFrame:
    """Grow book per share by ROE x (1 - payout) each month; B/P = book / price level."""
    start_pb = np.exp(rng.normal(0.5, 0.6, tr.shape[1]))
    book = tr.iloc[0].to_numpy() / start_pb
    rows = []
    for t in range(len(tr)):
        if t > 0:
            book = book * (1 + roe.iloc[t].to_numpy() / 12 * 0.5)
        rows.append(book / tr.iloc[t].to_numpy())
    return pd.DataFrame(rows, index=tr.index, columns=tr.columns)


def fake_members(rng: np.random.Generator, dates: pd.DatetimeIndex, tickers: pd.Index,
                 n_members: int, swap_share: float) -> pd.DataFrame:
    """Start with random members, then swap a share of them for outsiders each month."""
    member = np.zeros((len(dates), len(tickers)), dtype=int)
    current = rng.choice(len(tickers), n_members, replace=False)
    n_swap = int(round(n_members * swap_share))
    for t in range(len(dates)):
        if t > 0 and n_swap > 0:
            outsiders = np.setdiff1d(np.arange(len(tickers)), current)
            leave = rng.choice(len(current), n_swap, replace=False)
            current[leave] = rng.choice(outsiders, n_swap, replace=False)
        member[t, current] = 1
    return pd.DataFrame(member, index=dates, columns=tickers)


def fake_data(n_stocks: int, n_members: int, start: str, end: str, sectors: list[str],
              swap_share: float, seed: int) -> dict:
    """Build the six data sets of the model (same keys as load_data) with no premium."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, end, freq="ME", name="date")
    tickers = pd.Index([f"STK{i:04d}" for i in range(n_stocks)])
    sector = pd.Series(rng.choice(sectors, n_stocks), index=tickers, name="sector")
    returns, _ = fake_returns(rng, dates, sector)
    tr = 100 * (1 + returns).cumprod()
    roe = fake_roe(rng, dates, tickers)
    member = fake_members(rng, dates, tickers, n_members, swap_share)
    bench_ret = (returns * member).sum(axis=1) / member.sum(axis=1)
    bench = pd.DataFrame({"bench": 100 * (1 + bench_ret).cumprod(), "rf": 1.0})
    return {"tr": tr, "book_to_price": fake_book_to_price(rng, tr, roe), "roe": roe,
            "member": member, "sector": sector, "bench": bench}
