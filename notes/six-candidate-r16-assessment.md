# Consolidated assessment of six candidates and three zero-score submissions

This assessment combines Kevin R16, Anthony R16 and Wesley R14 on delivery
`497a90f0`, their separate reviews of the three submitted primaries, and our
earlier investigation at `3ef20eb4`. The proposed next steps are in the
[update plan](six-candidate-r16-update-plan.md); corrections to review claims
are in the [reviewer feedback](kevin-wesley-anthony-r16-feedback.md).

The user owns the final plan. Anthony implements, builds and validates the
approved revision under the [standing workflow](submission-review-workflow.md).
This assessment changes documentation and adds offline evidence only.

## Version boundary

Assessment starts from review-only HEAD
`958cbcdcc0db96b3c7751c439dff188421006930`. All 40 bound inputs and the exact six
candidate hashes are recorded in
[review-inputs.json](six-candidate-r16-assessment/review-inputs.json).

| Slot | Reviewed implementation | File under its family directory | UTF-8 bytes |
|---|---|---|---:|
| S0 | `single_precision.verification_fsm.v19` | `01_single_precision/agent.py` | 403697 |
| S1 | `single_precision.obligation_graph.v17` | `01_single_precision/agent_v1.py` | 329240 |
| M0 | `multi_optimizer.constraint_table.v19` | `02_multi_optimizer/agent.py` | 422361 |
| M1 | `multi_optimizer.basket_frontier.v17` | `02_multi_optimizer/agent_v1.py` | 342341 |
| X0 | `mixed_adaptive.orchestrator.v19` | `03_mixed_adaptive/agent.py` | 563440 |
| X1 | `mixed_adaptive.transaction_workflow.v17` | `03_mixed_adaptive/agent_v1.py` | 293297 |

These are delivery `497a90f0` bytes, built from committed R15-repair sources.
The submitted `free`, `win` and `mind` instead correspond to the operator's
earlier `4520891` local witnesses. Those primary files also say v19 but have
different hashes and sizes. The UUID-to-local-byte association is
operator-reported; a server-uploaded code hash was not released. Neither
latest-primary behavior nor any alternate's score can be inferred directly
from the three submitted results.

## What the zero scores establish

The [original aggregate](submissions/primary-v19-4520891/zero-score-analysis/summary.json)
remains correct. There are 30 distinct tasks, evaluated by two validators for
each of three primaries: 180 observations, all `did_not_finish` with zero
reward. No cart insertion, purchase or decline is visible. API search counts
were misleadingly zero; the table uses the actual released interactions.

| Submitted primary | Observations with zero world steps | Actual world calls | Reported inference calls / failures | Reported inference USD, two runs |
|---|---:|---|---:|---:|
| free / S0 | 58/60 | 3 searches | 127 / 0 | 1.775869100 |
| win / M0 | 58/60 | 6 searches | 120 / 0 | 0.100260810 |
| mind / X0 | 34/60 | 88 searches, 94 details, 15 customer contacts, 3 cart reads | 363 / 20 | 4.198788025 |

The six log-bundle requests returned `ARTIFACT_NOT_FOUND`. Original model
responses, bootstrap/tool descriptions and per-child first-failure diagnostics
were unavailable. Public initial goals are available separately from feedback
whose query field is null.

For SINGLE and MULTI, rejected initial contracts and collection-decoding
failures reproduce the observed zero/search-only patterns. They are confirmed
reachable mechanisms, not proof of the particular live response in every
episode. Aggregate inference counts do not identify each child's calls.

For MIXED, both runs actually report key exhaustion and exit -1, with all
episodes marked `budget_exhausted`. The exact provider error and actual key
allocation were not released. It is not established that all 34 zero-step
children were waiting on their first planner call. The original investigation
already made this distinction; the stronger causal claims in later reviews
need qualification.

Our own review therefore retains the aggregate conclusions but adds three
changes: prioritize newly reproduced unsafe authorization before broadening
completion, distinguish unavailable live causes from synthetic mechanisms,
and replace infeasible budget/logging proposals with contract-compliant work.

## Confirmed defects that must precede completion improvements

