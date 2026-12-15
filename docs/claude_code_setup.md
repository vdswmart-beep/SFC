# Starting this project in Claude Code

## What the folder holds
- `CLAUDE.md`: the context Claude Code loads at the start of every session here.
- `docs/specs/intrinsic_value_factor_fund.md`: the brief (goal, method, milestones, decisions).
- `docs/context/`: the thesis model's README and ratio formulas, the history of the claude.ai
  project "Smart Beta model", and the Bloomberg workbook system with its lessons.
- `tools/check_rules.py`: the checker of the KISS rules in `CLAUDE.md`.
- `README.md` and `.gitignore` (data and outputs never go into git).

There is no code yet: Claude Code writes it from scratch, milestone by milestone.

## Option A: on your Mac (recommended: the Bloomberg data stay on your machine)
1. Unzip the kit in `~/Finance Bro`: it creates `ls_fund/` next to `SFC/`.
2. Start a git history:

       cd ~/"Finance Bro"/ls_fund
       git init -b main && git add -A && git commit -m "Brief and context for Claude Code"

3. Open the folder in Claude Code: in the Claude desktop app's Code tab, pick
   `~/Finance Bro/ls_fund`, or run `claude` in that folder in Terminal.
4. First message, for example: "Read CLAUDE.md and the brief, ask me the [Martin] questions,
   then do milestone M0."

## Option B: a Claude Code project in the cloud (parallel threads, followed from your phone)
Claude Code Projects (a public beta) run each task as a cloud thread on a GitHub repository.
1. The code is on GitHub (`vdswmart-beep/SFC`, public); install the Claude GitHub App on it.
2. At claude.ai/code, or in the desktop app's Code tab: Projects, then New project, with the
   repository as its context.
3. Project settings > Memory > Project instructions: paste
   `docs/claude_code_project_instructions.md`.
4. Cloud threads cannot see the Bloomberg data (licensed, never committed): they work on the
   fake data, and the runs on real data stay on your Mac.

## Carrying the conversations over
- `docs/context/` is the written record of the claude.ai project; the chats themselves stay in
  claude.ai.
- To bring a chat itself: its menu's **Move to project** moves it into a Claude Code project as a
  thread, with its messages and files (rolling out on Pro and Max plans). The original chat is
  then archived.
