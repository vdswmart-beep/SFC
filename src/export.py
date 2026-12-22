"""Writes files: the only module of src/ with side effects."""
from pathlib import Path

import pandas as pd

from src.data import OPTIONAL_FILES, WIDE_FILES


def write_data(data: dict, folder: str | Path) -> None:
    """Write the data sets as the CSV files that load_data reads."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for key, name in {**WIDE_FILES, **OPTIONAL_FILES}.items():
        if key in data:
            data[key].to_csv(folder / name, index_label="date")
    data["sector"].to_csv(folder / "sector.csv", index_label="ticker")
    data["bench"].to_csv(folder / "bench.csv", index_label="date")


def write_results(result: dict, folder: str | Path) -> Path:
    """Write the summary, the risk report, the monthly table and the weights of a run."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pd.Series(result["summary"]).to_csv(folder / "summary.csv", header=["value"])
    pd.Series(result["risk"]).to_csv(folder / "risk.csv", header=["value"])
    result["window"].to_csv(folder / "monthly.csv", index_label="date")
    held = result["weights"].loc[:, (result["weights"] != 0).any()]
    held.to_csv(folder / "weights.csv", index_label="date")
    return folder