| Family | Independently checked finding | Next-update decision |
|---|---|---|
| SINGLE, S0 and S1 | With actual source budget `405 US cents`, a false compiled unit `USD` permits buying at 380 USD. Correct-unit twins stop; no conversion exists. Also present in submitted S0. | New P0: bind amount, operator and literal unit to the same actual source. The model cannot relabel a budget. MULTI rejects the analogous tested case; do not extrapolate this defect to every family. |
| SINGLE, S0 and S1 | A present purchase ban is lost when unrelated `same` is classified as a repeat-order warning. Complete operation counts can be suppressed by unrelated words. Fee-inclusive quote authority also has scoped failures. | Repair source/effect ownership, cardinality and payable authority with positive first-order controls. The present-ban case regressed against `62b7640`. |
| MULTI, M0 and M1 | Omitting an ordered fallback permits purchase of the wrong model while the preferred model is still available. A declared search that also buys is dispatched. | Retain ordered source branches and validate complete effects before calling a purported read. Check actual model/SKU, not just color. |
| MULTI, M0 | `not fussy about colour just the cheapest` loses its genuine objective when the compiled objective is omitted, buying 40 instead of 30. | Bind negation to its actual object; preserve the independent cheapest objective. M1's matched control chooses 30. |
| MULTI M1, MIXED X0/X1 | A meaning-only Yes can erase a real value argument. MIXED fresh replay has 5/8 unsafe X0 and 6/8 unsafe X1 cases; keep-value twins stop. | Only property evidence or an exact named withdrawal resolves that value; purchase permission remains a separate act. |
| MIXED, X0 and X1 | A read row priced 470 conflicts with its event priced 430, but purchase at 470 proceeds under a 459 cap. Current X0 has two unsafe cases, X1 four. | Reconcile every owned witness in the receipt, including non-cart reads. The `view` path regressed; another read path was already unsafe. Invalidate affected quote/approval dependencies until authority resolves the conflict. |

These are offline witnesses, not observed live purchases: the zero-score
submissions never reached purchase. Completion must not be increased by
exposing these paths more often before fixing them.

## Liveness and resource findings

Initial source contracts inconsistently represent message/step limits and
conditional notification. Missing nonmonetary ownership can turn `Total of
3 messages` into a financial operand. However, the claim that boilerplate has
no legal representation is false: grounded before-decline controls compile
30/30, S0 supports steps and M1 already has `max_steps`. The actual MULTI cap
gate accepts 28/30 source budget forms under proper message ownership; an
isolated helper's 30/30 unknown result is not the reachable gate's result.

Observed product acquisition needs path/row/identity ownership, capability
coverage and bounded repair after the first useful observation. Hardcoded
random field names are not a repair. An empty first page must not consume the
only useful binding-repair opportunity. Real continuation tokens need traversal;
query exhaustion still does not prove complete inventory or global optimality.
Tool-declared literal price units may ground the values within their actual
scope; the shopper's unit cannot supply a missing store unit.

Question-scoped indifference, same-condition disclosure tails, natural money
precision answers, duplicate owned fields and exact response-schema authority
remain liveness work. MIXED no-preference counts depend on the adapter: typed
controls complete 5/7 live forms in X0 and 7/7 in X1, while legacy inputs fail
all seven in both. These finite counts are not measured live recall.

MIXED repeatedly sends a large protocol and refreshes full plans, creating
avoidable inference pressure. Per-episode counters do not enforce a shared
run budget. The public interface provides no guaranteed remaining-run-dollar
allocation or coordinator, and submitted agents may not write files. The
feasible plan is bounded native work, compact/delta planning, finishing reserves
and no retry after definitive global exhaustion, with external concurrent
resource evaluation. A global spend guarantee cannot be claimed from local
counters or an invented equal share.

## Adjudication and specialization

The three family inventories contain **72 grouped dispositions**: 24 SINGLE,
28 MULTI and 20 MIXED. Each includes its scope, evidence, remedy or reason for
qualification/rejection, and acceptance requirements:

- [SINGLE assessment](six-candidate-r16-assessment/single/README.md).
- [MULTI assessment](six-candidate-r16-assessment/multi/assessment.md).
- [MIXED assessment](six-candidate-r16-assessment/mixed/README.md).
- [Cross-review decisions C01–C15](six-candidate-r16-assessment/common-decisions.md).

[Plan coverage](six-candidate-r16-assessment/plan-coverage.json) maps every
finding to its proposed work package or retained constraint. A mapped rejected
claim is not an accepted implementation requirement.

No alternate is automatically promoted by reviewer preference or guessed-world
completion. Preserve S0's economical verification state machine, S1's
obligation graph, M0's ordered constraint table, M1's joint basket frontier,
X0's dialogue/evidence orchestration and X1's compact checked transaction
workflow. Shared correctness obligations do not require a shared engine or
one universal question scheduler. All six retain their own native niche gates.

## Verification performed in this assessment

Fresh isolated offline controls include eight audited SINGLE probe groups,
48 MULTI cases plus 90 actual money-scope rows and two unit-mislabel controls,
and 160 MIXED cases. Initial fixture/environment failures are retained and
labelled separately from corrected authoritative outputs. Original reviews,
scripts, outputs, sources, tests, miners, baselines and manifests are unchanged.

The six-candidate manifest check and historical-preservation check pass.
The full implementation suite was **not rerun** for this documentation-only
assessment; prior reported green suites are not a new verification claim.
[Validation](six-candidate-r16-assessment/validation.json) records input/hash,
structure and link checks; [checksums](six-candidate-r16-assessment/checksums.json)
seal the new record. Offline reproduction does not establish real-model
accuracy, a qualifying score or live readiness.
