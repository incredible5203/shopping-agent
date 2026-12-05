# MULTI specialization audit

Assessment checkpoint: `5599202` on `master`. This is a strategy audit, not a
repair, a ranking or a new candidate delivery. No current source, artifact,
test or historical evidence was modified.

## Decision

**MULTI retains a real specialized solver, but the two MULTI slots are not yet
two established competition specialists.** M0 has competitive candidate pruning
and bounded recursive basket construction; M1 has constrained-domain best-first
basket construction. Both can enforce joint quantities, shared physical SKU
stock, seller, voucher, budget, choice and selected-component conditions. This
is more than a name/configuration distinction.

However, both implement essentially the same broad external task contract,
sample up to four products, offer optional observed-property questions before
the first basket decision, and maintain extensive common semantic/recovery
behavior. Different internal algorithms do not establish different target
competition policies or an advantage on the target workload. No reviewed record
here establishes that either slot dominates a corresponding niche, or that
M0/M1 have complementary wins. The requirement for exceptional target scores
is therefore **not yet demonstrated**, rather than disproved by these checks.

## Intended policy versus current code

The original [family rationale](../strategy-families-ko.md:52) distinguished
MULTI by comparison before acquisition/verification/questions, four initial
observations and a three-step planning refresh. The [requirements document](../competition-requirements-and-variants-ko.md:41) kept lexicographic, Pareto
and coupled basket algorithms as distinct modes within one family. It did not
authorize dropping hard requirements or treating every task as price
minimization. Those statements describe the earlier common-engine design;
its `prioritize_work` and planning-refresh constants are not proof that the
independent current controllers preserve that exact ordering.

The later [branch inventory](../miner-branch-counts.md:3) explicitly has three
functional families and two independently implemented candidates per family.
The [six-candidate delivery](../six-agent-delivery.md:20) explains M0/M1 by
constraint-table versus frontier architecture. It defines no separate score
target or task distribution for each slot. This is the documented point where
six independent implementations became the deliverable without six validated
target workloads.

| Policy dimension | M0: `constraint_table.v11` | M1: `basket_frontier.v9` | Assessment |
|---|---|---|---|
| Representation | Predicate/candidate table with pass/fail/unknown evidence | Per-intent domains, event journal and three-valued predicates | Independently implemented; same required external semantics |
| Joint search | Recursive partial-basket pruning; default 4,096 visited nodes | Most-constrained-domain ordering and heap expansion; default 20,000 visited nodes | Real computational difference, not a measured runtime benefit |
| Bound | Narrow declared single-price minimization bound; no guessed separability under voucher/quote coupling | Similar safe single-price bound; queue prioritizes partial subtotal and, in feasibility mode, uncertainty | Neither is a general tight bound for arbitrary coupled payable objectives |
| Competitive acquisition | Prunes provably inferior candidates before membership questions; basket coupling preserves relevant alternatives | Initially reads unresolved offers by item/query provenance, then acquires pending basket facts | M0 has a clearer direct evidence-reduction policy; not equivalent to a proven score advantage |
| Mandatory order | Required presearch procedures and authority before normal searches | Pending changes/authority and presearch duties before normal searches | Common correctness obligations, not specialization drift |
| Optional order | Declared searches, up to four opened products, `clarify_hints`, then `best_basket` | Declared searches, up to four opened products, `optional_preference`, then `frontier` | Both can spend optional work before evaluating a ready basket |
| Optional question scope | Excludes explicit predicate/objective fields; restricts contenders for any active objective | Excludes explicit predicate fields; filters possible dominators only for Pareto | Real policy divergence; neither is a declared separate competition niche |
| Stopping | Feasibility can return first certified basket; optimization requires complete relevant scope and competitive unknown resolution | Same external distinction; bound exhaustion remains unknown | Appropriate correctness, but can leave no result under capped retrieval/work |
| Recovery/finish | Cart reconciliation, fresh stock, cost, exact proposal consent and required procedures | Same obligations through own controller | Retain in every specialization |

Source anchors: M0 [profile/acquisition](../../implementations/multi_optimizer/agent.py:1298),
[comparison/pruning](../../implementations/multi_optimizer/agent.py:1996),
[recursive search](../../implementations/multi_optimizer/agent.py:2060),
[selection and scope](../../implementations/multi_optimizer/agent.py:2103),
[finishing reserves](../../implementations/multi_optimizer/agent.py:2638),
[targeted acquisition](../../implementations/multi_optimizer/agent.py:3238),
[optional questions](../../implementations/multi_optimizer/agent.py:3458),
[actual controller](../../implementations/multi_optimizer/agent.py:3653).
M1 [objective comparison](../../implementations/multi_optimizer/alternate.py:1265),
[frontier](../../implementations/multi_optimizer/alternate.py:1308),
[optional questions](../../implementations/multi_optimizer/alternate.py:2030),
[acquisition](../../implementations/multi_optimizer/alternate.py:2053),
[actual controller](../../implementations/multi_optimizer/alternate.py:2139).
These are reviewed current source bytes, equal to their generated artifacts.

## Fresh actual-entrypoint controls

The [probe](multi/probe_specialization.py) imports the two **generated** files
explicitly and calls their actual `run_episode` with scripted inference and
ordinary store tools. All eight executions met their independent assertions.
Exact hashes, complete action traces, events and requests are retained in
[controls.json](multi/controls.json); [stderr](multi/controls.err) is empty.
The existing fixture's compiled task and listing interpretation are scripted,
so these controls test reachable scheduling/solver behavior, not arbitrary
natural-language extraction quality or real provider latency/cost.

