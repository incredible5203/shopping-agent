# Audit of competition specialization in the six current ORO candidates

Audited at `5599202efec1eb5f19e9c5d7e77cffa7372ab7c5` on `master`.
Status: assessment and proposed direction only. Existing miner sources,
submissions, tests, reviews, archives and build records are unchanged.

## Decision

**The requirement is only partly implemented.** There are three real functional
families and six independently controlled programs. There are not yet six
explicitly assigned and experimentally validated competition specialists.
Dominant target-competition scores have not been established.

The concern about drifting toward general improvement is supported in a
specific sense: recent development and release gates primarily repair shared
source interpretation, money, authority and recovery behavior. The two versions
within a family usually aim at the same broad external contract, without a
separately declared target workload or required measured target benefit.
Their different architectures have been validated more thoroughly than their
competitive specialization. A shared regression pass count cannot fill that gap.

**The three families have not become identical general agents.** SINGLE still
uses focused verification and first-fit behavior when the request permits it;
MULTI has real joint optimization and competitive-candidate reasoning; MIXED
retains broad procedure/change orchestration. There are also real within-pair
resource differences. It would be inaccurate to dismiss these as six renamed
copies, or to assume removing shared safety would restore specialization.

Family source anchors, current hashes, proposed policies and fresh evidence:
[SINGLE](six-candidate-specialization-audit/single.md),
[MULTI](six-candidate-specialization-audit/multi.md),
[MIXED](six-candidate-specialization-audit/mixed.md).

## How the requirement became weaker in the recorded delivery

The historical [family rationale](strategy-families-ko.md:15) assigned:

- SINGLE: retrieve relevant goods and prove the decisive exact property;
- MULTI: preserve all hard conditions, compare the requested priorities and
  solve coupled quantities/seller/voucher/budget choices;
- MIXED: allocate questions/procedures and recover from actual requirement,
  price and stock changes.

The historical sample/refresh coefficients in that document describe the old
shared-engine design. They are not sufficient evidence about the independent
current controllers. Some remain live in X0, while SINGLE and MULTI use their
own controllers. Fixed coefficients would not establish a score advantage even
if every current file used them.

The later [candidate inventory](miner-branch-counts.md:3) explicitly records
**three functional families with two independent options each**. The
[six-file delivery](six-agent-delivery.md:16) distinguishes FSM versus graph,
table versus frontier, and orchestrator versus transaction reducer. It does
not assign six separate competition distributions or score targets. The
[refinement plan](staged-agent-update-and-branch-plan.md:220) requires measured
family benefits, but its final status leaves refinement comparison/integration
unchecked. Subsequent repair records establish represented correctness and
architectural preservation, not completion of that specialization experiment.

The actual source/manifest identities and implementation-history subjects are
bound in [scope.json](six-candidate-specialization-audit/scope.json). Source
growth and distinct ASTs are context, not proof of either strategic value or
runtime waste. Historical winner scores belong to those winners; they were
never measured scores for these six reimplementations.

## Current specialization, candidate by candidate

| Candidate | Real mechanism that remains | Missing specialization evidence or implementation |
| --- | --- | --- |
| S0 `01_single_precision/agent.py` | Verification FSM, decisive-condition ordering, settled per-SKU semantic reuse, first certified fit without an invented price objective | No target-cohort proof of higher decisive-attribute recall/precision or cheaper completion; broad optional-property discovery can precede a ready order. |
| S1 `01_single_precision/agent_v1.py` | Demand graph, evidence dependencies and dynamic finishing reserves; fewer reads in some short-budget controls | Mostly the same optional action policy as S0. Its graph is not yet a demonstrated decision-impact question optimizer or a separately assigned competitive niche. |
| M0 `02_multi_optimizer/agent.py` | Constraint table, competitive pruning, bounded recursive basket search, ordered/Pareto objectives, joint money/quantity constraints | No demonstrated target advantage; optional discovery precedes the first solver decision. Some useful competitive-contender filtering is present. |
| M1 `02_multi_optimizer/agent_v1.py` | Restricted-domain heap frontier, joint compatibility/seller/voucher/SKU propagation and different work limits | Not a validated larger-basket specialist. In a lexicographic price control it asks an extra field question that M0 avoids; frontier architecture alone does not establish a better score. |
| X0 `03_mixed_adaptive/agent.py` | Required work first, then refresh→question→verify→compare→retrieve; observed-field question scheduling, source/dependency graph and staged recovery | No measured benefit of sample/refresh cadence, question ranking or recovery scheduling on a declared mixed cohort. Broad planning can add overhead. |
| X1 `03_mixed_adaptive/agent_v1.py` | Independent one-effect transaction reducer, atomic updates, effect/quote/approval gates and bounded recovery | No separately specified task-policy scheduler or target niche. Observed-store labels lack aggregate confidence/mixed/resampling state and evidence-aware freshness in the reproduced control. |

