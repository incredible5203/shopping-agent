# fork_2 v22 revised plan · December 16, 2026

**Decision.** Test whether following up on questions the shopper deferred helps the agent discover all the
requirements it needs to place a correct order. Keep the checkout work small. The user approved this planning
direction and raised the cumulative D-F2-1 limit to **$55**. This revision proposes the implementation and tests.
No v22 build, paid phase, freeze or submission has been authorized by this decision.

Start from [frozen v21](agent_v21.json), SHA-256
`68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`. v18 remains the submitted version.
This replaces the [December 15 draft](update-plan-agent-v22-2026-12-15.md). The
[assessment](../../notes/review-fork2-v22-plan-wesley-2026-12-15/assessment-anthony.md) records both reviews.
The budget policy below supersedes the advisory proposal in section 4 of that assessment.

## 1. Why start with questions

[Phase R](../../notes/fork2-v22-phase-r-wesley-2026-12-15/phase-r-results.md) and the
[breakdown by race](../../notes/fork2-declines-after-hearing-wesley-2026-12-15/out/d6_phase_r_by_race.out)
are complete. In race 54, among runs that learned at least one of several initially unstated requirements,
`train` learned all of them in 1 of 16. The source did so in 4 of 15 and the best five in 13 of 71.
This was v18. Its rate of declining after hearing a requirement was close to the others'.
The [eight failed orders](../../notes/fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md)
included five process misses. All five spent one message on a shopper request to slow down.

Across races 50–54, `train` left 379 of 399 deferred properties unasked. It passed none of the 39 runs where
one of those properties was required. The few runs that followed up faced easier tasks. The size and even the
sign of the benefit remain open because the final question may be more valuable on another item.

