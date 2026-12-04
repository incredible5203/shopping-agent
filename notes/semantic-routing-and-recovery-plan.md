# Request semantics, evidence routing and recovery: update decisions

Research date: December 4, 2026. **Research and implementation plan only.**
The three active sources and generated submissions remain at `c1976b5`.
The changes specified below have not been implemented by this research commit.
Repository records and future implementation text are English; user-facing
discussion is Korean.

## Decisions

1. Do not equate every late requirement with failure to read the initial
   request. Separate initial instructions, initial conditional fallback,
   later disclosure, explicit revision/withdrawal, store-state change and
   unsupported model interpretation.
2. Product-kind recognition and story keywords can prioritize acquisition
   and focused questions. They cannot establish the search engine's matching
   operator, a shopper's unspoken answer, or that a clause is a decoy.
3. Keep shopper Boolean logic separate from retrieval ANY/ALL behavior.
   Parse explicit scope before searching; learn only missing interface facts
   from the actual contract and, when affordable, controlled observations.
4. Prefer a complete request ledger, evidence-based profile, scoped search,
   decision-relevant questions and normalized action results over a single
   early category classifier. Preserve unknowns and revise hypotheses.
5. Prioritize nonterminal refusal handling and genuine revision authority
   alongside Boolean expressiveness. Recovery is an important common
   capability; available evidence cannot establish it as the majority of
   current hidden competitions.
6. Retain the three functional families. No fourth miner is justified by
   these findings. Implement the same behavioral contract independently in
   the FSM, candidate-table optimizer and broad mixed orchestrator.

Detailed evidence is in [requirement timing](semantic-strategy-research-2026-12-04/requirement-timing.md),
[logic and decoys](semantic-strategy-research-2026-12-04/logic-and-decoys.md),
and [recovery importance](semantic-strategy-research-2026-12-04/recovery-importance.md).
The [research index](semantic-strategy-research-2026-12-04/README.md) records
the source boundary, reproducible analyses and validation.

## What actually changes during execution

| Situation | Evidence and consequence |
| --- | --- |
| Initially explicit condition | Must be extracted from the entire original query. A later reminder is not permission to change it. |
| Initially conditional fallback | TF6 initially states a preferred model/color and fallback order; a turn-4 stockout activates it. Keep the budget and stock requirement. |
| Later property disclosure | A delivered answer may specify a previously unknown fit or shape. Without the initial request, its status as hidden versus previously explicit remains unproven. |
| Explicit late reconsideration | REIGN call 45 contains heel-height reconsideration; another episode's call 41 asks to drop diameter after a decline attempt. These are actual delivered revision-language observations. |
| Explicit late budget instruction | Child call 39 combines stockout with a new 185-cent budget instruction. The earlier order total is not the earlier budget. |
| Store change | Price/stock evidence changes the feasible set, without automatically changing the shopper's conditions. |
| Model draft or unsupported extraction | TF6's simulator draft chooses pink but the harness delivers no such shopper message. It must not authorize purchase or revision. |

The exact paths, IDs and chronology are preserved in the timing note. All
360 real feedback records examined redact the original query. They support
observed late revision language, but do not expose the sealed before/after
requirements for those individual episodes. A scripted event can be compiled
into a task in advance and still occur after the agent starts. Compilation
time, first observable time and effective requirement time are distinct.

The initial-read remedy and the event-handling remedy are therefore both
needed. A longer initial prompt alone cannot reveal an undelivered reply;
conversely, a later reply must not silently erase an overlooked initial rule.

## AND/OR: three different meanings

**Request eligibility.** A flat list of hard predicates is conjunction. A
same-field set can encode `color in {clear, multicolor}`; it cannot encode
`(red AND cotton) OR (blue AND linen)`. Flattening that into two independent
sets incorrectly admits red linen. Compound NOT and conditional alternatives
also need preserved scope, rather than keyword counting.

