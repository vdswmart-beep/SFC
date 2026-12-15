# ls_fund: a long/short equity fund model, built from scratch

Claude Code loads this file at the start of every session in this folder. Read it first.

## The goal
Build from scratch, in this folder (on Martin's Mac: `~/Finance Bro/ls_fund`, next to `SFC`):
1. A SPICE-like intrinsic value model for the companies of the STOXX Europe 600.
2. A long/short model like the one Martin studies in his master's thesis, driven by that value.
3. A monthly run of the model (target book, trades, risk report), paper-traded before launch.

The brief is `docs/specs/intrinsic_value_factor_fund.md`: read it before writing code. Its
choices marked [Martin] wait for his answer: ask, don't pick. His answers so far, the revised
milestones and the log of settings tried are in `docs/decisions.md`, which overrides the brief.

## Context
- `docs/context/thesis_model_README.md`: the README of the thesis model (`ls_backtest`, the V1
  of his mémoire *From Smart Beta to Active Management*): its design, data, evaluation and known
  limits. It is the reference for the long/short design and the lessons. Its commands and paths
  refer to its own folder, whose code is on Martin's Mac in `~/Finance Bro/SFC/ls_backtest`
  (no longer on GitHub). Write this project anew: do not copy that code.
- `docs/context/RATIOS.md`: the formulas and settings of the thesis app's 42 factsheet ratios.
- `docs/context/project_history.md`: what the claude.ai project built, decided, measured and
  asked so far.
- `docs/context/business_analysis_system.md`: Martin's Bloomberg Excel workbooks for single
  companies, with Bloomberg lessons that apply here too.
- `docs/claude_code_setup.md`: how this folder is used with Claude Code.

## How to build (the rules of the thesis model, kept)
- The simplest correct model, readability first: Martin must be able to explain every line.
  Prefer an explicit loop to a clever one-liner.
- English everywhere: code, docstrings, app, README. Martin may write in French: answer in his
  language.
- KISS rules, checked by `python tools/check_rules.py .`: files of at most 120 lines; functions of
  at most 40 lines, each with type hints and a docstring whose first sentence says its role;
  lines of at most 100 characters.
- Pure functions in `src/` with their parameters passed as arguments; one `config.py` holds
  every parameter, with a comment; side effects (files written) in one module only.
- Fake data first, built to hold no premium, so that the tests and the app run without
  Bloomberg and a strategy shows about zero alpha on them.
- No look-ahead: weights set at month-end t earn the return from t to t+1; accounts and ESG data
  are lagged; consensus figures are taken as they stood at each date. A test proves it (a signal
  that knows the future must look spectacular, one built on the past must not).
- Every formula gets a test with numbers worked out by hand. Tests stay green; the README stays
  up to date.
- Hold-out: 2021-2025 is the final test sample, used once at the end.

## Commands (once milestone M0 has set them up)

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python -m pytest
    python tools/check_rules.py .

## Data rules (non-negotiable)
- A personal project, public on purpose to share Martin's findings (Martin, 15/12): the GitHub
  repository `vdswmart-beep/SFC` is public. Not tied to LFMP.
- Never commit data: `data/` and `output/` are git-ignored. Bloomberg data are licensed: no raw
  Bloomberg data, data files or outputs holding them in commits, docs, the README or the app's
  screenshots; findings are shared as aggregate results (statistics, charts of portfolio returns).
- Bloomberg runs on Martin's Windows terminal through the Excel add-in; the analysis runs on his
  Mac. Data come in through an extraction workbook and a converter to CSV files, as in the
  thesis model.
- The thesis's Yahoo results were mostly bias (+5.5 of +6.1 %/yr): judge this model on
  Bloomberg point-in-time data only.

## Working with Martin
- He is the portfolio manager and decides. Present the options with evidence, recommend one, and
  let him choose.
- Concise, results-driven answers with proof points: test counts, before and after numbers,
  what was checked and how.
- The model's scores and values are never his conviction, nor a recommendation. The monthly run
  proposes a target book and a trade list; Martin decides and places any order. No automated
  execution.