**The mechanism in v21.** [The interview](agent_v21.py#L7684) sends questions via `ask_next`.
[settle](agent_v21.py#L8033) switches to single questions after a list receives a pacing reply with no new
requirement. It queues only the first eligible property. [next_ask](agent_v21.py#L7980) then prefers items that
have yielded nothing and used fewer messages. The next deferred property can lose the last available turn.

I [counted](analysis/v22-plan/pacing_baseline.py) the first and third message targets in 48 archived stage F
episodes ([output](analysis/v22-plan/pacing_baseline.out)). Each cell repeats four baskets over seeds 0–3.

| Six-goal cell | First reply asked for slower pacing | Third message routed to a different item in those runs |
|---|---:|---:|
| K6, lists refused | 16/16 | 16/16 |
| KP6, pairs sometimes refused | 11/16 | 11/11 |
| KL6, lists answered | 0/16 | No opportunity |

These counts measure routing. They cannot establish that the deferred property mattered or that another order
would pass. [K6](analysis/v20-prep/g-analysis.md) overstates the benefit of single questions. Use KP6 for
the primary comparison and KL6 to detect unintended changes. Both include `ask_rule` and tied item budgets.

## 2. Trial Q · Follow the shopper's request to slow down

1. Preserve the opening questions, ranking, model, prompts, message allowance and the reserve for procedural
   duties. Trigger only on a delivered multi-property question and an explicit pacing response. For the first
   trial use the existing `crowded` signal with no new requirement. Verify it against labelled replies.
   Track partial answers separately. Silence, confusion, a failed delivery and no preference do not trigger Q.
2. Keep the same first retry. Queue the remaining eligible properties in the order actually sent after
   `fit_ask` shortened the question. Keep item identity. Ask one per spare turn. Remove already answered,
   waived, dropped, duplicate or unaskable properties before each send. Respect `msgs_free()`, step and time
   reserves and the length limit. Fall back to the existing selection when the queue is empty.
3. Do not rebuild the queue from a repeated single question. Check that `lists_off`, `clear_quiet` and
   `late_item` cannot erase an outstanding follow-up or revive a settled one. Keep scheduling separate from
   evidence of what the shopper actually said. Record the displaced question, item and reason on test traces.
4. Before a paid trial, use scripted replies with one, two, three and four messages, with and without a reserved
   approval. Include a necessary second property, a needed property on a competing item, truncation, duplicate
   names across items, partial answers, interruptions and no spare turn. Assert the exact question, its target
   and the final order or decline. Replay unpaced recordings unchanged. Stop at a changed request.

**Adoption rule proposed for P1.** Pair by cell, task and seed, keeping the complete paired set even when only
one arm encountered pacing. Count distinct required properties actually revealed per item, using the corrected
strict reveal test on every episode including declines. Report requirements named, goals reached, goals correct,
baskets with all requirements heard and complete baskets. Separate improvements on deferred properties from
losses on other items. Report the four underlying tasks individually.

Adopt Q only if KP6 has a real follow-up opportunity, more requirements heard in total, a net gain on at least
two distinct baskets across seeds, and no net loss in all-requirements-heard baskets, correct goals or complete
baskets. Require identical action sequences on offline unpaced controls and no Q triggers in unpaced KL6.
Trace every lost complete basket and every lost reveal on a displaced item. A tie, missing exposure, a failed
guard or unexplained loss keeps Q out. Report small samples as such. Avoid tuning on the judged seeds.

## 3. What the budget history rules out

The user asked to check earlier attempts before deciding how to treat a later spending limit. The decisive
evidence is an order the store actually received after the shopper changed the budget.

| History | Observed result | Consequence for v22 |
|---|---|---|
| v9 `221f80309`, [review](../../notes/review-fork2-v9-2026-12-11/assessment-kevin.md) | Numeric matching could turn a length into money by scaling by 100 and missed relative changes. v12 `004f7e576` restarted from v8. | Require monetary context and compatible units. A relative change needs an unambiguous base. |
| v11 `bdc9a7faa`, [review](../../notes/review-fork2-v11-2026-12-12/race51-and-v11-review_KevinClaude.md) | The unit heuristic let USD 1,100 through a USD 100 ceiling. The subtotal check paid 105 on a 90 subtotal plus 15 delivery under a 100 cap. | Compare the current payable amount in the correct units. Never excuse an overage by its ratio to the cap. |
| [v18 budget analysis](../../notes/review-fork2-v18-wesley-2026-12-14/f2-root-cause.md) and [v20 plan](update-plan-agent-v20-2026-12-15.md) | Ambiguous combined requests led to false declines. v20 kept a found cart when no proven repair existed. | Preserve valid purchases under independent item limits. A parsing guess cannot justify a blanket block. |
| v21 F `8fbdef1ef`, event test `ac986b9ed` | Two orders exceeded a new limit. The store accepted the retries. | A store accepting a payment does not establish shopper permission. |
| v21 G `742347548`, test `bde32772a`, [correction](build-log-agent-v21.md#L284) `f39e5b8d2` | Over-limit orders fell from two to zero. Five baskets declined, three in both arms. No proven affordable basket existed in those five. | Preserve G's forced-ending protection. The result establishes two avoided violations and no measured gain in passes. |
| [v21 retries](../../notes/review-fork2-v21-codex-2026-12-15/out/budget.txt) and [v22 route probes](../../notes/review-fork2-v22-plan-codex-2026-12-15/out/routes.txt) | With a recorded 1,200 ceiling, v21 paid 1,500 immediately with two steps left and after two warnings with 35. Recovery also paid 1,500. Two other paths failed to record the refusal. | Warnings that expire and a check confined to `finish` both failed. Enforce an established limit at dispatch. |

The [new offline probes](analysis/v22-plan/limit_history.py) reproduce both retries and show the opposite
failure as well ([output](analysis/v22-plan/limit_history.out)). In isolated reader tests, 1,200 mm became a
budget, a later change from 1,200 to 1,600 left the old ceiling active, and mentioning the previous 2,000 after
the new 1,200 lost the new limit. In the scripted store, the forced ending bought the 1,200 alternative and
declined when the cheapest alternative cost 1,300. Keep both controls.

[Race evidence](../../notes/review-fork2-v21-wesley-2026-12-15/out/budget_figures.out) also limits the claim.
Of 397 decreases across races 51–54, 365 left the cart affordable. All 32 below the cart came with another
message. G recognized one. The 116 overages in 198 compound cases in Kevin's stress test used synthetic
prices above the limit. They cannot estimate a race failure rate. The review's zero overages against the
initial brief test a different question.

### Policy for later instructions

- A clear shopper instruction binds immediately on its stated scope. Keep the supporting clause, issuer,
  monetary unit, amount, comparator, scope, turn and revision. Read every clause independently of stock and
  price messages. Handle a zero maximum and distinguish strict from inclusive bounds. Discard bare dimensions,
  previous figures, quoted prices and unrelated quantities as sources of spending authority.
- A later explicit replacement from the shopper supersedes the matching earlier instruction, including a raise.
  Retain other independent restrictions. A price drop, a successful retry, an acknowledgement or a model's
  bare number cannot relax one. Apply a delta only against a unique current base in matching units.
- Where a genuine spending instruction is ambiguous, keep the last proven constraints. Pause a purchase that
  could violate the new instruction. Resolve from the conversation or ask if a spare message remains. Buy
  only if safe under every supported reading, otherwise repair or explicitly decline. An unrelated number
  creates no hold. A stale cart quote requires a refresh after quantities or prices change.
- Use one revision history for [the initial brief](agent_v21.py#L2462), [notes](agent_v21.py#L3983),
  [shopper answers](agent_v21.py#L8366) and [checkout refusals](agent_v21.py#L13112). Test conflicting
  interpretations, equality, two units with separate limits, subsequent increases, mandatory fees, an old
  and a new figure in both orders, and a cap below one fifth of the original total.

## 4. Smaller checkout fixes

**P · One final decision.** Identify purchase versus decline by the actual tool and arguments immediately
before [the store call](agent_v21.py#L2334). Cover `carry_out`, `finish`, `order_proven`, `carry_plan`,
`swap_checkout` and `bare_finish`. Record each refusal once before another action can run, including calls
in the same batch. Recheck current lines, quantities, applicable limits, unresolved repairs, standing vetoes
and duties on every retry. A block never consumes the protection. Keep an explicit decline available even
if the normal decision code raises. Assert zero invalid calls reaching the store and successful affordable
controls, including double faults, shared checkout/decline tools and the last action.

Separate notification, veto and explicit consent in the fixtures. Retain the approved `veto2` rule for
veto duties. A request explicitly requiring a yes needs consent for the current basket. Empty replies or
thanks alone cannot meet it. Correct C6, C11 and C12 in a versioned suite and verify that `--only C` agrees
with the full run. Tighten A3 to require a terminal outcome. Leave the v21 fixtures intact.

**R′ · Refresh affected listings.** After a refusal, keep the affected basket pending while the store's
evidence is stale. Use its available listing and cart tools within the finish reserve. A store stock field
can exclude a line. A new price changes the cost of the current selection. The old subtotal sets no ceiling.
Keep shopper limits separate. If the store cannot identify the line or refresh it, preserve uncertainty,
avoid a blind repeat and try a proven alternative. Trace missing tools, partial reads, failed refreshes,
price drops, mixed grounds in both orders and a valid replacement above the old subtotal.

**L · Bound basket enumeration.** Preserve held-first, distinct-before-shared and exact equal-price tie
order in [B3](agent_v21.py#L13144). Compare against exhaustive results on small baskets. For the 11-item
case propose at most 50,000 expanded nodes, one second and 64 MiB of added working memory, tested with both
a solution and exhaustion. Stop earlier for the finish reserve. An exhausted bound means unknown feasibility.
Do not infer that no valid basket exists.

**Investigate offline only.** [code_pass](agent_v21.py#L14040) skips search when the loop ends well below
the spend ceiling. Inject a model outage after questions and test a bounded search with steps left, keeping
the finish reserve. Report separately before proposing any change. Hold the full cart-write redesign W,
approval rewrite V and rate change M. R8 found three failed-write runs and six approval-like messages in
900 runs. M has no demonstrated loss. Keep v20's failed contradiction rule E out.

## 5. Verification and order of work

1. On build authorization, commit the instruments, labels and thresholds before changing the agent. Use
   fork-local fixtures for compound events. Existing replica cells suffice. No shared replica edit is planned.
   Verify the original tests still reproduce. Count opportunities and failures separately for every guard.
2. Run the new fixtures on v18 and frozen v21. Run the isolated Q trial only after its offline controls and
   separate P1 authorization. If it misses its adoption rule, retain v21's question policy and report why.
3. Build P, R′ and L in separate steps, checking each. First verify strict UTF-8 below 900,000 bytes and
   binding originality, then the remaining build gates, team overlap, private suite and versioned fixtures.
   Preserve every valid control, allow no new crash and explain every changed outcome.
4. Races 49–54 are development data. Label valid, invalid and unknown outcomes and group duplicate tasks and
   refusal templates before replay at both step counts. Report lost valid orders, prevented violations and
   unknowns separately. Require no lost proven valid purchase, no new violation and no unsupported stock
   exclusion. Evaluate on the first untouched race after labels and rules are locked. Use race 55 only if
   still unseen for that analysis. Report repeated tasks separately. Never tune on the evaluation set.
5. [Recording identities](../../notes/review-fork2-v22-plan-codex-2026-12-15/out/contracts.txt) matter.
   Reproduce F natively before F → G → v22 playback. Stop at a changed model request. Record each first
   divergence. Mark truncated events and missing native comparisons separately. Only the 16 prior KE6
   episodes on G qualify for the paired KE6 baseline. Avoid crediting F's smoke or baskets to G.
6. On separate P2 authorization, run the final bytes. Apply [all eight v21 checks](analysis/v21-build/p2/run_lines_events_g.out),
   F′ over the full phase and event checks B1–B3 using the correct per-line budget. Require all episodes,
   zero cap refusals, no broken-cart purchase, over-limit purchase or purchase under a standing refusal.
   Report paid costs, whole baskets, every goal including declines, missed limits and false restrictions.
   Compare against the matched G runs. Trace every lost complete basket. A failed gate stops the freeze.
   The user decides the freeze and submission separately.

## 6. Spending and approvals

D-F2-1 moves from $43 to **$55** on December 16. [Recorded spend](analysis/early-decline/early-decline-root-cause-2026-12-15.md#L397)
is $40.0311. The available amount is **$14.9689**. This plan has spent $0.

| Proposed phase | Runs | Combined limits |
|---|---|---:|
| P1, paired question trial | Frozen v21 and Q alone, each on KP6 and KL6 at seeds 0–3, 16 runs × $0.32 | $5.12 |
| P1, one-item checkout baseline | Frozen v21 on AE, seed 0, one 30-task run | $1.05 |
| P2, final baskets | K6, KL6, KP6 and KE6 at seeds 0–3, 16 runs × $0.32 | $5.12 |
| P2, final one-item checkout | AE, seed 0 | $1.05 |
| P2, two smoke runs | 30 one-item tasks ($0.80) and six four-item baskets ($0.30) | $1.10 |
| **Maximum proposed** | **36 runs** | **$13.44** |

P1 reserves $6.17 and P2 $7.27. At those limits the ledger reaches $53.4711 and leaves $1.5289.
I replayed the [runner's reservation calculation](../../notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py#L125)
on the December 15 logs. With one worker, the largest sum of prior charges and the next call's reservation
was $0.2771 across v21's six-goal cells and $0.6509 on its one-item event run. The latter was truncated at
$0.60, so its observed maximum is only a lower bound. Check the new limits against per-arm recorded costs
before launch. If a limit is inadequate, revise the proposal before using it. Recheck shared account credit
and competing work immediately before each phase. Record actual spend and any interrupted runs. No automatic
reruns. A higher cumulative limit does not authorize either paid phase.
