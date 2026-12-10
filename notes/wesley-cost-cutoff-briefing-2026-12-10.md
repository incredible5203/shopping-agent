# Briefing for Wesley: public validator 77916de and the run cost cap

For: Wesley's builder session (X0 R20) and fork sessions (fork_1, fork_2).
Prepared December 10, 2026 from Kevin's session, at the user's request.

**Superseded for current rules and status** by
[wesley-run-cost-rules-briefing-2026-12-10.md](wesley-run-cost-rules-briefing-2026-12-10.md).
The recommendations below became rules on December 10, 2026 (D33 and
AGENTS.md "Run cost and key refusals"). This file stays as history.

Full analysis and evidence:
[public-validator-77916de-impact-2026-12-10.md](public-validator-77916de-impact-2026-12-10.md).
The rules are unchanged; the items below are recommendations.

## 1. What changed upstream

The public `ORO-AI/oro` commit `77916de` (#426) adds a run cost cutoff:

- **Spend reports.** The proxy reports every model call's cost or refusal to
  the validator, waiting up to 200 ms before returning the reply.
- **What counts.** The validator sums the spend on the run key, **the agent's
  calls and its own simulated-shopper calls alike**, against the key's
  remaining limit at the start of the run. The official caps are $2 for
  qualifying and $5 for the race.
- **`COST_CUTOFF_MODE`.**
  - **`on`:** the run stops the moment counted spend reaches the cap or the
    key is refused. Every episode still running scores 0.
  - **`shadow`, the default:** it only logs when the cutoff would have fired.
    ORO is collecting that data now.
- **"Can only afford".** A 402 whose text says "can only afford" refuses only
  one call's `max_tokens`. The validator does not treat it as a spent key,
  because smaller calls still run.

No change touches the agent contract, tools, scoring or model allowlist.

## 2. X0 R20: the cost margin (priority)

| Measurement | Cost per 30 tasks |
|---|---:|
| X0 v33, live qualifying, key totals | **$1.905 and $1.926** of the $2 cap (95-96%) |
| X0 v33, qualifying replica, agent calls only | $1.787 (31 calls per episode) |
| Implied validator share (the shopper) | about $0.12-0.14 |

v33 reached this while stopping every episode before any order. R20 orders
(D13), which adds cart, checkout and approval calls, and possibly more
dialogue and so more shopper calls. **It is likely to pass $2.** The cap
already binds today; with `on` the cut becomes immediate.

`RUN_SHARE_USD = min(2.0/30, 5.0/90)` (about $0.056 per episode) assumes that
the agent alone has the whole cap. The replica run already exceeded what it
allows: $1.787 against about $1.67.

Recommended for R20:
1. **Cost as acceptance.** Make run cost an acceptance criterion of the R20
   paid judgement, next to the score. Measure the release artifact on the
   qualifying replica and add the validator's share, about $0.13 per 30 tasks
   or more if the dialogue grows. Aim for a key total at or below about 80%
   of the cap.
2. **Rebase the guard.** Base `RUN_SHARE_USD` on the cap minus the validator's
   share. Check that the guard holds against actual cost, not only against
   pre-call estimates.
3. **Update the strength record.** The run-cost strength in the R19 proposal
   ("X0 $1.14 per projected run") no longer describes X0.

## 3. Key-refusal handling, all lines

| Line | Current rule | Effect |
|---|---|---|
| X0 (`_definitive_key_exhaustion`) | Any 402 containing "requires more credits" counts as definitive | A "can only afford" refusal ends the episode's inference |
| X2 (`Interpreter.DEFINITIVE`) | The same | The same |
| fork_1 (`chat`, `no_credit`) | Any 402 | The same, and also on the transient in-flight reservation 402 |
| fork_2 (`no_credit`, `broke`) | Any 402 | The same |

All of these are per episode. They matter only near the cap, where the last
episodes of a run are lost a little earlier than necessary. Today that means
X0.

Recommended, when each line next changes:
- Treat "can only afford" as not exhausted. Retry once with a smaller
  `max_tokens`, or skip optional calls.
- In the forks, stop only on the definitive phrases: 403 "key limit
  exceeded", and 402 "insufficient credits" or "requires more credits"
  without "can only afford".
- Each change follows the root-cause rule. The cause is a refusal classifier
  that is broader than the provider's semantics, not a failed case.

## 4. Forks and X2: margins are comfortable

| Line | Cost per 30 tasks (agent) | With the validator's share | Per-episode guard (worst case over 30) |
|---|---:|---:|---|
| fork_1 v4 | $0.339 | about $0.47 | `SPEND_CAP` $0.05, so $1.50 |
| fork_2 | $0.558 (replica) | about $0.69 | `spend_hard` $0.078, so $2.34 in theory |
| X2 v4/v5 | $0.038 | about $0.17 | stopped (D15) |

Watch one item: fork_2's long baskets cost about $0.056 per episode. That
equals X0's assumed race share ($5 over 90 tasks). If race baskets run long,
check fork_2's race margin.

## 5. Other effects

- **Latency.** Each model call can wait up to 200 ms longer. That is at most
  about 6 s per X0 episode and 3 s per fork episode, against a 300 s task
  limit. No change is needed.
- **Cost projections** from our paid harness bill only the agent's calls. Add
  the validator's share whenever a projection is compared with the cap.
- **If ORO announces `on`,** or the docs change, re-check every line's margin
  at once.
