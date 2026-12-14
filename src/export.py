"""Writes files: the only module of src/ with side effects."""
from pathlib import Path

from src.data import WIDE_FILES


def write_data(data: dict, folder: str | Path) -> None:
    """Write the six data sets as the CSV files that load_data reads."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for key, name in WIDE_FILES.items():
        data[key].to_csv(folder / name, index_label="date")
    data["sector"].to_csv(folder / "sector.csv", index_label="ticker")
    data["bench"].to_csv(folder / "bench.csv", index_label="date")
