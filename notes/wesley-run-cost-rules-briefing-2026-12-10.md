# Briefing for Wesley: run cost, key refusals and decisions D18-D36

For: Wesley's builder session (X0, X2) and fork sessions (fork_1, fork_2).
Prepared December 10, 2026 from Kevin's session, at the user's request. State
checked at 08:47 UTC.

This is the one current briefing on these topics.
- It replaces the version committed in `50b2ee7d4`.
- It absorbs the actionable part of the earlier
  [cost-cutoff briefing](wesley-cost-cutoff-briefing-2026-12-10.md), which
  stays as history.
- Evidence:
  [public-validator-77916de-impact-2026-12-10.md](public-validator-77916de-impact-2026-12-10.md).

**Correction to the previous version:** it asked you to fix a duplicated
section 47 in the R19 remediation record. That section is not duplicated in
the current file, so the item is withdrawn.

## 1. The upstream change

The public `ORO-AI/oro` commit `77916de` (#426) added a run cost cutoff. The
public repository is still at `77916de`.

- **Spend reports.** The proxy reports every model call's cost or refusal to
  the validator, adding up to 200 ms per call.
- **What counts.** The validator sums the run key's spend, the agent's calls
  and its own simulated-shopper calls alike, against the key's remaining
  limit. The official caps are $2 for qualifying and $5 for the race.
- **`COST_CUTOFF_MODE`.**
  - **`on`:** the run stops at the cap, and every episode still running scores
    0.
  - **`shadow`, the default:** it only logs when the cutoff would have fired.
- **"Can only afford".** A 402 "can only afford" refuses only that call's
  `max_tokens`. The validator does not treat it as a spent key.
- **Unchanged:** the agent contract, tools, scoring and model allowlist. The
  added latency is negligible against the 300 s task limit.

## 2. What AGENTS.md now says

### Run cost and key refusals (binds every line)

[Section](../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026).

1. **Run cost at most 80% of the cap (D33).** A run's key total, the agent's
   and the validator's calls together, stays at or below 80% of the cap:
   $1.60 for 30 qualifying tasks, and 80% of $5 over the race's tasks.
   - **X agents:** measured by the sealed practice-world run
     (`key_usage_delta_usd`). A line is proposed for submission only when it
     meets this as well as D30.
   - **Forks:** fork rule 8 requires no paid run, so the author checks a
     projection before submission. A paid run happens only on the user's
     instruction.
2. **Projections include the validator's share.** Until a sealed run
   measures it, use a conservative estimate; the X agents use $0.0067 per
   task. Calibrate it from the first sealed run.
3. **Spend guards leave room for that share.** Base the per-episode guard on
   the cap minus the validator's share. Check actual `usage.cost` where it is
   reported, not only pre-call estimates.
4. **Key refusals are read as the validator reads them.**
   - Definitive: 403 "key limit exceeded", and 402 "insufficient credits" or
     "requires more credits" without "can only afford".
   - "Can only afford" gets one retry with a smaller `max_tokens`, or the
     optional call is skipped.
   - Any other 402 is transient.
   - A line that does not yet follow this applies it in its next version.

### Decisions D18-D36

[Section](../AGENTS.md#decisions-d18-d36-user-december-9-10-2026). Every
user decision from your remediation record that was not yet in AGENTS.md is
now recorded there. Your proposal file's wording was used where it existed.

| Group | Decisions |
|---|---|
| Evidence and data | D18 (membership by store category), D19 (harvesting), D23 (acceptance on sealed data), D31 (shared held-out corpus), D34 (D31 kept strict) |
| X0's decision rule | D20 (expected score under audited hard vetoes, guaranteed finish), D21 (one controller), D22 (declared result order as a stopping signal only), D24 (decline extension), D26 (open clauses rank), D27 with D36 (money units), D28 (total model outage). Under D20's audit, D14's variant-list clause is a ranking signal. |
| The X lines | D25 (X2 resumes with the distinctness design: Jaccard at most 0.02, duplicate check both ways, logic-diversity report), D29 (size), D32 (test migration) |
| Acceptance and submission | D30 (sealed acceptance and the submission criterion), D35 (converge to the sealed run) |

Related changes:
- **Cross-references.** The D13-D17 section points to its successors: D20
  replaces X0's rule, D28 scopes the strength gate, D25 reverses D15.
- **Similarity scope.** With X2 resumed, the X0-X2 pair is back in the
  similarity scope.
- **Hotkeys.** D25 and D30 named `hot3` and `hot5`. Under "Submission wallet
  and hotkey: check, then recommend", these are proposals for the wallet and
  hotkey checks, not assignments.

## 3. Status

| Item | State |
|---|---|
| D33 in the submission criterion | Done (record section 48) |
| X0 spend guard: `RUN_SHARE_USD` from 80% of the cap minus the validator's share | Done in the source and in the v38 release artifact (`625a81fc`) |
| X2 spend guard: `EPISODE_CEILING` | Done |
| "Can only afford" handling | Done in X0 (source and v38), X2 and fork_2 (`27e7ebc49`); **open in fork_1** |
| X0 cost | v37 harness: $0.0112 per episode, about $0.54 per 30 with the validator's share (27% of $2). It was $1.905-1.926 live for v33. Not yet measured on a real key. |
| Version files for the sealed runs | **Open:** `xfamily/X0/` and `xfamily/X2/` hold only `agent_v0.py` |
| Validator's share | **Open:** not yet measured |

## 4. What remains

1. **fork_1: key-refusal handling (rule 4).**
   - `forks/fork_1/agent.py` still stops on any 402 (`chat`, `no_credit`).
     Align it with fork_2 in fork_1's next version.
   - Under the root-cause rule, the cause is a refusal classifier broader than
     the provider's semantics.
2. **Version files before each sealed run.** A version is complete when its
   bytes are frozen as a candidate for a paid evaluation. Before each sealed
   run:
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
   about $0.69 per 30, both well under $1.60. Watch fork_2's long baskets in
   the race: about $0.056 per episode.

## 5. Upstream watch

If ORO switches `COST_CUTOFF_MODE` to `on`, or changes the inference-provider
or code-requirement docs, re-check every line's margin at once.
