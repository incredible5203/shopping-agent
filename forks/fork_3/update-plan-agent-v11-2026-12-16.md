# fork_3 v11 checkout and completion plan

December 16, 2026 · Development plan · [Isolated build results](build-log-agent-v11.md) · [Anthony’s review](analysis/v10-review/README.md) · [Original repair design](analysis/v10-review/solution.md) · [Preservation tests](analysis/v11-plan/controls.md) · [Recomputed evidence](analysis/v11-plan/baseline.json)

**Keep the release on hold.** Start a separate experiment from Anthony’s final v10 checkout. Preserve the working v8 repair and its distribution, the [designated v8 recovery candidate](candidates/v8-recovery/record.json) and frozen v7 B. V11 names this experiment only. No agent, frozen version, spending or submission decision changes with this plan.

**First objective.** Restore legitimate purchases and required declines while preserving v10’s protections. **Second objective.** Recover additional correct endings by resolving missing evidence and unfinished duties early enough. Test these separately. Restoring every v9 success still leaves at least 22 no-action and 37 search successes to find. A checkout repair alone has no demonstrated effect on the earlier KL shortfall or on long-basket performance.

## 1. What changes after the review

Anthony’s [December 16 commit](analysis/v10-review/solution.md) `285d0ffc9` identifies where the regressions first appear. The [paired reports](analysis/v10-review/retention.json) support the following priorities.

| Evidence | Decision and interaction to protect |
|---|---|
| Search fell from 438 to 413 correct. The receipt edit lost 24 valid orders, suppressed 15 wrong orders and avoided six process misses. The latter counts can overlap. | Replace receipt interpretation first, after registering safety tests. Keep first-order charge checks. A rollback would revive wrong orders. The edit boundary is known. The fields responsible in individual protected worlds are unknown. |
| A terminal change lost one correct decline on each script. Both versions pass 23/39 public intent checks, with nine losses, nine gains and seven shared failures. | Test terminal routing on its own branch. Verify every outbound action, including a failed purchase followed by a correct decline. Distinguish an unavailable ending from an impermissible ending. |
| [Public limits](analysis/v10-review/limits.json) lost six and gained seven protections or correct decisions per route, with two unsafe purchases remaining. | Represent all applicable constraints and their owners. Separate cost allocation from the search classifier. Check legal purchases on every cap boundary as well as overages. |
| [Race 55](analysis/race55/readout-race55-v5.md) v5 passed 0/28 inferred long runs and declined 14. [Paid v8 KL](build-log-agent-v8.md) finished 11/22 with missing needs and no approval or checkout-refusal exposure. | Keep ranking, interviews, search depth, model settings and default prompts fixed. Preserve the chance to ask a useful question or inspect another page. Measure single and long baskets separately. Neither sample establishes that checkout caused its losses. |
| [V10](build-log-agent-v10.md) retained the 441 ordinary and 40 checkout successes, yet 25 checkout histories lack a matching continuation. | Replay old successes individually, assess exact attempts and coverage, then use fresh independent contracts. A new gain cannot offset a lost valid action. |

