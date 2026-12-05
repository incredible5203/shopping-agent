# SINGLE specialization audit of the two current candidates

## Decision

**Single-family specialization is present, but the two files are not yet two
demonstrated competition specialists.** They are independent implementations
of almost the same broad external contract, with a retained preference for
small per-item verification and first satisfactory completion when no optimum
is requested. Neither different architecture nor the large shared safety suite
demonstrates a dominant score in a particular competition class.

The audit reads current `master` at
`5599202efec1eb5f19e9c5d7e77cffa7372ab7c5` through the local Git binding in
[targets.json](single/targets.json). The exact audited
artifacts are S0 `single_precision.verification_fsm.v11`,
`c4a2cd367e1755e7ed8ee2c176e0e268be66197cde860a9e9918f7deec0db144`,
and S1 `single_precision.obligation_graph.v9`,
`5c0712f642519c030f510f4791decd1a1cd223c3ed2521f6b9f9fbeaa6f94392`.
Both match their standalone implementation sources. No miner, test, build,
baseline or earlier evidence changed during this audit.

The requested distinction is between **action policy and measured target
benefit**, rather than simply between program structures. On the controlled
cases below, the two programs usually take the same substantive actions. The
graph's tighter dynamic reserve does produce fewer reads under a short step
budget; that is a concrete policy difference, not evidence of live superiority.

## Historical intent versus the current pair

- [Original family analysis](../strategy-families-ko.md:15) prioritizes product
  retrieval, exact SKU attribute proof and the one objective actually requested.
  Price, stock, quantity and mandatory procedures remain common constraints.
- [Independent SINGLE design](../wesley-round3-decisions.md:160) deliberately
  replaces broad planner/actor work with an FSM, scoped extraction, per-item
  proofs and a separate incumbent comparator. It explicitly says that
  `single` expresses priority, not permission to ignore extra obligations.
- The old shared-engine table in
  [strategy-families-ko.md](../strategy-families-ko.md:67) mentions three versus
  four versus five samples and refresh intervals of five/three/two. Those
  old coefficients are not an accurate description of the six independent
  current controllers. They must not be used as evidence of present-day
  specialization merely because they remain in a historical document.
- [Six-candidate delivery](../six-agent-delivery.md:16) names an FSM primary
  and an obligation-graph alternative. It requires the pair to retain the same
  family purpose, but does not assign six separately measured target niches.
  [Current candidate counts](../miner-branch-counts.md:3) likewise records
  three functional families with two independent options per family.

Thus, independent implementation is satisfied at the architectural level.
The stronger goal of distinct, high-performing per-version competition
specialization was neither fully specified nor experimentally established.

## What actually remains specialized

| Reachable policy | S0: verification FSM | S1: obligation graph | Assessment |
| --- | --- | --- | --- |
| Action authority | Deterministic `run` phases select actions; model returns scoped contracts/facts/replies. | The live `DemandGraph` selects the next unmet dependency; the model does not choose executable actions. | Both retain focused verification architectures, unlike the broad mixed planner. |
| Initial store observations | `run` budgets up to three opened products, with revision-aware category/field evidence. | `plan` schedules an inspection while opened count is below a dynamic, reserve-limited target of three. | Required provisional profiling survives. A three-record target alone is not a measured advantage. |
| Condition work | `condition_order` limits tree questions to unknown useful atoms and sorts by observed distinctions. | Predicate obligations are source/scope bound, but the late unresolved-predicate loop traverses item constraint order. | S0 has a concrete discriminative question-order heuristic; S1 does not yet exploit graph-specific expected benefit for this loop. |
| First satisfactory item | With objective `none`, `optimum_ready` returns once fallback/relations and the ordinary gates pass. | With objective `none`, `optimum` likewise needs no global comparative proof. | Appropriate first-fit behavior survives; neither is forced to optimize price merely because many products exist. |
| Requested ranking | Incumbent ordering, objective-specific single-item non-improving-rival checks; global coverage retained when actually requested. | Its own incumbent/vector test and possible-rival checks, retaining global coverage. | Supports sharp single-criterion tasks, but both still demand evidence necessary for the actual objective. |
| Repeated semantic work | `interpret_listing` caches settled SKU/request/raw-source witnesses while still refreshing current stock/cost. | Separate fact/journal records and refresh proof nodes. | Useful foundations for efficiency, not measured general incremental-update optimality. |
| Non-single obligations | Bounded joint combinations, choice/fallback/relations, seller/voucher cost, revision/procedure and recovery. | Independently implemented equivalent obligations and bounded combinations. | Supporting these is correct; their presence does not itself make the agent improperly generic. The issue is when optional work steals the target task's resources. |

