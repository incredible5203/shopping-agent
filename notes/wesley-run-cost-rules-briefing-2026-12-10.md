# Briefing for Wesley: run cost, key refusals and decisions D18-D36

For: Wesley's builder session (X0, X2) and fork sessions (fork_1, fork_2).
Prepared December 10, 2026 from Kevin's session, at the user's request. State
checked at 09:20 UTC.

This is the one current briefing on these topics.
- It replaces the versions committed in `50b2ee7d4` and `c8e32a063`.
- It absorbs the actionable part of the earlier
  [cost-cutoff briefing](wesley-cost-cutoff-briefing-2026-12-10.md), which
  stays as history.
- Evidence:
  [public-validator-77916de-impact-2026-12-10.md](public-validator-77916de-impact-2026-12-10.md).

**New in this revision.**
- **Rule 3 clarified.** The user confirmed the uniform-ceiling reading. This
  answers the fork session's
  [rule-3 question](../forks/kevin-rule3-spend-guard-briefing-2026-12-10.md);
  see section 3.
- **Status updated.** fork_1 v5 applies rules 3 and 4, and the practice-world
  estimate is updated.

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
- **Unchanged:** the agent contract, tools, scoring and model allowlist.

## 2. What AGENTS.md now says

### Run cost and key refusals (binds every line)

[Section](../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026).

1. **Run cost at most 80% of the cap (D33).** A run's key total, the agent's
   and the validator's calls together, stays at or below 80% of the cap:
   $1.60 for 30 qualifying tasks, and 80% of $5 over the race's tasks.
   - **X agents:** measured by the sealed run (`key_usage_delta_usd`), as part
     of the D30 criterion.
   - **Forks:** the author checks a projection before submission.
2. **Projections include the validator's share.** Until a sealed run
   measures it, use a conservative $0.0067 per task. Calibrate it from the
   first sealed run.
3. **One ceiling per episode that holds for any task mix (clarified).**
   - **The ceiling:** `(0.8 × cap − share × n) / n`, taking the smaller of
     qualifying ($2 over 30 tasks) and the race ($5 over 90 tasks). At the
     current share that is **$0.0377**. It moves when the share is calibrated.
   - **Any task mix,** including the worst case in which every task spends
     its full ceiling. A guard that gives some tasks more, whether by size,
     item count or step count, is not allowed. A guard bounded only by the
     hard cap does not meet the rule either.
   - **No borrowing between episodes.** Within an episode the ceiling may be
     allocated freely, for example across a basket's items. Large tasks fit by
     spending less per step, not by taking a larger share.
   - **Checks.** Before each model call the guard adds that call's expected
     cost, or its `max_tokens` bound, so the last call cannot carry the episode
     over the ceiling. It also checks actual `usage.cost` where it is reported.
   - **Transition.** A line that does not meet this applies it in its next
     version.
4. **Key refusals are read as the validator reads them.**
   - Definitive: 403 "key limit exceeded", and 402 "insufficient credits" or
     "requires more credits" without "can only afford".
   - "Can only afford" gets one retry with a smaller `max_tokens`, or the
     optional call is skipped.
   - Any other 402 is transient.

### Decisions D18-D36