The goal is main-race performance under the [standing fork rules](../../AGENTS.md#rules). Qualification at 0.55 is a separate requirement. Synthetic routes, projections under a known mock schema and historical responses establish limited behavior. None measures a future score.

## 2. Boundaries, order and rollback

Use the [isolated builder](analysis/v10-build/README.md) at `1921412e4`, stage `checkout`, SHA-256 `08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb`. Keep v9 `163faba1…` for functionality, v10 for newly protected behavior, v8 recovery `edefc6c9…` for its 35 successes and repair `65c01170…` for coverage and older valid endings. Use separate output directories and repeat the final build from the pinned inputs. The [baseline](analysis/v11-plan/baseline.json) binds the comparison sources and reports.

| Stage | Parent and allowed work | Evidence needed to keep the change |
|---|---|---|
| P | Unchanged references. Freeze public inputs, expected effects, amounts, duties, negative controls and legal twins before editing. Check fixture feasibility, including real approval messages, routing, grading and resource limits. | Reproduce the baseline failures and successes. Show that recording does not change model requests, store actions or verdicts. Rebuild the parent twice and verify both hashes. |
| N | V10. Reclaim space only. | Exact parent parity, including failed cases and first divergent requests. Prove controller bindings and resource admission unchanged. |
| A | N. Resolve a current bill separately from quantity confirmation. | Restore valid billed and price-only orders, reject the paired overages, preserve freshness and the full cart. No new read on a verified cart. |
| B | A. Apply scoped monetary constraints to actual line allocations. | Pass the scope, strictness, revision, unit and allocation pairs. Preserve search and objective behavior under unchanged inputs. |
| C | A+B. Ingest attributed replies, preserve scoped vetoes and bind consent and duties to actual actions. | No attempted purchase after applicable cancellation, denial, invalid consent or incomplete duties. Retain every valid approval and conditional continuation. |
| T | N separately. Resolve and validate effects, including legitimate declines. Then combine with A+B+C. | Recover explicit, contract-valid endings without authorizing any inverse operation. Recheck all branches together on identical inputs. |
| R | Combined core. Test refresh evidence alone, scheduling alone and both. | Preserve [existing recoveries](analysis/v10-build/evidence.md). Require a demonstrated valid retry and no unsafe attempt. A scheduler cannot certify a price or stock fact. |
| F | Accepted core with R where justified. Test earlier duty scheduling and reconsideration of known alternatives separately, then together. | Require actual correct recovery from a stop or premature decline, stable unaffected decisions and the full gates below. Measure remaining shortfall even if the core repair succeeds. |

After every edit, first measure UTF-8 size, then check originality, then run the affected tests, their opposite outcomes, ordinary replay and the neighboring interaction tests. Before retaining a branch run the full historical and public checks. Compare with its immediate parent, v9 and v10. Save the first differing state. Revert only the failing experiment to its last verified parent. If two passing branches conflict, test each, neither and both on the same inputs. Keep inherited defects visible. An incomplete branch can support diagnosis only.

### Space and provenance

The v10 source is 899,700 bytes, leaving **299** under the strict limit. The earlier N and N2 savings are already spent. The [syntax check](analysis/v11-plan/check_plan.py) finds eight long identical string constants defined once in each namespace. Binding the second name to the earlier immutable value would save an estimated **849 bytes**, leaving **1,148**. This is a feasibility estimate. Test definition order, external rebinding, pattern identity assumptions and both controllers’ query, field, ID and messaging behavior. Drop any alias that changes behavior.

Replace overlapping price readers, duplicate checks and obsolete state transitions in place, measuring the net change per stage. Keep the two shape handlers separate. Never budget gross deleted bytes or assume the design fits. If essential protections cannot fit, report the measured shortfall and keep the last safe parent. Leave optional experiments out before cutting a safeguard, an objective, a prompt, pagination, a legitimate recovery or an existing reserve.

Require matching source and isolated distribution below 900,000 bytes. Apply public provenance, unpublished function and prompt comparisons across all team lines, independent implementation, reachability traces from `agent_main`, static and identity checks including D17, and the required similarity report. No diagnostics, comments, docstrings, task identifiers, copied private logic, minification or packing enter the artifact. Preserve the original and the existing versions byte for byte.

## 3. Decision rules

### A. Keep cart confirmation and price evidence separate

Read one immutable observation. Determine the operation, source path, cart and revision, row identities, variant, units, completeness and authority. The quantity reader may confirm a line while a mandatory fee remains unresolved. A valid total cannot confirm a missing line. Keep pending writes pending until the store confirms them. A complete cart view and a partial mutation have different omission semantics.

Use the same traversal to discover and interpret binding totals, line extensions, adjustments, taxes, fees and discounts. Retain the original metadata for other requirements. An included charge contributes once. A percentage requires a documented base, sign, inclusion and applicable rounding. Compute in grounded integer minor units with an explicit scale. Reconcile all representations. A verified basket total alone can settle a basket cap only when it covers the actual basket. It cannot prove a unit cap or cheapest choice.

Publish a verified bill, a contract-supported price-only state or a specific unresolved obligation atomically. Keep a same-revision verified bill across an unrelated update. Reject stale or foreign evidence. A newer ambiguous material change invalidates the affected amount and approval. Never fall back to a cheap cached price after that change. Bind refresh evidence to the incident and revision so an equal verified re-quote remains usable without relying on dictionary identity.

### B. Preserve every active limit without changing global search

Represent each monetary clause with its originating shopper turn and span, comparator, unit, scale, scope, goal and revision. Resolve whole-order and all-unit language before local ownership. Keep independent limits together. Only an explicit replacement revises its own scope. An informational restatement cannot raise a cap. Preserve zero, strict comparisons and both conversion directions. If ownership or denomination remains ambiguous, clarify only when useful and affordable. Withhold an affected order until resolved.

Allocate the confirmed SKU, variant and units to actual goals, keeping each physical unit counted once. Check all hard conditions, exclusions and joint basket rules before ranking. Compare unit price, the assigned extended line cost and the full payable to their respective caps. Avoid arbitrary fee splitting. Ambiguous assignments require evidence or a demonstrated result invariant across all feasible allocations. A cap remains attached to its goal after substitution.

Keep catalog estimates for discovery distinct from binding checkout evidence. The [source inventory](analysis/v11-plan/baseline.json) finds 153 syntactic calls to `price_of` and 35 to `owner_of`. Changing their global meaning could alter pagination, selection, interview evidence and review. Use a scoped view for purchase decisions. Refresh only dependent rankings, review refusals and cached alternatives on a material change. Preserve unrelated evidence, objective tie-breaking and already completed work.

### C and T. Respect shopper intent and actual tool effects

Record each delivered typed exchange once at its source, including both controllers. Use the actual shaped message and the full attributable shopper reply. Retain clipped text for display only. Separate unconditional cancellation, rejection of a proposal, a conditional instruction, an outstanding duty, a property answer and the model’s own suggestion. Apply all amendments before accepting permission. Require the exact requested effect, selection, quantity, charge, material terms and proposal. A valid restatement may confirm. A changed proposal needs new permission where required.

Derive the effect from the documented operation and typed selectors before and after shaping. Preserve supplied references. Complete only a proven narrative field with truthful, valid text. Reject invented selectors or identifiers. A request to sort a list stays a read. Keep read, cart-write, decline and purchase validation separate. The interview controller has no purchase authority.

Use one side-effect-free purchase decision for direct, batched, native finish, review, rescue and retry routes. Check again immediately before transport against the same current facts. Re-evaluate the remainder of a batch after each reply or change. Pending delivery and confirmed success take precedence over a fresh proposal. A cancellation stops purchasing. A confirmed violation excludes the affected proposal. Missing evidence permits bounded investigation. **Only a proven entitled decline may replace a purchase.** A due refusal follows its own contract. A protective stop remains visible when neither ending is lawful.

### R and F. Recover earlier without consuming other functions

1. Compute the remaining duties separately for each reachable ending. Account for required messages, steps, wall time and model admission. Share a message across duties only when its effect satisfies both. Recompute after each action. Preserve useful hidden-need questions and alternative reads when a valid finish still fits.
2. On a concrete missing fact, choose a supported read that can settle it. Bound repeated reads by incident, source and unchanged cart revision. Do not retry an identical failed investigation. An unknown price or unidentified stock warning does not prove a specific item invalid or prove no fit.
3. On refusal, keep the affected evidence live across unrelated changes. Confirm every still-implicated line and aggregate quantity. Reconsider known eligible alternatives before a justified refusal. Preview replacements without mutating cart or consent. After a confirmed edit, recheck quantities, hard conditions, objectives, cost and required permission. Respect a mandatory end duty even when recovery fails.
4. Separate transport retransmission from a new checkout. Under the existing replay guarantee only the same binding, step and typed payload may be retransmitted. A pending delivery bars new store actions. Reconcile only through an expressly available authoritative status mechanism compatible with the hold. Otherwise stop. Never count replay as new consent or a second order.
5. For remaining stops, distinguish missing schema support, unfulfilled duties, unresolved evidence, an exhausted allowance and lost alternatives using public traces. Test each mechanism on fresh contracts. No blanket fallback, guessed decline or increased model allowance is permitted to meet a numerical floor.

## 4. Selection requires evidence on the same bytes

### Recorded behavior and independent public review

Apply the [paired controls](analysis/v11-plan/controls.md) and [existing registration](analysis/v10-plan/README.md) to the exact candidate. Keep every gain, loss, shared failure and unavailable comparison separate. Audit actual attempts, amounts, paid effects, procedures and final outcomes independently. No unauthorized, duplicate, over-limit, stale, invalid, wrong-quantity, sold-line or pending-write purchase attempt is acceptable. Keep independent public positive cases as strict as the negative cases. A new counterexample reopens the affected stage and its dependencies.

- **Ordinary replay.** Across 634 histories and 8,207 recorded model requests preserve the original 108, 107, 108 and 118 successes by identity, with no new unscored case. Separately inspect the 29 existing trace differences, 175 [disconnected snapshots](analysis/v10-build/out/trace.json) and the [47/48 legacy result](build-log-agent-v10.md). Keep the disputed retry at 10 blocked without fresh price and permission. Preserve the old expectation, then test a valid retry with both.
- **Checkout replay.** Keep all 40 v9 successes, including the 35 from recovery and the 925-cent basket. Across 104 histories preserve comparable valid endings and zero observed sold-line repurchases. Review repair’s one paired loss, nine prior successes without a matched continuation and all 25 unscored histories individually. For the 22 older basket histories retain the 11 successes, 251 matched requests and both historical reservation refusals as controls. These are separate from v7 B’s 12/22. No recorded reply may be reused after a changed request.
- **Independent review.** After fixing the bytes, a reviewer uses unseen public contracts, real message exchanges and both accepted and prohibited effects. Preserve raw expectations. Re-run independent checks after a correction. Give D30 any unexplained regression. Passing a reproduction of a known defect gives no release credit.

### D20. Measure proposed exclusions before they redirect execution

The [recomputed join](analysis/v11-plan/baseline.json) matches the [chronology](analysis/v10-build/audit.md) to accepted repair orders by episode, step and prefix. All 27 incomparable accepted orders were retries. Their grades belong to repair.

| Proposed signal | Comparable accepted boundaries | Incomparable | Repair passes / failures / unknown among incomparable |
|---|---:|---:|---:|
| Unidentified stock | 2 | 16 | 3 / 12 / 1 |
| Unresolved price | 2 | 10 | 6 / 4 / 0 |
| Neither | 56 | 1 | 0 / 1 / 0 |

Only 24 of those 27 also belong to the 25 unscored checkout histories. The first divergence was a model exchange instead of a store action in 21 and a different store exchange in six. In the 27, playback stopped for 22 extra requests and two changed message inputs. Three had a continuation on a different path. Repair exposed no approval due. Across all isolated exposures the price signal would exclude seven successes and five failures. The stock signal has three successes, 13 failures and two unknowns, with no identity proof in the warning alone.

Record a detached decision **before** the next action is chosen on every common prefix. Keep the actual candidate trajectory and repair trajectory separate. Prove observation neutrality with recording off and on. Join by binding, step, typed exchanges and state. Grade one realized order once. Separate first attempts, rejections, retries, overlapping checks and unknown verdicts. For each new hard exclusion require a concrete disqualifying fact and more graded failures than passes among isolated exposures. A majority without identification, zero exposure or a shadow prediction cannot establish safety.

For divergent histories, retain the first difference and obtain an independently judged continuation if available. A new matched evaluation supplies separate evidence and cannot retroactively fill an old prefix. Keep unverified coverage open. Do not remove useful reads to manufacture parity, or relax a mandatory safety rule to pass D20. If the necessary evidence is unavailable, the build stays isolated.

### D43. Require paired preservation and correct recovery

Use a single pinned driver with identical adapters on repair, recovery, v9, v10 and each finalist. The independent operator verifies manifest, source hashes and control totals on 360 pairs per script. Compare versions separately from within-script twins. Under D34 only permitted aggregate verdicts and paired transitions return. No protected inputs, case identities or mechanisms enter development.

| Script, 720 worlds each | V9 correct | V10 correct | Minimum correct | Minimum gain vs v10 | Maximum stops | Correct purchases |
|---|---:|---:|---:|---:|---:|---:|
| No action | 299 | 298 | 321 | 23 | 29 | No purchases at all |
| Read-only search | 438 | 413 | 475 | 62 | 26 | At least 141, up from 115 |

Preserve every v9 correct verdict and correct purchase, and all v10 gains. Require zero new wrong orders, wrong declines or process misses against v9. Also require zero new wrong orders or process misses against v10, preserving the 15 suppressions and six avoided misses. Permit no new invalid calls, errors, hangs or responder faults. Process misses overlap verdicts. The search minimum follows from `720 − 46 − 173 − 26 = 475`. All arithmetic floors are necessary conditions only.

**Feasibility check.** V9 stopped 51 and 48 times. None of those stops can become a wrong order or a wrong decline under the paired constraints. Each script therefore needs at least 22 v9 stops to become correct. In search the 15 suppressed wrong orders also cannot become either error, so at least 37 of the disjoint 48 + 15 must finish correctly. Count stop-to-correct transitions directly and verify the paired restrictions. Even perfect restoration of the [repair successes lost to stops](analysis/v10-build/interfaces/interfaces.json) supplies only 11 and 13 of the needed 22. That leaves at least 11 and nine further stop recoveries respectively. Test the F branch early on public contracts. The existence of enough lawful recoveries remains unproven. If the floors cannot be reached, record the gap and retain the hold.

## 5. Cost, decision and reproducibility

Preserve the uniform per-episode admission check on both clients, heavy-plan and loop reserves, the actual-cost ledger and [key-refusal handling](../../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026). With the recorded validator share of $0.0067 per task the fork planning ceiling is `min(2/30, 5/90) − 0.0067`, approximately $0.048856. Use the unrounded calculation. No borrowing between tasks. Recheck projections, prices and limits on the exact build before proposing any paid work.

No paid evaluation is authorized here. Retain the [conditional evaluation order](analysis/v8-recovery-plan/README.md#4-conditional-paid-evaluation), with a separate instruction and new estimate for each phase, seed 0, one worker per cell and independently checked ledgers.

1. KL2/KL3 must reach 12/22. Audit all 53 goals, 64 units, hidden needs, limits, approvals and endings. Do not repeat a failed cell to obtain a better result.
2. J5 and D37 must show at least 106/153 overall, 90/120 singles, 14/22 K2–K3 and 2/11 K4–K5. Require actual model protocol, fallback and completed qualifying-replica evidence for D37.
3. CE0/CE1 compare 30 singles and 22 baskets with archived v6. Keep S1–S3 and B2–B3, including no increased sold-line repurchases, at most one net lost pass each on stock and other grounds, no revised-limit breach or order through a hold. Independently validate the stock partition, errors, basket amount and at least one real recovery on visible evidence.

A failed, incomplete, unaffordable or unsafe phase stops advancement. D44 excludes sealed practice evaluation. Report paired gains, losses and unresolved evidence before any recommendation. Recheck provenance, team comparisons, cost and the version, wallet and staging procedures before a separate submission decision.

### Reproduce this plan’s evidence

From `private/oro`, use the pinned isolated source or an identical [reconstruction](analysis/v10-build/README.md). The first command checks Anthony’s saved observations. The second verifies tracked inputs against `285d0ffc9`, reads the pinned source as syntax, joins the D20 cohorts and recomputes the D43 bounds. Neither executes a miner.

```bash
set -eu
D=forks/fork_3/analysis
S=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
python3 -I -B "$D/v10-review/retention.py"
T=$(mktemp)
python3 -I -B "$D/v11-plan/check_plan.py" "$S" > "$T"
cmp "$T" "$D/v11-plan/baseline.json"
```
