"""The factor tree: signals -> sub-factors -> factors -> score, all inside each sector.

Each signal becomes a z-score inside its sector (members only, capped). A sub-factor is the
mean of its signals' z-scores, a factor the mean of its sub-factors, z-scored again inside the
sector so that every factor has the same spread. The score is the weighted sum of the factors,
for stocks that have every factor.
"""
import numpy as np
import pandas as pd


def sector_zscores(values: pd.Series, sector: pd.Series, min_size: int,
                   cap: float) -> pd.Series:
    """Z-score of each value inside its sector, capped at +/- cap; NaN in small sectors."""
    out = pd.Series(np.nan, index=values.index)
    known = values.notna() & sector.notna()
    for name in sector[known].unique():
        in_sector = known & (sector == name)
        group = values[in_sector]
        if len(group) < min_size or group.std() == 0:
            continue
        out[in_sector] = ((group - group.mean()) / group.std()).clip(-cap, cap)
    return out


def zscore_frame(raw: pd.DataFrame, member: pd.DataFrame, sector: pd.Series,
                 min_size: int, cap: float) -> pd.DataFrame:
    """Sector z-scores of a date x ticker table, index members only."""
    out = pd.DataFrame(np.nan, index=raw.index, columns=raw.columns)
    for date in raw.index:
        values = raw.loc[date].where(member.loc[date] == 1)
        out.loc[date] = sector_zscores(values, sector, min_size, cap)
    return out


def mean_of(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Mean of several date x ticker tables, ignoring the missing ones in each cell."""
    stacked = np.stack([frame.to_numpy(dtype=float) for frame in frames])
    with np.errstate(all="ignore"):
        counts = np.sum(~np.isnan(stacked), axis=0)
        means = np.where(counts > 0, np.nansum(stacked, axis=0) / np.maximum(counts, 1), np.nan)
    return pd.DataFrame(means, index=frames[0].index, columns=frames[0].columns)


def factor_tree(raw: dict[str, pd.DataFrame], tree: dict, member: pd.DataFrame,
                sector: pd.Series, min_size: int, cap: float) -> dict[str, pd.DataFrame]:
    """Return the z-score of each factor and the score (weighted sum, every factor known)."""
    factors, score = {}, None
    for name, spec in tree.items():
        subfactors = []
        for signals in spec["subfactors"].values():
            zs = [zscore_frame(raw[s], member, sector, min_size, cap) for s in signals]
            subfactors.append(mean_of(zs))
        factors[name] = zscore_frame(mean_of(subfactors), member, sector, min_size, cap)
        part = spec["weight"] * factors[name]
        score = part if score is None else score + part
    return {**factors, "score": score}
