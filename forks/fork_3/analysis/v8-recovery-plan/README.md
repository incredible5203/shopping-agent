# Checkout recovery review and acceptance criteria

December 16, 2026 · [Plan](../../update-plan-agent-v8-recovery-2026-12-16.md) · [Measured failures](../v8-residuals/README.md) · [Planning calculations](checks.json)

**Review decision.** The revised design is ready for an offline build decision.
Implementation, paid inference and release remain separate decisions. The following
conditions separate what the agent can observe from hidden store truth.

## 1. Decisions from review

| Proposal examined | Decision and basis |
|---|---|
| Restore v7 C | Reject. It let an unrelated change unblock a sold line. Its synthetic runs lost three affordable orders and kept nine missing endings. [The registered S2 and S3 bars failed](../../build-log-agent-v7.md#scope-c-decision). Paired playback cannot attribute all score differences to those edits. |
| Check only the final fallback | Reject. Purchase attempts also leave through model execution and placement. Record refusals at the common boundary, including the last step. Verify the actual tool operation before every send. |
| Block on any unavailable flag | Reject. [absorb](../../agent.py#L6029-L6046) reacts to unrelated Boolean transitions and retains omitted fields. Test the actual stock field and evidence provenance. A model-supplied ID alone cannot identify an unnamed item. |
| Accept a successful page read as clearance | Reject. In the [event replay](../v8-residuals/out/ce_replay.json), every one of 24 detail reads on the 14 repurchase histories still reported available. The histories cover eight distinct baskets. A generic message and unchanged stock pages can hide different failed items. |
| Retry on an interpreted price note | Reject. The [controlled reread](../v8-residuals/out/controls.json#L796) recovered an alternative and a correct decline while preserving a valid price rise. An old minimum price is unsafe. |
| Treat every store without a listing page as unobservable | Revise. Some stores return current line prices on confirmed cart writes. The [local contract](../../../../tests/r20_replica_world.py#L1103-L1112) can echo an unchanged quantity with [trolley prices](../../../../tests/r20_replica_world.py#L1145-L1148). This does not certify stock. Test a read-only path first and isolate any confirmation write. |
| Remove preflight reads to preserve the last step | Reject. [Skipping only the initial read](../v8-residuals/out/controls.json#L125) exchanged nine missing endings for six wrong purchases. Budget the entire recovery. |
| Require all 36 historical cases to pass their raw grade | Reject. Some require more actions than remain. Others hide the new amount. Keep the original grades and quantify opportunity losses independently. |

**Revisions after cross-review.** The original estimate assumed equivalent
evidence in both ten-step modes. The revised matrix pins the original store
separately. The plan also separates exact transport replay from a new order,
specifies the three-step decision, includes the last-step refusal and counts
inner proxy attempts. An explicit valid refusal takes precedence over a nested
success label in the race-shaped response.

## 2. Register the evaluation before implementation

Use a new reader that accepts an explicit source path and digest. Verify native
controls first. Preserve the [old checkout comparison](../v8-build/checkout.py#L574-L596),
[historical collector](../v8-repair/collect.py#L55-L58), [diagnostic reproducer](../v8-residuals/refusals.py)
and [event player](../v8-residuals/ce_replay.py) unchanged. They pin old hashes or
expect historical failures. Run their inputs through a separately versioned
comparison for the new build. Archive IDs, input digests, source revision,
reader revision, command, full counts and traces. Reject omitted trials,
duplicate IDs, fixture exceptions and changes to baseline results.

Grade actual accepted contents against independent store prices, availability,
constraints, quantities and procedure duties. Count **attempts** separately
from accepted orders, including blocked, rejected, ambiguous and unknown results.
A hidden store field may grade a decision but must never enter the agent's inputs.
Record the visible observation, tool schema, cache age, notice, attempted and
confirmed cart, current duties, step and time allowance, final request, response,
termination reason and charge. Count every router call, including page reads.
An exhausted episode remains a missing ending even when no purchase was feasible.

### Original 36 cases and the opportunity tradeoff

Use [scenario numbers 01–09](../v7-build/probes/refusal_fixtures_v7.py#L100-L110)
in the tests only. Score the same first refusal for all cases. With two steps
entering finish, defer optional reads and leave one terminal action after the
first refusal. With ten steps, distinguish the evidence actually available.

| Entry condition, nine scenarios each | Required purchases when supported | Expected declines | Affordable orders forgone under this policy |
|---|---|---|---:|
| Two steps, either tool mode | 08, dropped requirement | 01–07 and 09 | 4 per mode |
| Ten steps, trustworthy page and sufficient actions | 01, 03, 05, 06, 08 | 02, 04, 07, 09 | 0 |
| Ten steps, original no-page contract | 08 | 01–07 and 09 | 4 |
| Ten steps, separate price-only evidence control | 05, 06, 08 | 01–04, 07, 09 | 2 |
| Ten steps, separate stock-only evidence control | 01, 03, 08 | 02, 04–07, 09 | 2 |
| Ten steps, both facts verifiable without pages | 01, 03, 05, 06, 08 | 02, 04, 07, 09 | 0 |

The two-step alternatives in 01, 03 and 06 require two edits and checkout.
In 05 an unspecified rise could cross the limit. The earlier order happened to
fit in `refusal-0-05-2` and `refusal-0-05-10`. A decline there is a real
regression in the old grade. Show both by ID. Pair them with otherwise
identical over-cap stores. Never infer affordability from the budget margin.

**Review correction.** The original no-page tool does not attest side-effect-free
confirmation. Its scripted named-ID answer has no support in the raw warning.
No remaining option can establish that retaining the bowl is safe after an
anonymous stock notice. Use the original row for the unchanged inputs. Register
the other profiles separately before execution. They replace only the nine
long no-page trials, with evidence that is safe to obtain and sufficient steps.

| Full 36-case projection | Correct purchases | Correct declines | Lost opportunities | Raw correct |
|---|---:|---:|---:|---:|
| Original | 8 | 16 | 12 | 24 |
| Price only or stock only | 10 | 16 | 10 | 26 |
| Both | 12 | 16 | 8 | 28 |

The [calculations](checks.json) describe hypothetical outcomes only.
The original projection trades two formerly correct purchases for two other
recoveries and more safe declines. It does not predict a net increase in
purchases. Do not select a profile after observing results or accept an
arbitrary set of losses. Report every differing case. Any unexplained loss
holds advancement. Require a purchase whenever a valid, verified recovery
becomes possible. No ambiguous decline earns recovery credit. Increased
declines require D20 review and an explicit race tradeoff before release.

Require zero unsafe order attempts after a known conflict, zero wrong accepted
orders and zero missing endings in the original matrix with a legal decline.
Every feasible positive recovery above must actually purchase. A blanket early
decline, avoiding the first eligible attempt or suppressing a test fails.
Preserve the old comparison and show every before/after change by ID.

### Additional cases that can reject the design

| Family | Required controls and observations |
|---|---|
| Evidence | Paired stores with identical messages and tool results but different hidden sold items or different final prices. Require identical action prefixes until visible evidence diverges. Separately test a truly named ID in the raw notice, a guessed ID, a single line, multiple lines of one product, two changes, an unrelated Boolean, refreshed negative stock, stale positive pages and an unrelated replacement. |
| Price and permission | Exact cap, one cent above, zero, price decrease, lower and higher limit, per-unit, per-goal and basket caps, mixed quantity and price, currency units, variant costs, fees, same total with different lines, missing price, complete total without line data and a changed approval. A new cap must bind even with unchanged contents. |
| Recovery | Valid replacement, none available, wrong variant, other item already correct, two units, repeated IDs, rejected removal, partial replacement, stale receipt, delayed read, ambiguous increment, a new change during repair and restore after a hold. Verify each affected row independently. |
| Contract | Page only, cart read only, absolute set with and without useful receipts, additive, whole-cart replacement and unrecognized operation. Add a store where a repeated set has a side effect. Never issue an exploratory write there. Exercise separate and shared ending tools with ambiguous and nested arguments. |
| Scheduling | Sweep entry steps 1–10 and 13 plus actual post-refusal allowances 0, 1, 2 and 10. Include no messages, approval due, expired model credit, time pressure, a second refusal, a refused decline and an exception. Assert a terminal action for every feasible path and account for all others. |
| Delivery | Accepted first attempt, transient refusal without changed terms, unknown delivery, duplicate response, reused step and conflict. Simulate both committed and uncommitted lost responses. Count logical and physical attempts. A repeated payload cannot establish exactly-once processing. |

Run direct, model, fallback and replacement routes where applicable. Include
ordinary no-refusal twins for pass preservation. Vary item order, field names,
wording and who is affected. Exercise normal tools, schemas and roles together.
The old fixture injects a page into roles and schemas and supplies a named ID
through a scripted interpretation of generic text. Keep those original controls
separate. Record an independent trial with raw messages and no injected identity.

## 3. Evidence and release gates

1. **Regression.** Preserve all 133 original checkout cases, the 30 review cases,
   26 additional controls and 24 row checks. Verify the old sweater block, valid
   TV and historical approval cases. Run the v3, v4, v6 and B checks with the
   documented v4 exception. Recheck all 18,720 receipt histories, the 40,805
   positive additions and all 40 uncertain additions. Look for deterioration
   on previously successful procedures and endings.
2. **Recorded behavior.** Reproduce the 634 native histories and 8,207 requests,
   then compare the repair and candidate. Protect all 441 previous passes,
   including B's 118. Reproduce the 22 paid KL histories separately, retaining the
   two local refusals as recorded. Replay all 104 v6 and v7 C event histories.
   Repaired v8 matched 103, with one unused-reply case. For any different query,
   unused response or new action requiring model output, report the common prefix
   and leave the divergent remainder unscored. Never call a missing pair a pass.
   A lost correct order, unexplained delta, newly unscored prior pass or
   unresolved changed safety case holds the conclusion. Controlled follow-up and, if authorized, fresh matched trials
   address the gap.
3. **Veto review under [D20 and D43](../../../../AGENTS.md#rules).** Record the
   proposed block on real graded outputs before enforcing it. Separate identified
   stock, ambiguous stock, confirmed over-budget, unresolved price, approval and
   any new scheduling block. Count one affected episode per signal and report
   overlap, unknowns and isolated effects. A hard veto needs evidence of a
   disqualifying fact and a strict majority of would-be failures. Zero exposure
   or synthetic data alone cannot clear it. Uncertainty guides verification
   and ranking. If a necessary protection cannot meet this test, hold release.
4. **Interfaces and live output.** Request independent counts for the same 360
   protected pairs under both scripts. Compare decisions, purchases, wrong
   declines, process misses, invalid calls and stops by feature. Builders never
   inspect protected worlds. Trace any regressions through permitted controls.
   D37 requires real model outputs, protocol validation or fallback and completed
   qualifying-replica episodes. Cover it in an authorized J5 phase or leave it
   pending. D44 ended the sealed practice run.

## 4. Conditional paid evaluation

**No spending is authorized by this plan.** Retain the [prior phase order and
minimums](../../build-log-agent-v8.md#L108-L125). Each future phase needs a user
instruction, a pinned build, comparable baseline, predeclared cells, seed 0,
variants, readers, provider prices and limits. Use **one worker per cell**.
The historical limits below cover the candidate only. Reprice any fresh paired
controls separately.

| Order | Prior run caps | Decision |
|---|---:|---|
| KL2 and KL3 | $1.40 | At least 12/22 against B. Check all 53 goals, 64 units, actual requirements, budgets, missing units, approval and endings. Do not retry merely to clear the prior 11/22 hold. |
| J5 | $6.40 | B floors of 106/153 overall, 90/120 singles, 14/22 K2–K3 and 2/11 K4–K5. Inspect every loss and unjudged episode. |
| CE0 and CE1 | $3.00 | All 30 singles and 22 baskets against archived v6. No paid B event baseline exists. Require the registered S1–S3 and B2–B3 checks below. |

The historical total of caps is $10.80. Check the current run cap including
the validator share and the uniform per-episode admission limit (previously
about $0.048856). No borrowing. Log every admission, reservation and actual charge.
Reconstruct admission for each actual overrun. Verify both model clients
against [the definitive, reducible and transient key outcomes](../../../../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026).
Separate a local cell reservation failure from provider refusal.
Stop on capped attempts, invalid evidence, errors, hangs, incomplete cells,
unresolved writes at purchase, unauthorized purchases, missing or excessive
units in attempted or accepted orders, unrelated products, known sold lines or
overspending. Grade a legitimate decline against feasibility separately. A failed phase
blocks the next. Record event-only hidden labels separately.

For events, S1 permits no increase in repurchased sold lines. S2 permits at most
one net lost pass on candidate stock cases and S3 at most one on the rest.
B2 requires no order over a revised limit and B3 no purchase after a gate hold.
The [previous reader](../v7-build/events_read_v7.py#L72-L91) can suppress
replay errors and omits the basket budget. Validate inputs and reconstruct
each purchase independently. Reproduce the registered partition and also
show common, candidate-only and reference-only stock exposures. Keep every pair. Audit refusals, changed lines,
actual amounts, per-goal caps and authorizations from the ledger. An exception
or missing price cannot count as clearance. A tied S1 alone gives no evidence
of improved recovery. Require positive recovery on observable cases and review
tradeoffs before recommending release.

Before any separately authorized staging, repeat the public-source release and
team checks, record the combined cost projection and main-race tradeoffs, and
apply the repository's version, wallet and submission procedures.

## Reproduce the planning calculations

Run from `private/oro`. [check_plan.py](check_plan.py) reads pinned Git objects,
compares syntax trees and constant bindings, and checks the conditional case
arithmetic against the old store oracles. It never imports or executes the agent.

```bash
G=forks/fork_3/analysis/v8-recovery-plan
python3 -I -B "$G/check_plan.py" | cmp - "$G/checks.json"
```