Current source anchors:

- S0 [inspection and condition ordering](../../implementations/single_precision/agent.py:1185),
  [per-SKU checks and settled semantic reuse](../../implementations/single_precision/agent.py:1624),
  [candidate construction](../../implementations/single_precision/agent.py:1837),
  [no-objective and single-incumbent gates](../../implementations/single_precision/agent.py:1900),
  [optional property work](../../implementations/single_precision/agent.py:3650),
  [actual controller order](../../implementations/single_precision/agent.py:4249).
- S1 [dynamic finishing/probe reserve](../../implementations/single_precision/alternate.py:549),
  [independent objective and rival gate](../../implementations/single_precision/alternate.py:1265),
  [optional question ordering](../../implementations/single_precision/alternate.py:2898),
  [graph planning and inspection before optional questions](../../implementations/single_precision/alternate.py:3046),
  [graph execution](../../implementations/single_precision/alternate.py:3237).

## Where generic development has diluted the focus

1. **The pair has largely converged on the same optional action policy.** Both
   sample a few products, ask about distinguishing observed fields even without
   a source hint when resources permit, and then complete. Different control
   structures usually produce the same action allocation in the small matched
   examples below. Architectural independence is not evidence that each version
   concentrates its budget on a different winning mechanism.
2. **Optional hidden-need discovery can precede a fully verified simple order.**
   This is allowed and can be valuable, but both controllers can spend all
   spare questions on distinctions irrelevant to the scripted shopper. The
   rank uses hints, mentions, numeric objective impact, title support and field
   separation; it is not a demonstrated expected score gain or a target-family
   opportunity-cost model. Wholesale removal would lose valid hidden needs.
3. **The proof system is broad while the target advantage is mostly unmeasured.**
   Existing SINGLE tests contain grouped logic, multi-item choice, reference,
   voucher, cart, procedure, revision and recovery contracts. Preserving them
   protects valid work, but passing them does not show lower cost, better recall
   or better precision on explicitly single-attribute competitions.
4. **Known R9 guard regressions invalidate a readiness claim.** The current
   SINGLE monetary guards misread source-owned message/item counts and reject
   the suite-shaped inclusive budget; the
   [R9 assessment](../wesley-six-candidate-r9-assessment.md:29) confirms this
   before environment calls. A specialist unable to enter those ordinary tasks
   cannot be described as ready to dominate its target class. This audit leaves
   those known failures untouched; its simplified requests do not repair them.

The correct response is to add an explicit target-policy objective and its
measurement gate, not to delete safety, Boolean semantics, real revisions,
stockout recovery or approval. These obligations may appear in any competition.

## Controlled traces through the exact current submission files

[Probe source](single/probe.py), [raw JSON](single/probe.json),
[target and harness hashes plus exact command](single/targets.json).
The public proxy class is imported, then each module's client is replaced
before `run_episode`; all inference and environment replies are local scripted
fixtures. No external inference, practice or race action was executed.

The task has one explicit attribute, red, plus the common budget/stock/quantity
rules. Extra fields are arbitrary observed distinctions, and the scripted
shopper says `No preference.` to each. Inference protocols differ internally;
the world, approved-model policy, shopper, step limit and substantive requests
are held fixed. The following counts are offline dispatches, not billed tokens,
latency or measured race scores.