Supporting many conditions does not itself make a specialist wrongly generic.
Those conditions can appear in its target task. The strategic distinction is
**where it spends optional search, inspection, comparison and question budget**,
how it orders unresolved work, and when its actual goal has been proved.

## Fresh runtime evidence

All inference and store calls are scripted offline. Current generated files
are explicitly imported and their actual runtime entrypoints execute. These
are behavioral/resource controls, not measured provider cost, language accuracy
or competition scores. The final focused records contain 46 episode traces
across overlapping task shapes; that is not 46 independent competition samples.
The separate unchanged MIXED parity selection passed 24 tests.

### A common request across the four specialists

[Matched probe](six-candidate-specialization-audit/compare_specialists.py) and
[full results](six-candidate-specialization-audit/compare-specialists.json)
hold the request, catalog, tools, shopper semantics and budgets fixed. Only the
truthful protocol-specific model adapter differs. Eight goods have one required
red property, common budget/stock/quantity conditions and no approval duty.

| Case | S0 actions / inference | S1 actions / inference | M0 actions / inference | M1 actions / inference |
| --- | --- | --- | --- | --- |
| No comparative objective, 28 steps | 6 / 9 | 6 / 9 | 7 / 5 | 7 / 5 |
| Same request, 5 steps | 5 / 7 | 4 / 5 | 4 / 2 | 4 / 2 |
| Explicit cheapest, 28 steps | 11 / 19 | 11 / 19 | 11 / 9 | 11 / 9 |
| Explicit cheapest, 9 steps | 7 / 14, unresolved | 9 / 18, unresolved | 7 / 7, unresolved | 7 / 7, unresolved |

All first three rows finish correctly. The final row contains safe unresolved
outcomes, not wrong purchases or demonstrated optimality. SINGLE's fewer
environment actions in the first row coexist with more inference dispatches.
This is direct evidence against assuming its name guarantees superior total
resource efficiency. It is not proof that MULTI universally wins SINGLE tasks:
models, extraction errors, prompt sizes, clocks and billing are not measured.

The first local comparison attempt failed in the **reporter**, which expected
a direct order ID rather than the world's supported line-array representation.
Its untouched [stderr](six-candidate-specialization-audit/compare-specialists-first.stderr)
is retained. After correcting that reporter, all 16 final episodes execute
without an entrypoint exception. The failed reporter is not a miner defect.

### Optional work overlaps within the pairs

- In a one-hard-property SINGLE task with three irrelevant observed distinctions
  and required final approval, **both** versions use three optional property
  questions before that approval when the budget is ample. Under a tight
  eight-step budget both suppress them and finish. First-fit/reserve awareness
  survives, but two distinct target strategies are not demonstrated.
- In MULTI's price-ranking control, M0 skips a field distinction on a dominated
  alternative and finishes in five actions/three inference dispatches. M1 asks
  that question and finishes in six/four. Both solve the same-seller coupled
  basket correctly. Neither result assigns their complementary winning niches.
- MIXED's ordinary, insertion-stockout, postapproval-stockout and coupled-cart
  paths finish correctly in both versions. X1 uses one fewer inference request
  on each scripted sequence. The fixture supplies the action proposals, so
  those paths test controller overhead and safety, not independently chosen
  exploration strategies.