[Section](../AGENTS.md#decisions-d18-d36-user-december-9-10-2026). Every
user decision from your remediation record that was not yet in AGENTS.md is
now recorded there. Your proposal file's wording was used where it existed.

| Group | Decisions |
|---|---|
| Evidence and data | D18, D19, D23, D31, D34 |
| X0's decision rule | D20-D22, D24, D26, D27 with D36, D28. Under D20's audit, D14's variant-list clause is a ranking signal. |
| The X lines | D25 (X2 resumes, with the distinctness gates), D29, D32 |
| Acceptance and submission | D30, D35 |

The hotkeys named in D25 and D30 are recorded as proposals for the wallet and
hotkey checks.

## 3. Answer to the fork session's rule-3 question

| Option in the fork briefing | Answer |
|---|---|
| **A. 80% bound for any mix, $0.0377** | **The rule, as confirmed by the user.** |
| B. Hard-cap bound, $0.0489, with the 80% kept by projection | Not adopted. It does not keep rule 1 for every task mix. |
| C. Size-aware guard | Excluded. It needs an assumed task mix, and an all-four-item race could pass the cap. |

What this means for the forks:
- **fork_1.**
  - v5's ceiling is correct ($0.0377 from `RUN_CAPS`, `CAP_SHARE` and
    `VALIDATOR_SHARE`).
  - Its pre-call check is not yet complete: `can_think` tests
    `spent < SPEND_CAP`, which lets the last call carry the episode over the
    ceiling. In the next version, add the next call's expected cost (or its
    `max_tokens` bound) before the call.
- **fork_2.** Rebase the guards to the ceiling (your estimate: hard $0.0377,
  soft about $0.0266), with the same pre-call check.
- **Large tasks** fit inside the ceiling by spending less per item, not by a
  larger share. run27 (fork_1 v5, four-goal baskets) reached the guard at
  the last model call in 5 of 6 episodes. fork_2's four-goal cost is
  dominated by the final model cart check (45%, about $0.023 per call), the
  plan (29%) and the planner loop (20%).
  - These are the places to look: a cheaper or code-only final check, one plan
    shared across the basket's items, fewer planner turns.
  - Each change follows the root-cause rule, judged on the full task set and
    store variants, not only on the analysed baskets.

## 4. Status

| Item | State |
|---|---|
| D33 in the submission criterion | Done (record section 48) |
| X0 spend guard (`RUN_SHARE_USD`, $0.0377, pre-call estimate of the next call) | Done in the source and in the v38 release artifact (`625a81fc`) |
| X2 spend guard (`EPISODE_CEILING`, $0.0377, bound of the next call) | Done |
| fork_1 ceiling ($0.0377) and key-refusal reading | Done in v5 (`f76c3fe4e`, `50568fcf8`) |
| fork_1 pre-call check of the next call's cost | **Open** |
| fork_2 key-refusal reading | Done (`27e7ebc49`) |
| fork_2 ceiling | **Open:** $0.055 soft and $0.078 hard |
| Practice-world cost estimate | Done (`72d28a4e7`) |
| X0 cost | v37 harness: about $0.54 per 30 with the validator's share (27% of $2). Not yet measured on a real key. |
| Version files for the sealed runs | **Open:** `xfamily/X0/` and `xfamily/X2/` hold only `agent_v0.py` |
| Validator's share | **Open:** not yet measured |

## 5. What remains

1. **fork_1:** in the next version, add the next call's expected cost to the
   pre-call check.
2. **fork_2:** rebase the guards to the ceiling, with the pre-call check. Then
   bring four-item cost down inside it (section 3).
3. **Version files before each sealed run.**
   - Copy X0's sealed candidate (v38, or whichever version goes) to
     `xfamily/X0/agent_v1.py`, and write `agent_v1.json` from its
     `release.json`.
   - Do the same for X2's candidate.
   - The sealed run, its ledger and the D30/D33 verdict name the version file.
4. **Calibrate the validator's share after the first sealed run.**
   - Use the wrapper's split of the agent's part against the key total to set
     `VALIDATOR_SHARE_USD` (X0), `SHOPPER_SHARE` (X2) and `VALIDATOR_SHARE`
     (fork_1).
   - Every ceiling moves with it.
5. **Fork cost projections.** Before a fork submission, record the projection
   in the ledger: the agent's measured cost plus the validator's share. Your
   current figures are fork_1 $0.80 and fork_2 $0.88 per 30 qualifying tasks,
   both within $1.60.

## 6. Upstream watch

If ORO switches `COST_CUTOFF_MODE` to `on`, or changes the inference-provider
or code-requirement docs, re-check every line's margin at once.