| Same external control | M0 tool actions / inference dispatches | M1 tool actions / inference dispatches | Result |
|---|---:|---:|---|
| One explicit hard property, no optimization; two observed finishes | 6 / 4 | 6 / 4 | Both ask about finish before purchase; both buy after no-preference |
| Cheapest item; finishes differ across winner and dominated item | 5 / 3 | 6 / 4 | Both buy the cheaper item; M1 asks finish, M0 does not |
| Two kinds, same seller, cheapest final total | 8 / 4 | 8 / 4 | Both reject the cheap incompatible seller and buy the feasible same-seller basket |
| Cheapest item with explicitly nonexhaustive BM25 catalogue | 4 / 3 | 4 / 3 | Both stop without buying an unproved optimum |

The first two controls show current shared broad discovery behavior and a real
scheduling difference. They do **not** prove that finish questioning is always
wasteful: an undisclosed hard need could make it valuable in another task. They
do show that M1 has no policy preferring a currently proved lexicographic winner
over extra observed-field discovery in this control. A hidden-needs-focused
competition and an explicit-preference ranking competition should weigh that
tradeoff differently. Current documentation and evaluation do not establish
which is M1's intended target.

Reproduce from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  ORO_PARITY_ARTIFACTS=1 python3 \
  notes/six-candidate-specialization-audit/multi/probe_specialization.py
```

The recorded run redirected stdout/stderr to the two new files above. Do not
overwrite those records for a later run. Exact targets:

| Slot | Bytes | SHA-256 |
|---|---:|---|
| M0 `agent.py` | 288802 | `2fe1010f71dd0b78c21e7fd4dea141a0edb945c7c30e23116cc3f7a3b4823e04` |
| M1 `agent_v1.py` | 203768 | `0fbcecc51b91d0963371092af3bc676938013baee77ca7f614870a38a26b8aa2` |

## What should change in the next strategy plan

The following is a **proposed explicit split**, not a claim that two new niches
are implemented or measured. Keep both names and independent controllers; do
not remove externally required behavior to manufacture separation.

1. **M0: ordered ranking and competitive evidence economy.** Primary target:
   several hard attributes and explicit lexicographic priorities with a modest
   number of logical items. Solve/reassess after the required initial sample
   before optional discovery. Obtain the most decisive missing coordinate of a
   possible winner/dominator, preserving all unknown competitive candidates.
   Cache exact scope/revision equivalences and use admissible bounds only when
   supported. Ask hidden-field questions when observed ambiguity could change
   eligibility or the task explicitly makes discovery material, rather than
   exhausting every differing field ahead of comparison. Target evidence:
   higher valid completion at the same tight tool/message budget, fewer
   noncompetitive reads and optional questions, without lower hard-condition
   correctness or undisclosed-need completion on the protected controls.
2. **M1: coupled basket and nondominated-set proof.** Primary target: multiple
   logical items, choice groups, compatibility, aggregate SKU stock, seller or
   voucher/final-payable coupling and requested Pareto comparisons. Strengthen
   domain propagation, equivalent-state reuse and source-backed joint bounds;
   choose missing observations by their effect on feasible/competitive baskets.
   Keep price-only bounds disabled when coupling invalidates them. Optional
   discovery should address a candidate that can still affect the joint result,
   unless the task demands broader hidden-need discovery. Target evidence:
   higher exact joint-solution completion before the same resource limit,
   fewer expansion/quote/cart cycles, and better completion on larger coupled
   domains while preserving the ordered-ranking controls.

Pareto selection and complete-frontier delivery are different tasks. Both
current engines return unresolved for a requested full-frontier output when
they have no supported delivery action; treating this as implemented
frontier-delivery excellence would be incorrect. Do not buy an arbitrary
member or add an invented output interface to improve a completion count.

Neither niche may weaken Boolean/fallback semantics, literal units, exact
quantity and payable scope, source authority, withdrawal handling, stock
recovery, independent obligations, mandatory messages or fresh final consent.
The independently confirmed [R9 problems](../wesley-six-candidate-r9-assessment/multi.md)
remain unfixed: unknown money relations can prevent compilation, unfamiliar
approval/rejection/fact wording can block useful recovery, and a material
refusal-plus-need can spend scarce messages on unnecessary clarification.
Those defects can suppress both niche scores and must be fixed with the
settled R9 safeguards. They are not reasons to replace each specialized solver
with the mixed orchestrator or to relax the same safety check six ways.

## Acceptance evidence missing today

Use the same held-out task budgets, store/tool contracts and inference policy
for all six candidates. Declare M0's ordered-ranking and M1's coupled-basket
strata in advance from the task semantics, not race IDs or product categories.
Vary attributes, AND/OR/NOT, objective ties, inventory completeness, coupled
costs, quantities, decoys, hidden needs and disturbances independently. Separate
unresolved extraction from search-proof exhaustion and actual wrong orders.
Record target-stratum valid completion/score, its uncertainty, message/step
counts, inference cost/latency and expansion/quote churn. Compare each candidate
to its previous checkpoint and the other five; keep common safety as a gate.
Use paired ablations of optional-question scheduling and competitive
acquisition to test the proposed cause of any improvement. Published probes
and these eight scripts are development controls, not that held-out result.

The present tests prove substantial represented correctness, not a score
frontier. **Retain MULTI as a real family, explicitly assign and measure the two
slot policies before claiming six competition specialists or a dominant score.**
