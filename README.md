# ls_fund

A long/short equity model on the STOXX Europe 600, built from scratch with Claude Code. The
draft is a "SPICE core": a valuation factor (P/B against ROE inside each sector) and a quality
factor (ROE) drive an equitized long/short book designed as in Martin's master's thesis, then a
sell rule (a buffer) and a simple risk layer. Martin's decisions: `docs/decisions.md`. The
original brief: `docs/specs/intrinsic_value_factor_fund.md`. Rules for Claude Code: `CLAUDE.md`.

Data are never versioned: Bloomberg data are licensed.

## Install and check
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
python tools/check_rules.py .
```

## Code map (M0)
| File | Role |
|---|---|
| `config.py` | every parameter, with a comment |
| `src/data.py` | reads the CSV files (the only contact with the data); monthly returns |
| `src/fake.py` | fake data with the same shape as the Bloomberg files and no premium |
| `src/export.py` | writes files (the only side effects) |
| `tests/test_data.py` | returns by hand, fake data shapes, no premium, CSV round trip |
| `tools/check_rules.py` | KISS checker: files <= 120 lines, functions <= 40, docstrings, hints |

## Data files (`data/<source>/`, git-ignored)
First column = month-end date, then one column per ticker, unless stated.

| File | Content | Bloomberg |
|---|---|---|
| `tr_index.csv` | gross total return index per stock | `TOT_RETURN_INDEX_GROSS_DVDS`, EUR |
| `book_to_price.csv` | book equity / market value | 1 / `PX_TO_BOOK_RATIO` |
| `roe.csv` | return on equity, decimal | `RETURN_COM_EQY` / 100 |
| `member.csv` | 1 if in the index at that month-end | `INDX_MWEIGHT_HIST` on `SXXP Index` |
| `sector.csv` | columns `ticker, sector` | `GICS_SECTOR_NAME` |
| `bench.csv` | columns `date, bench, rf` | `SXXGR Index`, `EUR001M Index` |

The fake data have no premium: every strategy should show about zero alpha on them, and
`test_fake_has_no_premium` checks that lagged B/P and ROE do not forecast returns (|t| < 3).
