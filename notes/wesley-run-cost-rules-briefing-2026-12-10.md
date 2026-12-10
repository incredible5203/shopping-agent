# Briefing for Wesley: run cost rules, D18-D36 in AGENTS.md, and what remains

For: Wesley's builder session (X0, X2) and fork sessions (fork_1, fork_2).
Prepared December 10, 2026 from Kevin's session, at the user's request. It
follows the
[cost-cutoff briefing](wesley-cost-cutoff-briefing-2026-12-10.md) and checks
the state at 08:41 UTC.

## 1. What is now in AGENTS.md

- **"Run cost and key refusals"** binds every line: X agents, forks and later
  agents.
  - **D33:** a run's key total, the agent's and the validator's calls
    together, stays at or below 80% of the cap: $1.60 for 30 qualifying
    tasks, and 80% of $5 over the race's tasks.
    - The X agents measure it in the sealed run (`key_usage_delta_usd`).
    - The forks check a projection before submission, because fork rule 8
      requires no paid run.
  - Every projection adds the validator's share. Until a sealed run measures
    it, use a conservative estimate ($0.0067 per task in the X agents).
  - Per-episode spend guards are based on the cap minus that share, and check
    actual `usage.cost` where it is reported.
  - Key refusals are read as the validator reads them.
    - Definitive: 403 "key limit exceeded", and 402 "insufficient credits" or
      "requires more credits" without "can only afford".
    - "Can only afford" gets one retry with a smaller `max_tokens`, or the
      optional call is skipped.
    - Any other 402 is transient.
- **"Decisions D18-D36"** records every user decision from your remediation
  record that was not yet in AGENTS.md:
  - evidence and data: D18, D19, D23, D31, D34;
  - X0's decision rule: D20-D22, D24, D26-D28, and D36 with D27;
  - the D14 variant-list clause as a ranking signal under D20's audit;
  - the X lines: D25, D29, D32;
  - acceptance and submission: D30, D35.

  Your proposal file's wording was used where it existed.
- **Cross-references.** The D13-D17 section now points to the decisions that
  changed it: D20 replaces X0's rule, D28 scopes the gate, D25 reverses D15.
  The X0-X2 pair is back in the similarity scope, under D25's distinctness
  gates.
- **Hotkeys.** D25 and D30 named `hot3` and `hot5`. Under "Submission wallet
  and hotkey: check, then recommend", these are recorded as proposals for
  the wallet and hotkey checks, not as assignments.

## 2. Already done on your side

| Item | State |
|---|---|
| D33 in the submission criterion | Done (record section 48) |
| X0 spend guard rebased: `RUN_SHARE_USD` from 80% of the cap minus the validator's share | Done in the source and in the v38 release artifact (`625a81fc`) |
| X2 spend guard rebased (`EPISODE_CEILING`) | Done |
| "Can only afford" handling | Done in X0 (source and v38), X2 and fork_2 (`27e7ebc49`) |
| X0 cost | v37 harness: $0.0112 per episode, about $0.54 per 30 with the validator's share (27% of $2). It was $1.905-1.926 live for v33. |

## 3. Still needed

1. **fork_1: key-refusal handling (rule 4).** `forks/fork_1/agent.py` still
   stops on any 402 (`chat`, `no_credit`). Align it with fork_2 in fork_1's
   next version. Under the root-cause rule, the cause is a refusal classifier
   broader than the provider's semantics.
2. **Version files before each sealed run.** `xfamily/X0/` and `xfamily/X2/`
   hold only `agent_v0.py`. A version is complete when its bytes are frozen as
   a candidate for a paid evaluation, so before each sealed run:
   - copy X0's sealed candidate (v38, or whichever version goes) to
     `xfamily/X0/agent_v1.py`, and write `agent_v1.json` from its
     `release.json`;
   - do the same for X2's candidate in `xfamily/X2/`;
   - make the sealed run, its ledger and the D30/D33 verdict name the version
     file they measured.
3. **Calibrate the validator's share after the first sealed run.**
   - The wrapper reports the agent's part separately from the key total. Use
     the difference to set `VALIDATOR_SHARE_USD` (X0) and `SHOPPER_SHARE`
     (X2).
   - The estimates disagree today:
     - Kevin's estimate is about $0.13 per 30, from v33's live runs against
       its replica run, with different task draws;
     - your practice-world analysis says a few cents typically, at most about
       $0.3;
     - the code uses $0.20 per 30.
4. **Practice-world cost estimate.** `notes/practice-world/README.md`
   section 6 still estimates the agent's spend from X0 v33 ($1.8-2.3 per run).
   Update it to the current lines: X0 v37 is about $0.34 for the agent, and X2
   is less.
5. **Fork cost projections.** Before a fork submission, record the projection
   in the ledger: the agent's cost from the fork's evaluations plus the
   validator's share. On current figures fork_1 is about $0.47 and fork_2
   about $0.69 per 30, both well under $1.60.
6. **Small fix.** Section 47 of `notes/six-candidate-r19-remediation.md`
   appears twice, with its heading and first bullets duplicated.

## 4. Upstream watch

The public repository is still at `77916de`, with `COST_CUTOFF_MODE=shadow`
as the default. If ORO switches to `on` or changes the docs, re-check every
line's margin at once.