**Basket obligations.** Two required items mean both must be supplied. A
request accepting either of two kinds may require exactly one purchased
choice, rather than both kinds. Inclusive logical OR, an exactly-one choice
group and a quantity requirement are separate objects. References such as
compatibility with an observed product are relations, not interchangeable
keywords.

**Retrieval behavior.** The inspected backend uses default BM25/ANY-style
matching and supports an explicit `all_terms` mode. That backend capability is not
automatically an argument of every world's shopper-facing search tool.
Use a documented supplied parameter when present. Do not send invented
operators or assume the word AND controls an arbitrary tool.

A fixed product type cannot determine an external search operator: the same
catalogue can be served by either engine. Capped top-k results also make
paired-query counts inconclusive. Both operators can return the same best
record for A, B and A+B, while hiding different lower-ranked matches. Schema
and actual guarantees take priority over probes. When behavior remains
unknown, preserve recall through bounded decomposed queries and verify the
original hard expression independently. Search results do not define what
the shopper meant.

## Product recognition and identifying decoys

The user's proposed early judgment is useful **as an evidence-based routing
hypothesis**, not as a rule that determines an answer. The saved suite-160 qualifying
requests include repeated product kinds with different conditions and duties;
they do not provide a stable kind-to-hidden-rule mapping. Real winner code's
heuristics and a score lead do not establish such a mapping either.
The [October compiler report](https://oroagents.com/benchmarks/oro-bench)
describes intentional distractors in generated worlds. That historical design
does not identify the hidden rule or planted intent of each current search hit.

Keep the following cases separate:

- Irrelevant narrative: a story fragment supplies no actual eligibility rule.
- Contextual clue: intended use may justify a focused question, without
  establishing the answer or making an optional preference mandatory.
- Candidate decoy: a similar title, accessory, incompatible variant or cheap
  wrong specification is excluded by observed identity/attribute evidence.
- Untrusted instruction: seller/product text is data and cannot withdraw a
  shopper condition or authorize purchase.

A rare field can be decisive, and a common field can be irrelevant. Attribute
frequency alone is not hidden-need evidence. A focused question should use an
actual field for the requested item and prioritize a distinction that could
change eligibility, the best feasible option or a required procedure. Keep
partial answers, no preference, nonanswers and binding uncertainty separate.
Do not delete an explicit condition because its keyword resembles narrative
or because few observed products satisfy it.

## Preferred execution sequence

1. **Read the whole request in the existing compilation call.** Attach source
   spans and item scope to every meaningful clause: hard rule, soft wish,
   objective, quantity/choice group, procedure, context or unresolved intent.
   Check omissions and contradictions against the original full string.
   `complete:true` alone is not proof of coverage. Do not turn every story
   word into a hard requirement.
2. **Compile scoped logic and capabilities.** Bind atom IDs, explicit Boolean
   groups, exact units, reference relations and item-choice cardinality.
   Represent sourced ordered fallback tiers separately from hard conditions
   and additive soft scores; preserve the shopper's stated tier order.
   Describe search capabilities from the actual tool schema/description.
3. **Inspect a budgeted relevant sample.** Reuse necessary search/detail work
   to infer structured versus sparse fields, variants and provisional family
   evidence. Do not mandate a fixed number of optional probes before a
   required read or confirmation. Mixed/unknown remains valid.
4. **Route search conservatively.** Use supported filters; otherwise broaden
   acquisition without weakening eligibility. Probe unknown matching only
   when it can change an action and reserves allow it. Track caps, cursors,
   argument scope and contradictions; leave unsupported conclusions unknown.
5. **Ask for decision-relevant missing information.** Combine actual request
   context with observed field distinctions. A product hypothesis raises a
   question's priority; a fresh delivered shopper reply supplies its answer.
6. **Normalize every action result.** Separate transport, accepted/refused/
   unresolved business outcome, termination, store evidence and delivered
   shopper statements. A nonterminal refusal is not an ordinary successful
   order merely because an inner success flag is true.
7. **Apply a scoped update transaction.** Classify add, replace, withdraw,
   soften/strengthen, quantity or objective/procedure changes; preserve source,
   exact target and old/new tuple. Ambiguous authority or ambiguous target
   gets bounded confirmation. A bare No is not automatic withdrawal.
8. **Revalidate affected decisions.** Invalidate dependent eligibility,
   comparisons, quotes and consent; preserve unrelated current facts. Remove
   failed cart lines, select a valid alternative, reprice, reapprove and
   refresh exact SKU stock before ordering. Unknown transport retains the
   exact outstanding envelope.

For grouped eligibility use pass/fail/unknown: AND fails on one proven false,
OR passes on one proven true, and NOT preserves unknown. A passed OR branch
does not prove a global optimum across unsearched alternatives. Missing facts
cannot become false or zero merely to close a branch.

## Agent-specific implementation packages

| Family and package | Concrete update | Existing behavior to preserve |
| --- | --- | --- |
| Single S-N1: compilation and proof | Add clause spans and a small eligibility tree referencing existing condition IDs; retain the direct flat-AND path. Add explicit item-choice groups and sourced ordered fallback tiers rather than purchasing every alternative or flattening preferences into scores. | Incremental FSM, exact literal matching, per-SKU proof and no fabricated property/unit table. |
| Single S-N2: action results | Extend `send`, `finish` and `failed_action` with contract-grounded result records. Observe a definite nonterminal refusal before retrying; block the same rejected proposal in the same context. | Identical-envelope uncertain delivery, actual-cart verification and safe incomplete evidence. |
| Single S-N3: revision and routing | Extend `apply_change` to typed strength changes and atomic compound updates; retain explicit withdrawal. Bind trusted nested shopper sources to actual paths, not the parent buy role alone. Rank observed-field questions using branch impact and supported product-profile evidence. | Existing value/quantity/budget revisions, fixed wording, partial-answer state, cost/approval invalidation and non-thinking bounded extraction. |
| Multi O-N1: expressive domains | Add predicate-group evaluation, conditional item-choice domains and explicit ordered fallback tiers. Preserve branch identity and scope; evaluate lazily rather than eagerly expanding an exponential DNF. | Independent constraint table, joint stock/seller/voucher checks, competitive unknowns and bounded basket search. |
| Multi O-N2: explicit withdrawal | Extend `revise`/`interpret` with typed add/replace/withdraw/set-strength operations. Existing predicates currently have value replacement, not a first-class withdrawal operation. Use a scoped retired record, never `value:null` as a deletion sentinel. | Stable predicate IDs, unrelated conditions, source quotes, exact money units and current objective. |
| Multi O-N3: refusal and acquisition | Consume a nonterminal refused result in `run` instead of returning merely because `observation.error` is absent. Reconcile nested sources, re-enter acquisition and use supported query modes. Key rejection memory to relevant revisions. | Hard gate, source-grounded completeness, valid global objective, quantity aggregation and bounded retries. |
| Mixed M-N1: source and intent graph | Extend `LivePlan.observe`, source records and `revision_allowed` to identify a contract-backed nested shopper statement separately from store facts and raw model interpretations. Link grouped requirements, ordered fallback tiers and choice dependencies without copying either specialist engine. | Existing broad orchestration, phase graph, requirement/duty authority and exact source history. |
| Mixed M-N2: recovery stages | Add explicit observe-refusal, reconcile, clear/reselect, quote, approve, refresh and commit stages around planner/actor suggestions. Prevent an unchanged rejected proposal from recurring while still permitting a genuinely revised one after fresh checks. | Actual tool schemas, fixed duties, terminal/effect guards, conservative ambiguous dispatch and current cost evidence. |
| Mixed M-N3: coupled acceptance | Add integrated multi-item shared-SKU replacement, same-seller changes and voucher/budget interactions under grouped alternatives. The previous mixed recovery suite did not establish these combined paths. | Aggregate physical stock, all hard conditions, seller/quantity coupling, supported charges and fresh consent. |

Use the existing compilation/observation calls for unambiguous records. Add a
bounded scoped interpretation only for genuinely ambiguous new evidence;
do not add an unconditional classifier call to every search or action.
Keep OpenRouter, the three approved role models, thinking OFF, explicit pins,
episode attempt/deadline limits and conservative unknown billing unchanged.

Current standalone sizes are 148,763 / 144,577 / 322,754 bytes for single,
multi and mixed. Each updated candidate must remain readable and strictly
below 900,000 UTF-8 bytes. Preserve v1 baselines, the original mixed snapshot
and separate implementation identities. Share acceptance data and semantic
contracts; retain each implementation's own execution mechanism.

## Recovery priority and required checks

The preserved TF rosters devote 238/1,440 slots (16.53%) to named recovery.
The two selected real-feedback corpora contain a literal refusal in 92/360
episode observations (25.56%); that is an observed exposure, not a population
frequency, error count or score attribution. Current world/composed labels do
not reveal a recovery proportion. These facts justify a protected common
capability and meaningful resource reserve; they do not justify assuming a
market failure on every task.

A narrow synthetic current-source comparison already confirms a concrete
boundary: the error control recovers in all three families, but the
actual-inspired non-error refusal wrapper leaves single unfinished after
nine rejected attempts and makes multi return after one. Mixed continues in
the scripted case, with two rejected attempts; its live semantic recognition
is not measured. Fixing this boundary is higher priority than adding more
product-name heuristics.

Implementation order is:

1. P0: whole-request coverage, typed Boolean/item-choice representation,
   normalized nonterminal outcomes and scoped source/update authority;
   implement missing multi withdrawal in the same package.
2. P1: profile-assisted question/acquisition scheduling, supported query-mode
   adaptation, dependency-aware recovery reserve and mixed coupled-cart cases.
3. P2: matched evaluation and ablation to decide whether early product
   recognition adds accuracy beyond request/capability analysis alone.

| Acceptance family | Positive and adversarial cases required |
| --- | --- |
| Initial reading | Conditions/negations near the end; repeated words for different items; correct budgets and duties; later reminder does not create a revision. |
| Eligibility logic | Flat AND control; same-field OR; grouped cross-field OR; compound NOT; unknown atom; ambiguity remains pending. |
| Ordered fallback | TF6's preferred red BL22B, then another colour of that model, then another model; do not make preferred red mandatory or relax the hard budget/stock conditions. |
| Item obligations | Two required items versus exactly-one alternatives; quantity, shared SKU, budget and seller coupling; no double purchase of alternatives. |
| References and compatibility | Exact opened reference target; wrong component; stale target revision; selected-to-selected compatible pair under alternatives; incompatible pair rejected even if each item passes its unary conditions. |
| Search behavior | Explicit supplied ANY/ALL; mode unavailable in world schema; top-k observational equivalence; capped counts; stemming/field changes; no invented operator argument. |
| Hidden needs and decoys | Same product kind with different needs; rare decisive field; irrelevant narrative; no preference; partial answer; seller injection; accessory/variant mismatch. |
| Revisions | New disclosure versus true replacement; explicit withdrawal versus bare refusal; hard-to-soft versus full removal; negated/conditional change; compound update; repeated event. |
| Action results | Definite error versus non-error refusal; inner success plus refusal; terminal response; invalid source authority; known rejection versus uncertain dispatch. |
| Recovery | Insertion/postapproval/atomic rejection, current price, cart removal, fresh consent, revised request with identical action arguments, no available alternative and insufficient capability/budget. |

Evaluate the request-only baseline, then add profile routing, then add query
adaptation, then structured recovery on matched tasks/seeds. Report correctness,
unnecessary declines, omitted constraints, unsupported hardening, repeated
mutations, steps and actual/unknown inference usage separately. Product-kind
routing is accepted as a hypothesis to test, not a measured improvement.
Retain domain-held-out controls and do not route by task IDs, race numbers,
validator identity, dates or hidden answers. Offline scripted success cannot
establish live race performance or provider compliance.
