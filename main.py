"""Command line: run the model and print its results; the CSV files go to output/.

Usage:  python main.py                   (fake data: no premium, expect an IR close to 0)
        python main.py data/bloomberg    (the CSV files of bloomberg_to_csv.py)
"""
import sys

import config
from model import run_model
from src.data import load_data
from src.export import write_results
from src.fake import fake_data


def last_book(result: dict, data: dict) -> str:
    """Describe the last book: number of LONGs and SHORTs, and the LONGs per sector."""
    weights = result["weights"].iloc[-1]
    longs, shorts = weights[weights > 0].index, weights[weights < 0].index
    per_sector = data["sector"][longs].value_counts().to_dict()
    return (f"Last book ({result['weights'].index[-1]:%Y-%m}): {len(longs)} LONG, "
            f"{len(shorts)} SHORT; LONGs per sector: {per_sector}")


def main(folder: str | None) -> None:
    """Load the data (fake without a folder), run the model, print and write the results."""
    if folder is None:
        print("Fake data (no premium): expect an information ratio close to 0.")
        data = fake_data(config.FAKE_N_STOCKS, config.FAKE_N_MEMBERS, config.FAKE_START,
                         config.FAKE_END, config.SECTORS, config.FAKE_SWAP_SHARE,
                         config.FAKE_SEED)
    else:
        data = load_data(folder)
    result = run_model(data)
    hidden = "" if config.SHOW_HOLDOUT else f" (hold-out from {config.HOLDOUT_START} hidden)"
    print(f"Summary of the main strategy{hidden}:")
    for key, value in result["summary"].items():
        shown = f"{value:.2f}" if isinstance(value, float) else value
        print(f"  {key:28} {shown}")
    print(last_book(result, data))
    print("Risk report (pocket returns of the evaluation window):")
    for key, value in result["risk"].items():
        shown = f"{value:.2f}" if isinstance(value, float) else value
        print(f"  {key:34} {shown}")
    print(f"CSV files written to {write_results(result, 'output')}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
