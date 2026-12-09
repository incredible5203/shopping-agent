# Proposed standing guidelines for AGENTS.md (user, December 9, 2026)

Prepared for Kevin, who records rule changes in AGENTS.md. The user set both
guidelines on December 9, 2026 for every miner: the X family, the forks and any
later agent. The text below is ready to paste as a new AGENTS.md section.

---

## Standing development guidelines (user, December 9, 2026)

These bind every miner from December 9, 2026 on: the X family, the forks and
any later agent. Only the user can change them.

### Updates come from root causes, not from failed cases

- Failed episodes, paid-run failures, released feedback and traces are
  evidence. Use them to locate where in the agent's decision process each
  failure arose (reading the request, searching, judging evidence, choosing,
  dialogue, finishing) and to find the shared mechanism behind them. Check
  passed episodes for the same latent weakness.
- State the root cause and the general design change that removes it before
  any code changes. Never frame a plan, package, commit or report as "make
  these N tasks pass".
- Judge a change on the full task set and on store variants. Show that it does
  more than turn the analysed cases green.
- Rank root causes by their expected effect on the main-race score, the final
  objective, not by how many analysed cases they explain.

### Submitted source explains nothing

- ORO publishes every agent's code a few days after submission. A submitted
  miner carries no text that tells competitors our design or our update
  direction:
  - no module header;
  - no class or function docstrings;
  - no comments that name lineage or sources, strengths or weaknesses, fixes,
    or what an update changed.
- Keep those explanations in the repository: READMEs, notes and commit
  messages.
- Prompt text sent to models is functional and stays. Word it as instructions
  to the model, never as a description of our strategy.
- Every build gate checks the artifact for docstrings and comments and fails on
  any. Strip them mechanically and confirm that the AST is otherwise unchanged.
  `forks/venus/build_fork.py` (`explanatory_text`) is one implementation.
- Code already submitted with such text cannot be withdrawn: fork R4.6 `cruz`
  v1 (emerald/hot1, public from 2026-12-14) has a design header and
  docstrings. Later versions must not.
