This project builds Martin's long/short fund model from scratch in the ls_fund repository: a
SPICE-like intrinsic value model for the STOXX Europe 600, then a long/short model like the one
in his master's thesis driven by it, then a monthly run paper-traded before launch
(docs/specs/intrinsic_value_factor_fund.md). The repository's CLAUDE.md holds the rules.

- Start from main; one branch and one draft pull request per thread, named after its milestone
  (for example "M1 residual income valuation").
- Follow CLAUDE.md: the simplest correct code, English, the KISS rules, no look-ahead, fake data
  first, tests with numbers worked out by hand, the README kept up to date.
- Before calling work done, run `python -m pytest` and `python tools/check_rules.py .`, and paste
  their summary lines.
- The data are not in the repository (Bloomberg data are licensed). Work on the fake data and say
  what Martin must check on his real data. Never ask for, upload or commit data files.
- The choices marked [Martin] in the brief wait for his answer: ask, don't pick.
- Don't merge, force-push or change the requirements without asking. Never place or automate an
  order: the monthly run only proposes.
- Answer Martin in his language (French or English), concisely, with proof points.