An optional question about a distinct observed field can uncover a genuine
hidden need. The controls above do not justify banning those questions. They
show a missing target-specific opportunity-cost rule and comparison: ask when
the possible answer changes a relevant decision or is justified discovery,
rather than spending spare quota merely because another field differs.

### A new X1 profile gap

The [MIXED profile control](six-candidate-specialization-audit/mixed/probe-v2.json)
changes the exact observed field supporting a provisional label. X0 invalidates
the old support and exposes reprofile debt. X1 continues exposing the old label
under the latest listing source while retaining its older label witness. X1
can accept a later explicit relabel, so it has a revision path; it lacks the
automatic evidence-aware invalidation/revalidation and confidence/mixed/unknown
aggregate required for dependable steering.

This does not prove a real product's domain changes whenever an attribute
changes, or demonstrate an unsafe purchase. The confirmed defect is stale
support for advisory strategy guidance. Eligibility must remain independently
proved. This gap belongs in the next repair alongside the already settled
[R9 defects](wesley-six-candidate-r9-assessment.md), without rewriting that
historical assessment.

## Recommended explicit six-slot specialization

The following is a **proposed development contract**, not an assertion that
these niches already exist. Keep the six current filenames and independent
controllers. Define competition strata from actual request/tool/store features,
not product categories, race IDs, validator identity or calendar time. Strata
can overlap; a given task can require multiple mandatory capabilities.

| Candidate | Primary target workload | Optional effort that should distinguish it | Required evidence of benefit |
| --- | --- | --- | --- |
| S0 | Explicit decisive attribute, exclusion or one stated ranking coordinate; noisy/large catalog | Relevant retrieval and direct proof; reuse settled evidence; finish after sufficient initial profiling and a certified fit when no comparison is required | Better target completion or decisive-attribute precision/recall at the same resources; fewer irrelevant reads/questions/extractions. |
| S1 | One decisive field/value/reference is ambiguous or one targeted hidden answer determines eligibility | Graph-selected decision bottleneck and scoped clarification; avoid walking unrelated differing fields | More correct completions per allowed question on ambiguity/hidden-need twins, with explicit-task correctness retained. |
| M0 | Several hard attributes and explicit ordered rankings with modest basket width | Competitive candidate proof, decisive coordinate acquisition, objective-aware suppression of irrelevant optional work | Higher correct ordered-choice completion under a fixed budget; fewer noncompetitive reads and questions. |
| M1 | Coupled multi-item choices, compatibility, shared SKU/seller/voucher/payable or requested Pareto comparisons | Constrained-domain propagation, equivalent-state reuse, sound joint bounds and basket-impact acquisition | Higher exact joint-solution completion on larger coupled domains; fewer expansions, redundant quotes and cart cycles. |
| X0 | Many actual changes, coupled cart state and dense procedural dependencies | Targeted invalidation/recovery chain and unaffected-evidence reuse; avoid redundant whole-plan refresh | Higher valid recovery completion at matched budgets, or fewer redundant calls with unchanged correctness. |
| X1 | Dialogue-heavy hidden preferences and procedures under a small message allowance | Compact transaction effects plus a revisable store profile and question ledger ranked by decision impact | More correctly resolved relevant hidden fields and completed tasks per allowed message; preserve separate approval and explicit-task economy. |

X0's existing dependency machinery makes change-heavy integration a plausible
focus. X1's compact effect protocol is a plausible base for economical dialogue,
but it presently lacks the question/profile machinery needed to claim that
specialization. These are engineering hypotheses requiring paired evidence,
not conclusions that either program has won that niche. If tests favor the
opposite mixed assignment, revise the assignment instead of forcing the table.

S1 remains focused on one decisive proof/answer; X1 must handle interacting
needs and conversation/procedure budgets. M0 and M1 share mathematical modes
where necessary but allocate evidence and computation differently. These are
substantive policy changes, not renamed files or model-only configurations.

