# Briefing for Wesley: run cost, key refusals and decisions D18-D36

For: Wesley's builder session (X0, X2) and fork sessions (fork_1, fork_2).
Prepared December 10, 2026 from Kevin's session, at the user's request. State
checked at 09:22 UTC.

- **What it covers:** the rules now in force on run cost and key refusals,
  the answer to the fork session's rule-3 question, and what each line still
  has to do.
- **Replaces:** the earlier versions of this file and, for current status,
  the [cost-cutoff briefing](wesley-cost-cutoff-briefing-2026-12-10.md).
- **Evidence:**
  [public-validator-77916de-impact-2026-12-10.md](public-validator-77916de-impact-2026-12-10.md).

## 1. Why: public validator 77916de

The validator now sums the run key's spend, the agent's calls and its own
simulated-shopper calls alike, against the per-run cap: $2 for qualifying,
$5 for the race.
- With `COST_CUTOFF_MODE=on`, the run stops at the cap and every episode
  still running scores 0. The default is `shadow`, which only logs.
- A 402 "can only afford" is not a spent key.
- Nothing else changed for agents. The public repository is still at
  `77916de`.

## 2. The rules

The rules are in
[AGENTS.md, "Run cost and key refusals"](../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026).
They bind every line.

| Rule | Content |
|---|---|
| 1. Cost (D33) | A run's key total, the agent's and the validator's calls together, stays at or below **80% of the cap**: $1.60 for 30 qualifying tasks. The X agents measure it in the sealed run; the forks check a projection before submission. |
| 2. Projections | Every projection adds the validator's share. Until it is measured, use **$0.0067 per task**, and calibrate it from the first sealed run. |
| 3. Spend guard | **One ceiling for every episode**, `(0.8 × cap − share × n) / n`, taking the smaller of qualifying (30 tasks) and the race (90 tasks): **$0.0377** now. It must hold for any task mix. No size-aware shares, no bound at the hard cap alone, no borrowing between episodes. Within an episode the ceiling may be allocated freely. Before each call, add that call's expected cost; also check actual `usage.cost`. |
| 4. Key refusals | Definitive only: 403 "key limit exceeded", and 402 "insufficient credits" or "requires more credits" without "can only afford". On "can only afford", retry once with a smaller `max_tokens` or skip an optional call. Any other 402 is transient. |

A line that does not yet meet rule 3 or rule 4 applies it in its next
version.

**Decisions D18-D36** are now recorded in
[AGENTS.md](../AGENTS.md#decisions-d18-d36-user-december-9-10-2026). Your
proposal wording was used where it existed. The hotkeys named in D25 and D30
are recorded as proposals for the wallet and hotkey checks.

## 3. Answer to the fork session's rule-3 question

This answers
[kevin-rule3-spend-guard-briefing-2026-12-10.md](../forks/kevin-rule3-spend-guard-briefing-2026-12-10.md).
The user confirmed **option A**.

| Option | Answer |
|---|---|
| A. 80% bound for any mix, $0.0377 | **The rule** |
| B. Hard-cap bound, $0.0489 | Not adopted: it does not keep rule 1 for every task mix |
| C. Size-aware guard | Excluded: it needs an assumed task mix |

Large tasks fit by spending less per item, not by a larger share.
- In run27, fork_1 v5 reached the guard at the last model call in 5 of 6
  four-goal baskets.
- fork_2's four-goal cost is mostly the final model cart check (45%), the
  plan (29%) and the planner loop (20%).
- Candidates: a cheaper or code-only final check, one plan for the whole
  basket, fewer planner turns. Judge each on the full task set and store
  variants (root-cause rule).

Changing to B would change rule 1 and needs the user's decision.

## 4. What each line still has to do

| Line | Done | To do |
|---|---|---|
| **X0** | Rules 3 and 4 in the source and in the v38 release (`625a81fc`). v37 harness: about $0.54 per 30 with the validator's share. | Copy the sealed candidate (v38 or later) to `xfamily/X0/agent_v1.py`, with `agent_v1.json` from its `release.json`, **before** the sealed run. Have the sealed run, its ledger and the D30/D33 verdict name that file. |
| **X2** | Rules 3 and 4 (`EPISODE_CEILING`, the "can only afford" retry) | The same version-file step: `xfamily/X2/agent_v1.py` before its sealed run. |
| **fork_1** | v5: ceiling $0.0377 (`SPEND_CAP` from `RUN_CAPS`), rule 4 (`f76c3fe4e`, `50568fcf8`) | Next version: the pre-call check. `can_think` tests only `spent < SPEND_CAP`; add the next call's expected cost. Then bring four-item cost down inside the ceiling. |
| **fork_2** | Rule 4 (`27e7ebc49`) | Rebase the guards to the ceiling: hard $0.0377 and soft about $0.0266, by your estimate. Add the pre-call check, then bring four-item cost down inside the ceiling. |
| **All lines** | Practice-world estimate updated (`72d28a4e7`) | After the first sealed run: calibrate the validator's share from the wrapper's split (`VALIDATOR_SHARE_USD`, `SHOPPER_SHARE`, `VALIDATOR_SHARE`); every ceiling moves with it. Before a fork submission: record the cost projection in the ledger. Current projections are fork_1 $0.80 and fork_2 $0.88 per 30. |

## 5. Watch

If ORO switches `COST_CUTOFF_MODE` to `on`, or changes the inference-provider
or code-requirement docs, re-check every line's margin at once.
