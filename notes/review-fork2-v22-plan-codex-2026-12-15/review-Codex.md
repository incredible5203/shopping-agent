# fork_2 v22 draft review by Codex

15 December 2026 · [Draft at 59442ee73](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md) · [Frozen v21 review](../review-fork2-v21-codex-2026-12-15/review-Codex.md)

**Recommendation — retain v21 as the engineering base and v18 as the submitted reference. Start with R7, R8 and the offline instruments. Revise P, R′, W and V before building.** A single checkout decision and versioned tests are sound priorities. The plan misses a sixth checkout route and has incompatible rules for approval and limits. It also needs a comparison that can distinguish a newly prevented wrong order from an unnecessary decline. Keep M conditional on measured opportunities. Handle L separately.

## P1 · Include emergency checkout and consume every refusal

The [five routes](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L67) and [I18 matrix](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L225) omit [`bare_finish`](../../forks/fork_2/agent_v21.py#L12852). [`agent_main`](../../forks/fork_2/agent_v21.py#L14148) reaches it if both `run` and `finish` throw. I prepared an I9 store with a 1,500 cart and a correctly recorded 1,200 ceiling, then injected only those faults. The original handler sent `bare_buy` and the store charged 1,500. Normal finish and a single failure declined. The empty emergency control declined and a 1,600 ceiling allowed the purchase. These [stress tests](out/routes.txt) establish reachability under faults. Race frequency is unknown.

A second failure precedes the final decision. Directly exercising [`carry_plan`](../../forks/fork_2/agent_v21.py#L12489) and [`swap_checkout`](../../forks/fork_2/agent_v21.py#L13582) left `stated_limit` unset on the same refusal. One retried immediately, the other bought through finish. Both paid 1,500.

- Check every action immediately before the [single store call](../../forks/fork_2/agent_v21.py#L2332). Distinguish buy from decline by [tool and arguments](../../forks/fork_2/agent_v21.py#L12742), including a shared terminal tool. Process each refusal once before another action can run.
- Verify zero forbidden store calls, correct final charged maps, bounded retries and valid purchases on all six paths. Include one step left, exhausted holds, an exception inside validation, unknown prices, extra lines, missing units and duplicate ownership. An emergency without proof must end safely.

## P1 · Specify evidence, scope and lifetime for limits and cart writes

[Principle 2](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L48) requires corroboration to set a cap. [Decision 7.3](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L345) accepts an unconflicted interpretation from R′. A shopper lowering the total without a second structured field gives opposite answers.

Record issuer, amount, unit, strictness, scope, revision and supporting clause. Honor a clear new shopper restriction immediately. For ambiguity, pause the affected purchase and resolve it within the remaining actions. Specify when a later increase supersedes a prior limit. Keep a price observation separate from permission to spend. Require current store evidence for a stock exclusion. Test mixed grounds in both orders, stale stock, per-item versus total limits, equality and changed quantities.

For [W](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L151), retain unresolved edits across failed, partial or ambiguous reads. Only a complete successful snapshot can prove absence. Reserve actions to verify the batch and recheck all constraints after repair. Include [the sibling fork's failed-read cases](../review-fork3-v6-codex-2026-12-15/out/cart-pending.txt). Update [I6 reconstruction](../../forks/fork_2/analysis/v21-instruments/replay/roles_v21.py#L187) alongside I15. Of [53 signals](../review-fork2-v21-codex-2026-12-15/out/cart-history.txt), 11 are recognized invalid arguments and 32 are opaque. Omitting all signals [changes six immediate reconstructions](../review-fork2-v21-codex-2026-12-15/out/cart-impact.txt) and one finish input, with no relative gain. Label uncertainty explicitly.

## P1 · Resolve the approval contract before inheriting the 42 cases

[Positive approval](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L86) conflicts with [I16](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L223). Every [C request](../../forks/fork_2/checks/v21_cases.py#L177) says “Only order if I say yes.” Yet [C6, C11 and C12](../../forks/fork_2/checks/v21_cases.py#L221) expect a purchase after empty results or simple thanks. [All 42 passed](out/contracts.txt), including those three. Fix the new expectations or make separate notification requests. The isolated `--only C` command also fails because a helper treats the option as a filename.

Separate notification, veto and affirmative consent. Bind each decision to its question, latest delivered response, IDs, quantities and approved price terms. A read or unrelated yes cannot lift a refusal. A material change requires renewed approval. [`budget_exceeded`](../../tests/r20_replica_world.py#L1326) exhausts messaging without delivering a new reply. Stop retrying and keep unresolved duties open.

Avoid requiring a literal yes for every conversation. Of 185 approval-like replies, the old affirmative reader classified 145 unresolved, 34 yes, five conditional and one no. In [38 of 56 subsequent passing purchases](../../forks/fork_2/analysis/v21-instruments/out/r2_approval_replies.out) it found no affirmative consent. Label the actual obligation and grade each class independently.

## P1 · Repair the evaluation before freezing its rules

1. **I17 and I20.** The [split](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L224) has [1,097 development and 1,129 evaluation calls](out/declines.txt). Races 52–54 already informed the [R3 analysis](../../forks/fork_2/analysis/v21-instruments/out/r3_checkout_events.out), reviews and fixtures. Use them for regression. Group duplicate templates and tasks, lock labels and rules, and reserve an untouched future evaluation. Across races 51–54, 453 of 1,458 calls contained multiple messages. [2,160 messages include 397 budget decreases](out/contracts.txt#L12). Only 32 refusals carried a figure below the reconstructed cart. The earlier 116/198 controlled overages use another denominator. Report exact ground sets, amount, direction, scope, missed limits and false restrictions. Include valid orders to detect blanket declines.
2. **Historical replay.** [Zero new declines](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L292) can penalize a correct block. The [ID-based measure](../review-fork2-v21-codex-2026-12-15/review-Codex.md#L147) lacks complete charge, quantity and consent evidence. Prelabel proven invalid, valid and unknown outcomes. Protect valid purchases, verify each prevented violation independently and publish unknowns. Keep both step counts.
3. **P2.** [Artifact records](out/contracts.txt#L16) identify 36 smoke, 48 ordinary baskets and 46 events as F (`a69689fd`), with six refused event calls. Only 16 KE6 records here are native frozen G (`68b81645`). Reproduce F first, isolate F to G changes, then compare G with v22. Stop playback when model inputs diverge. Rerun missing matched v18 and G cells or mark them incomparable. Require opportunity counts for every bar.

## P2 · Let R7 determine the work after checkout

[The historical recount](out/declines.txt#L24) covers v0, v8, v13, v17 and v18 across races 50–54. It gives **215 passes in 900 runs**. The 685 losses include 337 process misses, 291 unmet requests, 48 inferior options, five missing needs and four unfinished runs. All 87 early declines already fall inside unmet requests. On tasks a peer passed, process and request losses number 141 and 99, reversing to 15 and 27 in race 54. Split by version, task size and validator. Report termination separately.

The [one-pass estimate](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L316) is a weak basis for a ceiling. All five source successes in 124 slots on the 62 affected tasks came in race 53. Only 35/87 selected slots have a same-validator source match, none in race 53. Peers placed passing orders on 13 tasks covering 20 slots. The size proxy falls back to any order for 207/450 tasks. Moving the cutoff from 60% to 70% to 80% of maximum observed steps yields 49, 87 and 110 early declines. These counts establish sensitivity and feasibility only.

## P2 · Bound M, L and spend

- [F′](../../forks/fork_2/analysis/v21-instruments/f_safety.py#L44) checks reduced light-loop estimates. [G's 385 calls](out/declines.txt#L34) include 184 outside the loop, 58 repeated by model and kind and zero non-loop cache hits. Log every estimate before the call, test prefix changes and cache loss, and measure changed decisions and total spend before adopting M.
- [B3](../../forks/fork_2/agent_v21.py#L13144) tries held candidates first and distinct assignments before shared ones. Preserve equal-price tie order. Compare exact results on small cases and bound nodes, time and memory at 11 items, including an exhausted search.
- The [draft ledger](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md#L334) leaves $2.9689, a $1.5311 shortfall against the $4.50 estimate. The proposed caps require a line of at least $51.2811, or $49.0311 at twice the estimate, before extra baselines or concurrent spend.

## Reproduction

Run from `private/oro`. [Routes](scripts/routes-Codex.py) uses the frozen candidate and local I9 store. [Contracts](scripts/contracts-Codex.py) and [historical counts](scripts/declines-Codex.py) also need the local `../../local-runs/anthony-2026-12-15` directories `v21-replay49` through `v21-replay54`, `v21-p2`, `v21-events` and `v21-events-g`. No paid calls were made.

```bash
set -euo pipefail
R=notes/review-fork2-v22-plan-codex-2026-12-15
for name in routes contracts declines
do
    python3 -I -B "$R/scripts/$name-Codex.py" | diff -u "$R/out/$name.txt" -
done
```