## What remains common and must not be pruned for specialization

All six still enforce the complete actual request, AND/OR/NOT and fallback
scope, literal units, quantities, independent duties, fresh final payable and
stock, current SKU/cart state, shopper authority, refusal/withdrawal semantics,
mandatory procedures and exact purchase approval. Optional preference discovery
does not manufacture a customer requirement. A store profile steers acquisition;
it never proves eligibility or a hidden answer.

Specialization may reduce irrelevant **optional** work and scope recomputation.
It may not ignore a second hard attribute, turn unknown into false, invent
global optimality, omit mandatory recovery or buy without fresh consent.
Remove code only when it is demonstrably unreachable under a declared supported
contract or equivalently replaced; preserve its behavioral test. Keep approved
OpenRouter-only nonthinking inference, actual dispatch/cost guards and strict
UTF-8 source size below 900000 bytes. File growth is not a specialization metric.

## Correct the next development and acceptance process

1. **Restore the common correctness floor.** Implement the settled R9 fixes,
   especially SINGLE's startup count/budget regressions, without implicit money
   defaults or label-driven condition erasure. Add X1 profile evidence freshness
   and missing provisional state. Preserve each independent controller and all
   earlier review/evidence bytes. Known input failures cannot be hidden behind
   an easier specialization benchmark.
2. **Freeze six policy contracts before further optional tuning.** For each
   slot name its task-feature cohort, primary benefit metric, costly trade-offs,
   question/search/inspection/stopping policy and hypotheses. Separate mandatory
   correctness fixes from these optional performance changes. A repair's
   generic pass count must not be reported as niche performance improvement.
3. **Implement and compare one targeted policy change at a time.** Use the
   completed common checkpoint as the control. Keep observed-field/role/quote
   scope when caching and pruning. Preserve initial observation-based profiling
   under real reserves; do not substitute a product dictionary or mandatory
   full-catalog exploration for a policy.
4. **Build a six-by-six task-feature evaluation matrix.** Run each candidate on
   every predeclared cohort with matched query/tools/catalogs and step/message
   limits. Separate explicit-only versus hidden-need tasks, stable versus changed
   stock/price/requirements, incomplete versus complete inventory, and independent
   versus coupled objectives. Vary surface forms, domains, decoys and field names
   without changing expected semantics. Keep new unseen evaluation material
   separate until source freeze; the published probes here are development data.
5. **Use native reward only where its contract is available.** Otherwise label
   correct-completion/condition/objective checks as offline proxies, not official
   score. Report target-cohort completion, wrong orders, unsupported declines or
   optimum claims, objective loss where defined, hidden-field resolution,
   recovery completion, steps/messages, actual inference usage, elapsed time
   and reported cost separately. Unknown bills remain unknown. Compare with the
   other five candidates and the pre-change checkpoint, using paired outcomes
   and uncertainty rather than an aggregate over easy generic cases.
6. **Require two acceptance gates.** Common correctness/preservation/model/size
   checks must pass. Separately, each slot needs its declared measured advantage
   in its target cohort, with target regressions and coverage/cost trade-offs
   exposed. Use ablations of question order, competitive acquisition, scoped
   reuse and frontier bounds to investigate the cause. If two versions have no
   demonstrated complementary value, keep that uncertainty visible; do not call
   them six proven specialists merely because both build and pass regressions.

The requested dominant-score objective remains the development goal. These
records do not establish it, and no local architecture distinction can guarantee
it. No live inference, practice race, registration, submission or model change
was performed by this audit.

## Evidence and preservation

Reproduction commands and the reporter correction are in
[commands.md](six-candidate-specialization-audit/commands.md). Current target
hashes/history are in [scope.json](six-candidate-specialization-audit/scope.json).
The final [preservation record](six-candidate-specialization-audit/preservation.json)
authenticates every original tracked path against the starting Git tree;
[manifest.json](six-candidate-specialization-audit/manifest.json) binds all new
records. The public reference remains clean and pinned. Original miner code,
tests, winner archives and prior assessments remain unchanged.