| Case | S0 environment / inference / questions | S1 environment / inference / questions | Actual result |
| --- | --- | --- | --- |
| One product, no comparative objective | 4 / 5 / 0 | 4 / 5 / 0 | Both buy the eligible item after refresh. |
| Eight eligible products, no objective | 6 / 9 / 0 | 6 / 9 / 0 | Both inspect three and buy A; they do not exhaust the catalogue. |
| Same eight, five-step limit | 5 / 7 / 0 | 4 / 5 / 0 | S0 inspects two, S1 one; both preserve refresh and buy safely. |
| Three products, three extraneous distinctions, required approval, 28 steps | 10 / 12 / 4 | 10 / 12 / 4 | Both ask all three optional property questions, then required approval, refresh and buy. |
| Same distinctions/approval, eight-step limit | 7 / 9 / 1 | 6 / 7 / 1 | Both skip optional questions, preserve the approval and finish; S1 samples two instead of three. |
| Eight products, explicitly cheapest | 11 / 19 / 0 | 11 / 19 / 0 | Both inspect all eight and buy H, the actual cheapest. |
| Cheapest requested from top-k/incomplete search | 4 / 9 / 0 | 4 / 9 / 0 | Both leave the task unresolved rather than falsely certifying optimum. |

These observations support first-fit and reserve awareness. They also show a
specific source of optional overhead and substantial within-family policy
overlap. They do not prove that the three optional questions are harmful in
all real tasks: an actual hidden need can make such a question decisive.

## Proposed per-version target policies

The following is a new recommendation, not a claim that two distinct niches
were already implemented or that a historical winning percentage is known.
Keep the requested six filenames and the current independent architectures.

| Candidate | Proposed competitive niche | Budget focus | Distinguishing acceptance evidence |
| --- | --- | --- | --- |
| S0 FSM | Explicit single decisive attribute; exact SKU/specification, exclusion or one clearly stated rank objective in a large catalogue. | Relevant retrieval and direct proof first; reuse settled semantics; stop after a sufficiently profiled verified first fit when there is no comparison duty. Spend optional questions only on a demonstrated unresolved eligibility/meaning or justified hidden-need opportunity. | Fewer redundant detail/extraction/question calls on explicit single-attribute tasks; equal correctness and retrieval recall; prove required optimum when requested. Preserve a decisive rare field and hard safety. |
| S1 obligation graph | A single decisive requirement whose field/value/reference is ambiguous, or a plausible hidden preference where one targeted answer changes eligibility. | Choose the unresolved proof edge with the greatest measured decision impact per actual message/step cost; do not walk unrelated distinguishing fields merely because spare quota exists. Keep fallback and fresh consent as dependent obligations. | Better eventual completion and fewer irrelevant questions than its own current graph on ambiguous-field/hidden-need twins, while matching explicit-task controls and preserving source authority. |

Both policies remain input/evidence driven, without a product-to-property map,
race selector, calendar switch, fixed hidden answer or fabricated currency rule.
Do not silently reclassify S1 as a miniature mixed generalist. Its expensive
clarification should focus on the single decision bottleneck; multi-item duties
still execute when the actual request includes them.

## Necessary next comparison

Repair the confirmed R9 correctness failures first, preserving their independent
controllers. Then compare a frozen common checkpoint with one policy change
at a time under identical tasks, budgets and adapters. Include:

- explicit one-attribute first-fit and single-objective tasks, large noisy
  catalogues, accessory/variant decoys, rare decisive attributes and reordered
  listings/clauses;
- same product kinds with different true hidden needs, no-preference twins,
  ambiguous field/value/reference twins and field-name renamings;
- tight and ample steps/messages, required approval, price/quantity change,
  stockout/reselection and unresolved competitive inventory;
- actual correct completion, attribute precision/recall, objective regret when
  defined, irrelevant questions, repeated inspections/extractions, total steps,
  inference usage and unknown cost as separate outcomes.

No specialization is accepted on aggregate pass count alone. The target cohort
must improve on a declared metric without a represented new hard violation;
cross-family controls retain valid supported behavior. Real-model parsing,
actual price/token bills, latency, hidden-need recall, race weights and
competition scores remain unmeasured in this audit. No current evidence
supports a claim of overwhelming score superiority.
