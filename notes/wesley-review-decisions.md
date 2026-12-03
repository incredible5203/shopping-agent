# Wesley review: verified findings and remediation decisions

Decision date: 2026-12-03. Status: **remediation implemented and rebuilt**.
The [implementation record](wesley-remediation.md) describes the delivered
behavior, tests, current candidate sizes and remaining semantic limits.
This document preserves the findings and decisions against `b7d8c6c`;
its historical evidence and hashes are not current artifact identifiers.

Reconfirmed after Wesley's reply in `fc01a8f`. The
[reply assessment](wesley-reply-assessment.md) settles C1–C8, including
replacements for the proposed C3/C5 heuristics. The boundaries and batch order
below incorporate those decisions; the reply's proposed algorithms are not
accepted wholesale.

## Scope and evidence

Reviewed inputs:

- [Single precision review](../miners/01_single_precision/REVIEW_Wesley.md)
- [Multi optimizer review](../miners/02_multi_optimizer/REVIEW_Wesley.md)
- [Mixed adaptive review](../miners/03_mixed_adaptive/REVIEW_Wesley.md)
- [Wesley's confirmation and conditions C1–C8](wesley-review-decisions-reply.md)

The reviews were added in `6ad7517` and merged as
`7c3bb94d45a2f5f4090e9889c6a7375fe126a0b1`. The previous audit concerned
`5e7da36`; its remediation commit was `b7d8c6c`. Wesley's W1–W16 sections
are identical across the three reviews. Family sections change their
priorities and interpretations; they do not represent 48 separate defects.

The generated bundles have the same normalized AST except `BUILD_FAMILY`.
Shared fixes belong in `mining_runtime.py`, `strategy_engine.py`,
`profile_support.py` and, where needed, `clarification.py`, followed by
`prepare_miners.py`. Preserve all frozen `baselines/v1/agent.py` files and
the [baseline manifest](../miners/baselines.json).

| Reviewed candidate at `b7d8c6c` | UTF-8 bytes | SHA-256 |
|---|---:|---|
| single_precision | 172,791 | `5d9dd54e8eec4f53ad5ac4d1aa17379c47a750f83fe368a1c9ea56a98f62b572` |
| multi_optimizer | 172,790 | `ee97bcbd16d9af21bd04e289210d1c8403feea3d1098185b5ce558d63e06e481` |
| mixed_adaptive | 172,789 | `1fead359ca03308cc660493427dd9394e23e7a7e0f75125d3143cd419504ea79` |

Independent checks used synthetic offline state and scripted transports.
Reproducible scripts, outputs, historical validation reports and their hashes
are retained in the [evidence directory](review-evidence/wesley-2026-12-03/README.md).
The existing suite re-ran as **344 passed in 4.22s**. No practice evaluation,
paid inference, network request, live submission or archived winner execution
was involved. Severity here describes correctness or completion risk, not
measured race frequency or score impact.

Source line references below describe `b7d8c6c`; generated bundle line numbers
will change on rebuild.

## Decisions on W1–W16

“Confirmed” means the reviewed `b7d8c6c` code exhibits the reported behavior. It does
not mean every proposed fix or impact statement in the review is accepted.

| ID | Verification and decision | Required change |
|---|---|---|
| W1 | Confirmed. Rejecting malformed critical state atomically is correct; returning without actions after two initial failures and giving only an exception class makes recovery ineffective. | Add field-specific repair diagnostics, safe optional normalization and bounded bootstrap recovery. Do not silently drop budgets, quantities, objectives, cost obligations or hard constraints. |
| W2 | Confirmed. Five unopened search hits followed by a narrower zero-result search can authorize decline. The same missing inventory also allows an optimum claim with an unopened competitor. | Track discovered candidates, item/search scope, unresolved membership and coverage. Pending hits must participate in both decline and optimality checks. A zero-result keyword query alone is not inventory exhaustion. |
| W3 | Confirmed. A guessed requirement field cannot be rebound through the ordinary revision protocol. | Separate original shopper intent from observed field binding; add an explicit, evidence-backed binding correction that preserves intent. Do not install guessed field names as complete requirements at step zero. |
| W4 | Confirmed. The exact internal-key substring gate rejects ordinary revisions and can also match incidental substrings. | Bind a fresh revision to the intended requirement using the actual question or purchase proposal and an explicit scoped update. Ambiguous changes require clarification. A requirement id and occurrence of a new value alone are insufficient authority. |
| W5 | Confirmed. Provenance-only requirement/procedure changes can raise the approval floor and discard the current approval. | Compare canonical decision content separately from provenance. Preserve exact action/cart/cost checks and invalidate approval on actual semantic or proposal changes. |
| W6 | Confirmed. JSON text comparison rejects equivalent rule representations. | Canonicalize typed rules before comparing them. Preserve literal currency distinctions, categorical order, list order where meaningful and real numerical changes. |
| W7 | Confirmed. A verified 90-price candidate is blocked by a 95-price competitor with unknown stock. | Exclude only competitors proven unable to improve the requested objective. Keep their purchase eligibility pending; retain coverage and selected-cart verification. Establish objective scope before cost bounds or pruning. |
| W8 | Confirmed for optional queues, with an overstatement in the review. New observations discard all remaining optional work. Required-only queues still use family intervals. | Add dependency-aware queue invalidation. Refresh immediately for meaningful changes; retain independent work and the 5/3/2 family intervals otherwise. |
| W9 | Constants confirmed; latency impact remains unmeasured. An oversized required context can also stop planning locally. | Add context/latency telemetry, explicit context accounting and deadline-aware finish budgets. Select numeric tuning from measurements, not the review's byte-to-token estimate. |
| W10 | The current ambiguous response raises `RuntimeError`. Identical envelope redelivery is idempotent in the inspected validator implementation. | Permit bounded recovery of the identical session/step/action envelope under that contract. Never advance the step, alter arguments or generate another action while the result is unresolved. |
| W11 | Confirmed. Two failed actor transport attempts end the episode without another recovery cycle. | Add bounded actor recovery/replanning within remaining time and inference limits, with explicit unrecoverable-error handling. Do not loop indefinitely until the deadline. |
| W12 | Confirmed. A read description containing “checkout” is classified as mutating. | Align catalog and guard action semantics. Allow supported quote reads; keep genuine or ambiguous mutation tools gated. The problem blocks all purchases only when it removes the required available quote path. |
| W13 | Confirmed. `LivePlan` rejects `@title`/`@description` evidence supported by `StoreProfile`. | Delegate evidence validation to the profile API, document these two roles and retain observed/opened/current-evidence checks. |
| W14 | Confirmed and more serious than the review's Low rating: malformed string scopes can leave stale attributes/sellers usable for purchase. `null` can also throw. | Validate nested change fields and keys before applying critical state. Accept only the documented typed shapes, never malformed scope as global invalidation. |
| W15 | Exact comparison behavior confirmed; the promised semantic “unresolved” path is missing. Universal token matching is not a semantic proof. | Keep literal comparisons exact. Add a scoped natural-language value-resolution state; an unresolved overlapping phrase blocks a decision instead of passing an exclusion. Do not merge values globally or add product synonym tables. |
| W16 | Current authority policy confirmed; actual race opening contents remain unknown. This is a contract decision, not a demonstrated race defect. | Keep generic opening data as environment evidence. Ground a shopper requirement only through contract-established shopper content or a shopper confirmation. Add positive and negative authority tests. |

## Implementation boundaries and acceptance cases

### 1. Discovered inventory, decline and objective proof — W2, W7

Relevant code: [candidate scope](../mining_runtime.py#L597),
[item assessments](../mining_runtime.py#L614),
[decline guard](../mining_runtime.py#L942),
[ranking guard](../mining_runtime.py#L976),
[coverage proof](../mining_runtime.py#L989),
[ranking engine](../strategy_engine.py#L462).

Maintain a discovered-candidate ledger distinct from opened, verified offers.
Record actual ids/SKUs, originating query/filter/page, requested item scope,
pending/excluded/verified state and the evidence supporting exclusion.
An item assignment is not proved by an unrelated product's missing attribute.
An unknown assignment remains pending until supported inclusion/exclusion.
Do not silently remove candidates merely because the planner wants to finish.

C1 adds an explicit requested product kind and a per-item
`member / nonmember / unresolved` predicate. Purchase needs positive
membership; `candidate_items` is a checked projection of that evidence.
A carrying case cannot become the requested widget merely because both are
red. Title/category evidence must support the actual relation; a substring,
invented item id or provisional store-profile label cannot prove membership.
Ambiguous accessory/bundle relations remain pending without fixed kind tables.

A decline requires adequately scoped search coverage and evidence excluding
every relevant discovered candidate. It must not ignore earlier unopened hits.
Even with no earlier hits, an exhausted narrow keyword result set does not
prove that the requested inventory is empty. Preserve unknown scope when the
tool contract and observed query behavior cannot establish completeness.
Apply the same discovered-inventory coverage to best/cheapest claims.

Keep hard infeasibility exclusions separate from optimality pruning. An
eligible but more expensive offer can be irrelevant to the optimum while
still disproving a no-fit decline. C2's decline bound must prove a hard
failure, such as a certified minimum payable cost above the budget.

For an opened pending competitor, distinguish eligibility from its ability
to improve the objective. Permit proof-based pruning only with current,
comparable objective values or certified optimistic bounds for the same
item/SKU/quantity and the declared lexicographic/Pareto semantics. A tied
competitor does not block when any best item is acceptable, but remains
relevant when the request specifies another tie-breaker. A pruned competitor
stays pending in the internal eligibility view.

Final payable cost requires special care. Neither a unit price nor a quote
for a different scope is automatically its lower bound. Discounts, vouchers,
quantities, sellers and shared charges can change the order. The current
`max(computed, final_total)` behavior is a conservative budget rule, not
evidence that a raw list price bounds all actual world totals. Unknown
discounts or basket coupling prohibit that shortcut.

Acceptance cases:

- Five unopened hits plus a narrower zero result: decline blocked.
- Opened A plus unopened B in a claimed complete result set: optimum blocked
  unless B is independently excluded or bounded as unable to improve it.
- No hits plus a merely narrow keyword query: decline remains unresolved.
  A contract-supported exhaustive relevant inventory can prove genuine zero.
- A=90 verified; B=95 with unknown stock: A allowed for an otherwise proved
  minimum unit-price objective. B=85 or an unknown objective still blocks.
- Incomparable units, unknown discounts, relevant stale prices or a requested
  tie-breaker cannot be pruned away. All chosen lines still pass hard
  constraints, stock, budget, current cost and approval gates.

C2 also requires positive action-budget traces: a complete hard-failing
inventory can decline; current authoritative search-row negatives may
exclude without granting eligibility; a contract-supported global ordering
can bound unopened alternatives. An enum name or consistent sample is not
that proof. Bind objective, units, quantity, SKU, scope, pagination/tail,
freshness and applicable discounts/coupling. A 25-hit, 20-step fixture with
a certified suffix can finish through search, one prefix inspection, required
quote, approval and buy in five actions. Without such evidence, stay
unresolved. Full future acceptance cases and the corrected 27/28-action
all-open arithmetic are in the reply assessment.

Two additional objective gaps were independently reproduced:

| Audit addition | Observation | Required boundary |
|---|---|---|
| A1: unit price versus payable total | With manually supplied `criteria=[{@price,min}]`, A has unit price 90/final total 110 and B has 95/95. The current guard accepts A and rejects B. This is consistent with unit-price ranking, but does not implement a cheapest-final-total request. No model mapping failure was measured. | Represent the actual objective and its item/line/basket scope explicitly. Use fresh scoped totals for payable-cost ranking. Never compile “cheapest final total” to unit price and claim equivalence. |
| A2: local replacement versus joint basket optimum | For two items requiring one seller, X costs 60+60=120 and Y costs 40+40=80. Both baskets are feasible. Replacing just one X line with Y violates the seller rule, so the current per-line guard accepts X as locally best even though Y is cheaper. | For an explicit global basket objective, require a bounded joint-search/optimality proof. If unsupported or unfinished, retain the global objective as unresolved. Per-item replacement checks cannot certify it. |

These are correctness boundaries for explicit requests. General joint basket
optimization can remain a later implementation, but the current candidate
must not claim to satisfy that objective with independent replacement tests.
The new inventory ledger, objective model and pruning proof must be designed
together; fixing W7 by ignoring unknown candidates would worsen W2.

### 2. Planner recovery and typed patches — W1, W11, W14

Relevant code: [patch validation](../mining_runtime.py#L156),
[refresh recovery](../mining_runtime.py#L1109),
[actor failure](../mining_runtime.py#L1164).

Classify fields by decision impact, not whether the JSON schema calls them
optional. Work suggestions, labels and notes can be isolated and discarded
with named warnings. Requirements, procedures, protected request rules,
objective bindings, cost obligations and change scopes are critical state.
Exact approval bindings and tool roles are critical too. Their failure must
retain the last valid state and leave the affected plan
unresolved; arbitrary partial application is unsafe.

Treat an allowed optional `null` as absence only when it cannot erase a known
obligation. For example, an unspecified money unit must not become an assumed
currency, and unspecified quantities must not become one. Normalize a numeric
representation only when its interpretation is unambiguous and grounded.
Unsupported operators, directions or voucher shapes require explicit repair;
they must not be silently converted into weaker requirements.

Repair feedback must identify the exact field/record and sanitized reason,
including `TypeError` paths that currently lack useful validation messages.
Under C7, this diagnostic work belongs in batch 1 before new critical shapes,
for example `changes[0].fields: expected array of strings`.
After repeated initial failures, permit only independently classified,
schema-valid nonterminal discovery with an incomplete requirement plan, then
recompile from observed fields. If no such safe action exists, return a
bounded explicit failure. Do not fabricate a complete plan to enable action.

Actor recovery must have a finite consecutive-failure limit and backoff as
well as the existing 80-call/270-second limits. Keep new shopper evidence
latched until a valid compilation; a transport recovery cannot clear it.

W14 has a reproduced safety consequence: `fields="color"` and
`fields="@seller"` leave the old corresponding fact usable and allow a buy,
whereas the correctly typed arrays block it as stale. A malformed change
scope must keep affected facts unresolved and must not be accepted as a list
of characters. Do not silently drop a real change or consume its event as
processed before a valid scope is compiled. Keep it pending or quarantine
the affected evidence conservatively. This belongs with the first
correctness fixes.

Acceptance cases include every malformed shape in W1, malformed change keys
and fields, a valid critical update next to bad optional metadata, recovery
from an unavailable actor, and repeated failure stopping without an order.
Keep the existing atomicity and malformed-critical-patch regressions.

### 3. Intent binding, revisions and semantic comparison — W3, W4, W15

Relevant code: [revision permissions](../mining_runtime.py#L209),
[requirement installation](../mining_runtime.py#L244),
[literal comparison](../strategy_engine.py#L391).

Keep the original shopper quote and logical requirement identity separate
from the observed field/value binding. At bootstrap, an unobserved field
stays unbound and `requirements_complete` stays false. Correcting a mistaken
binding must cite a current opened record for that item and preserve id,
item, operator, value, unit, hardness and the original shopper intent.
Rebinding cannot choose a convenient unrelated field. Invalidate affected
proofs and approval whenever a decision-relevant binding changes.

C3's proposed value-occurrence/token rule is replaced. Mechanically validate
scope, current field evidence and unchanged intent, then require a supported
intent-to-field relation from structured request/contract evidence, an
established binding or a scoped shopper confirmation. Matching observed
values or units cannot prove component/property identity. Range thresholds,
excluded values and all `one_of` alternatives need not occur in inventory.
Allow one successful automatic rebinding per stable intent revision; later
rebinding requires contract/shopper reauthorization. Failed validation is
bounded repair, not a successful rebind; exhaustion leaves unknown state.

For ordinary shopper revisions, require a fresh actual message and a
requirement-specific update linked to the question or described purchase
proposal. Preserve operator/unit/hardness unless separately authorized.
An internal field key need not appear verbatim in shopper language.
Conversely, an id and the word “blue” alone do not prove which of several
fields the shopper changed. Handle negation, multiple items sharing the
same value, incidental substrings and unrelated property replies. Ambiguous
or revoked requirements remain pending until clarified; omitting the update
from the next patch must not revive a revoked old preference.

Two current counterexamples make W4 a correctness priority as well as a
completion issue. An unrelated “Thanks for your message” can authorize
withdrawing an `age >= 18` condition through `age` inside `message`, after
which an age-8 product passes. Separately, a rejected blue revision followed
by a patch omitting that revision clears the diagnostic and permits the old
red choice. Both behaviors must be blocked. W3's lack of a binding correction
does not imply that an explicit authorized withdrawal followed by a new
requirement is impossible; that is a separate shopper-intent revision.

Do not fix liveness by dropping all diagnostics. Retain structured,
requirement-scoped unresolved revision state. Both purchase and a decline
that relies on it remain blocked until resolved; independent discovery and
clarification can proceed.

C4 includes explicit revisions within replies to another question: apply a
supported size answer independently while retaining an unresolved color
revision and its source/possible targets. Topic mismatch alone is not a
permanent authority ban. Negated changes and mere mentions are not adopted
revisions. Clarification preserves approval/reapproval and finish reserves;
an omitted patch cannot revive the superseded choice.

Keep the generic literal `eq`/`ne`/`one_of` contract unchanged. For values
compiled from natural-language intent, add explicit unresolved/resolved value
bindings scoped to the requirement and actual observed value. A differing
token-subset phrase such as “black”/“Jet Black” may flag unresolved meaning;
it must never by itself establish equality, inequality or permission to buy.
Resolve through current evidence or shopper clarification, with provenance.
Literal codes/enums remain exact, and unrelated values must not all become
unknown. `one_of` retains three-valued logic: a proven match passes, otherwise
an unresolved member keeps the result unknown.

C5 prohibits a planner flag from choosing exact interpretation, and also
rejects inventory equality as that authority. Seeing exact `black` alongside
`Jet Black` does not settle a natural-language black exclusion; an explicitly
exact identifier remains literal even when absent from inventory. Require
sourced request/contract semantics or confirmation, scoped to the comparison.
Use the applicable normalization contract and keep unresolved relations from
authorizing a dependent finish.

Acceptance cases:

- A guessed `colour` binding can be corrected to observed `color` without
  changing the red requirement; an unrelated observed `finish` cannot
  silently replace it. A requirement for a red handle cannot become a
  requirement for a red body merely because both fields are observed.
- “Actually make it blue instead” after a proposal with one unambiguous color
  target can revise that value. A multi-item or multi-field ambiguous reply
  triggers clarification. A finish-only answer without an explicit supported
  color revision cannot change color.
- Internal `size` inside “oversized” and `age` inside “message” grant no
  revision authority. A partial reply cannot withdraw another hard condition.
- A natural-language exclusion of black with observed “Jet Black” remains
  unresolved before meaning is established. Exact literal identifiers,
  explicit enum matches, numeric ranges and unit checks retain their behavior.

### 4. Semantic revisions and approval freshness — W5, W6

Relevant code: [approval floors](../mining_runtime.py#L294),
[procedure revisions](../mining_runtime.py#L326),
[protected rules](../mining_runtime.py#L330),
[completion checks](../mining_runtime.py#L421).

Canonical decision fingerprints must include requirement id/item/field/op/
value/unit/hardness and reference/reference-field bindings. Procedure
fingerprints include identifier, dependencies, steps, questions, required,
terminal, repeat-on-change and outcome scope. Preserve the separate exact
procedure action/proposal binding. Source ids and quote text belong to
provenance and must not alone invalidate an otherwise identical approval.
Still reject forged or missing provenance.

Normalize finite numbers through `Decimal`, fill documented defaults and
normalize unit typography consistently with the existing literal-unit
contract. Do not alias `$` to `USD`, reorder lexicographic criteria or
categorical preferences, coerce booleans to numbers, or collapse real changes.

Acceptance cases: 100 versus 100.0 and omitted/default empty criterion order
are equivalent; a changed budget, criterion order, reference, quantity,
selected offer, quote total, duty or approval message is not. A same-step
approval with merely refreshed citations remains complete; an approval for
cart A never authorizes B. Retain side-effect-free guard regression tests.

### 5. Queue, context and transport — W8, W9, W10

Relevant code: [context](../mining_runtime.py#L1056),
[timeouts](../mining_runtime.py#L1083),
[environment call](../mining_runtime.py#L1208),
[queue invalidation](../mining_runtime.py#L1220).

The independent runner probe used eight distinct reads. An optional queue
caused **8 planner calls for 8 actions in every family**. With the same reads
marked required, the counts were **2/3/4** for single/multi/mixed. Wesley's
9-for-8 observation depends on its scripted trace; the broader call-volume
concern holds, but “the intervals no longer do anything” is too broad.

Associate queued work with its evidence dependencies and purpose. A newly
observed product must invalidate alternatives it supersedes; an independent
planned read need not force recompilation. Shopper/cart/relevant price
changes, invalidated action arguments and fresh terminal obligations still
require immediate refresh. Do not restore the old practice of blindly
executing stale optional alternatives, and do not assume required work is
always immune to changes.

C6 adds a controlled eight-independent-optional-action test with
`max_steps=30`, no meaningful changes, no terminal proposal or repairs:
initial plus interval planner calls must be 2/3/4. Terminal preflight calls
are counted separately. Changes to referenced evidence must refresh
immediately, and invalidated arguments never execute, even for required work.

Current unmeasured constants are: 270-second episode deadline; 8-second
cutoff; finish phase at 60 seconds remaining or `max(3, ceil(max_steps/3))`
steps; planner/actor timeout 45 then 15 seconds; environment timeout 20 then
10 seconds; planner output budget 5000 then 2500; actor output budget 2500
then 1800; context cap 420,000 UTF-8 bytes; total payload cap 500,000 bytes;
80 inference calls; two inference attempts per call; two refresh repairs;
eight withheld/invalid actions; 0.25-second first inference backoff.

Record model identity, context size, accounting method, output budget,
planner/actor time, retries, phase and terminal result. Use the actual model's
tokenizer/window when available; otherwise report a conservative size bound
and unknown token count rather than claim that 420 KB equals 100K tokens.
Preserve cited evidence and uncompiled replies; request scoped evidence or
compact structured extracts with source links when they exceed capacity.
No silent truncation of hard constraints or approval evidence is acceptable.
Finishing timeouts must reflect remaining required calls and deadline, with
production p95 tuning deferred until measurement is available. The current
constants have not been proved either adequate or inadequate by real latency.
Under C7, record-only telemetry must precede any measured comparison,
including an intermediate-batch run. This does not authorize a live or paid
evaluation or change timing behavior before evidence supports it.

For transport, the inspected upstream reference is commit
`cded183d1f67b74677a2e5600734a5b1064f9e90`. Its
[session registry](../../../public/oro/subnet/validator/session_registry.py#L339)
locks a session, hashes the actions, caches each successful step, and returns
the cached response only for an identical step/action. The
[proxy route](../../../public/oro/docker/proxy/nginx.conf.template#L112)
reaches this service. This supports a narrowly scoped exception to the
previous no-redelivery policy: recover the same cached outcome, without
performing a new environment action.

Keep `ProxyClient(max_retries=1)` and use an explicit bounded delivery helper
for this session contract: at most three identical delivery attempts within
the deadline, with one local step advancement and one observation ingestion.
Use the transport's structured error result to separate potentially transient
delivery failures from known permanent/session errors.
Check session binding, positive expected step, response shape and returned
step when supplied. A known invalid/quarantined/finalized/budget-exhausted
session cannot be repaired by changing the action or resetting the session.
Without an idempotency contract, retain unresolved outcome instead of blind
mutation retries. Add lost-response-after-commit, finished-step replay,
unchanged-envelope and mismatched-response tests; never mock these as two
separate successful actions.

### 6. Tool and source authority — W12, W13, W16

Relevant code: [tool catalog](../profile_support.py#L330),
[profile evidence](../profile_support.py#L162),
[live labels](../mining_runtime.py#L387),
[opening registration](../mining_runtime.py#L1022).

Use action semantics consistently in catalog and guard. “Returns the final
checkout total” can describe a read; “Checkout this basket” describes a
mutation. A read-like name alone must not override a description that also
places an order or changes a cart. Ambiguous tools remain gated until their
actual contract is established. Confirm that accepted quote reads can supply
valid bound cost evidence, beyond merely passing the tool-role guard.

Allow `@title`/`@description` only for actual opened records with those current
fields. Delegate support checks to `StoreProfile.set_label`; retain snapshots
and invalidation when supporting text changes. Seller, id and currency must
not become semantic domain evidence.

The public reference concatenates opening data into a user prompt; that does
not prove every opening field is shopper speech. The inspected validator
fixture contains only `{"greeting":"hello"}`. Keep the existing environment
authority for arbitrary opening data. If a supplied contract explicitly
identifies shopper content, create a separately scoped shopper source from
that content. Otherwise ask the shopper to confirm apparent requirements
when they matter. Generic product/store text must never gain authority to
withdraw a request or approve a purchase.

C8 charges confirmation against the actual question allowance and preserves
required approval/reapproval and finish reserves. Retain material unknown
opening authority as pending evidence, not an installed shopper requirement;
omission cannot clear it. If no safe confirmation remains, a dependent finish
stays unresolved. Generic store text gains no unconditional terminal veto,
and contract-established shopper content needs no redundant confirmation.

## Family priorities and delivery order

No additional miner family is needed: **three current families, zero new
miners**. These changes repair shared invariants while preserving the existing
policy differences.

| Family | First family-specific emphasis | Preserve |
|---|---|---|
| single_precision | W3 field binding, W15 scoped exclusion uncertainty; W2 search/decline proof | Precise hard constraints, negative/range checks, verification priority, 3-sample guidance, 5-step refresh policy when dependencies permit |
| multi_optimizer | W7 objective proof, A1 payable-cost scope, A2 joint basket boundary; W12 quote access | Request-derived criteria, real ties/Pareto frontier, comparison-field questions, comparison priority, 4-sample guidance, 3-step policy |
| mixed_adaptive | W4 grounded revisions, W5 semantic approval freshness, W14 scoped changes | Requirement/store/cart separation, fresh exact approvals, adaptive work order, 5-sample guidance, 2-step policy |

Implement in these reviewable batches:

1. **Correctness gates and repair feedback:** W1 field-path/reason diagnostics
   before new critical shapes; discovered inventory, positive kind membership
   and budgeted proof paths (C1/C2); objective scope, false decline/false
   optimum prevention and unsupported joint objective block; W4 unauthorized
   withdrawal/pending persistence and W14 typed scope. Record-only W9
   telemetry must be ready before any measured comparison.
2. **Requirement and approval state:** evidence-backed field binding (C3),
   scoped revisions and persistent pending state (C4), sourced value
   interpretation (C5), canonical rule/procedure fingerprints.
3. **Input and tool integration:** remaining validation/recovery, W1 bootstrap
   discovery fallback, quote-read classification, title/description labels,
   and W16/C8 source authority with budgeted opening confirmation.
4. **Completion efficiency:** dependency-aware queues, bounded actor recovery,
   identical-envelope transport recovery, context budgets and C6 queue tests.
5. **Measured tuning:** evaluate actual latency and completion outcomes before
   changing timing constants or claiming a performance improvement. This
   review performed no live or paid measurement.

See the [C1–C8 assessment](wesley-reply-assessment.md) for positive traces,
counterexamples to the proposed heuristics and the acceptance cases required
for each batch. The three family priorities remain unchanged.

Before delivery, add meaningful regressions for each accepted defect and its
negative cases, run the shared suite across all family artifacts, rebuild,
and run `verify_strategy_delivery.py`. Record exact hashes, UTF-8 sizes,
functional conflicts and remaining limitations. Enforce **strictly below
900,000 bytes** per standalone source without compression, encoding or
`exec`/`eval`. Keep historical validation records alongside each new run.
Do not promote a development candidate or claim server acceptance/race gains
from offline checks.

## Corrections to the previous status documents — D1–D10

| Wesley item | Decision |
|---|---|
| D1 | State the exact bounded-repair behavior and W1/W11 limits; “recovery implemented” did not establish reliable completion. |
| D2 | Correct the decline statement: it covered opened candidates only. W2 and unopened optimum coverage remain open. |
| D3 | Eligibility-before-ranking is implemented but over-conservative for provably non-improving pending competitors. Retain eligibility and fix proof scope. |
| D4 | Preserving the old requirement after refusal is not sufficient. Pending revocation/revision must persist and be resolved before a dependent finish. |
| D5 | Describe the optional-queue invalidation cost and qualify the claim that family intervals disappeared. |
| D6 | Retract any implication that ambiguous natural-language value relations already become unresolved automatically. W15 specifies the missing layer. |
| D7 | Record the unmeasured constants above and separate implemented bounds from measured adequacy. |
| D8 | The previous 226-test run **is retrievable from Git** at `5e7da36:notes/offline-validation.json`. Preserve that exact report and the 344-test report; the count increase is 118. These counts do not prove 118 independent defects were fixed. |
| D9 | Label the interim appendix paragraphs in the earlier `REVIEW.md` files as historical and point readers to this current decision record. |
| D10 | Name both the original reviewed commit `5e7da36` and remediation commit `b7d8c6c`; Wesley reviewed the latter. |

Wesley's review text is preserved as the original audit. This document
supersedes earlier claims that these areas were fully remediated. It confirms
what must change and how acceptance will be assessed; it does not mark the
specified changes implemented.
