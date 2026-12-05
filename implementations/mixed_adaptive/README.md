# Mixed adaptive orchestrator

Current source identity: **`mixed_adaptive.orchestrator.v11`**. The latest source changes and checks
are recorded in [the eighth MIXED repair record](../../notes/six-candidate-r8-remediation/mixed.md)
and [the eighth six-candidate delivery record](../../notes/six-candidate-r8-remediation.md).
The checkpoint descriptions and test totals below document earlier revisions.
They do not supersede that current source record.

Standalone build input: `agent.py`. Family: `mixed_adaptive`. Implementation:
`mixed_adaptive.orchestrator.v3`.

This source derives from the preserved 272,012-byte mixed control with SHA-256
`71e26ed46429e72c15c760314adb71fcd1c7466208fa5a94daa3edc67abd4394`.
It retains that family's `LivePlan`, `StrategyEngine`, `DecisionEvidence`,
revisable store profile, procedure graph and planner/actor orchestration. It
does not copy either independent specialist engine or its substantial prompts.
The original control, child registry, README and frozen v1 are preserved by
the repository's separate snapshot/build workflow.

## Repairs and evidence

| Accepted work | Implemented behavior | Focused evidence |
| --- | --- | --- |
| M1/M2 | OpenRouter only; approved `ORO_MINER_MODEL_PIN`; ignore reference `SANDBOX_MODEL`; invalid explicit configuration stops before calls. | Policy checks; actual entrypoint succeeds with an unapproved reference default. |
| M3 | Distinguish explicit rejection, successful missing receipt and indeterminate dispatch. Keep actual reported cost/token metadata; unknown billing suppresses specialists. Every Sonnet HTTP attempt counts toward two. | 429/unknown accounting checks; actual scripted routing traces. |
| M4 / global thinking rule | Generic incompatibility is keyed to the actual wire shape. Wrong served models and observed reasoning retain model-wide quarantine. Explicit OFF controls, two attempts, byte/context/output reserves remain. | Actor 400 falls back while later planning retains Haiku; reasoning on an incomplete choice globally excludes that model. |
| X3 / MA2 | Whole single-answer wrappers and ordinary punctuation; exact proposition binding; compound/conditional replies remain unresolved. Opening confirmation keeps separate shopper provenance. | Ordinary membership positives, conditional/wrapper negatives. |
| X4 / MA1 | Complete unambiguous budget statements use the actual unit. Polite answers can revise their own observed field. Other pending decisions get a bounded target-specific fresh confirmation; explicit No retires only that revision. | Budget and field checks; actual budget revision invalidates old purchase approval and finishes with supported no-fit. |
| X5 | Missing bindings remain local unknowns alongside independent known hard failures. Existing full-intent binding confirmations retain all decision fields. | Unbound-property/known-color-failure case; scoped binding machinery retained with compact text or a diagnostic. |
| X6 | Concise schema-fitting membership/property/binding questions; essential qualifiers are preserved. No fitting representation produces an explicit diagnostic. | 200-character message contract. |
| MA3 | Explicit combined membership-plus-purchase proposition where fixed wording permits; generic approval remains separate. Current quantity, SKU and payable proposal are bound. | Combined one-message positive; generic/compound authority boundaries; exact SKU freshness check. |
| X9 / MO2 | Item-specific guaranteed search scope and distinct per-item proof slots; only comparable objective evidence can prune a non-improving rival before membership questions. Pruning never proves no-fit. | Worse/tied rival pruning; better/unknown-price negatives. |
| Actual scope | Declared complete catalogue interfaces can establish exhaustion without invented certificates. Retain actual totals, cursor/scope bindings and contradiction state; BM25/counts alone remain incomplete. An unfiltered full-catalogue proof survives budget-only changes. | Guaranteed-catalogue versus ordinary-search contrast; actual budget/no-alternative traces. |
| Explicit bounded decline | Optional `decline_scope` binds a real bounded instruction, all exact listed queries and stopping condition, delivered search effort and hard-failed observed candidates. | Actual two-query positive and generic “Nothing found” negative. |
| Procedure phase / identity | Selection/cart/quote/approval stages depend on actual verified evidence. Flexible messages can render exact selected identity, quantity and payable total. Fixed text remains exact; cycles/unsupported stages remain unresolved. | Actual selection message after cart quote; early-stage and unrelated-message negatives. |
| Stockout / errors | Action-local delivered business errors invalidate affected stock/cost/approval, retain alternatives, remove failed cart lines through actual tools and obtain fresh quote/approval. Recheck selected exact SKU stock after approval. Unchanged cart reads preserve approval. | Six actual cart traces: baseline, insertion stockout, quantity shortage, after-approval stockout, definitive order failure and price rise; complete-scope no-alternative decline. |
| Joint quantity / missing capability | Sum allocations for the same product/SKU before stock checks. Missing removal, cart view, approval, money unit or declared charges stays unresolved. | Shared-SKU over-allocation guard; actual missing-capability and unknown-charge negatives. |
| Delivery boundary | At most three identical bound envelopes; transport errors cannot legitimize plausible finished data. An unresolved envelope ends without choosing a different mutation. | Actual transport-error/finished-data negative with three identical attempts. |

The profile remains provisional and category-aware. Product IDs, seller names
and currency are not domain evidence. Observed property distributions steer
optional question priority; profile labels and missing facts never establish
requirements, membership or coverage. Approval and finish reserves still gate
optional work.

## Protocol additions

The existing planner patch protocol remains the main interface. New optional
records are described in the standalone planner prompt:

- `coverage_evidence_by_item` / `decline_evidence_by_item` preserve separate
  requested-item proofs. Actual acquisition roles may bind item, continuation,
  continuation-argument and response-scope paths.
- `evidence_questions.kind=membership_approval` binds one permitted combined
  proposition to a required procedure. Mandatory fixed text forbids rewriting.
- `procedures.phase`, `effect`, `requires_selected_identity` and `fixed_text`
  preserve ordering/effects/content. `procedure_actions.render_selection`
  renders flexible selected-product wording against actual exact lines.
- `decline_scope` supports `mode:bounded_search`, item, actual shopper source
  and quote, exact query actions and `stop:all_listed_queries`. The accepted
  narrow forms declare quoted query strings or an explicit numeric search
  count. Generic no-fit prose and budgets never create this permission.
- A literal `record_bindings.price_unit` requires `price_unit_source` citing an
  actual contract/environment price-unit declaration; otherwise use observed
  currency/unit fields or literal units in the actual price. The request unit
  is never a missing-record default.

Runtime confirmation records are kept separately from raw shopper sources.
They describe the exact fresh question and response; they do not rewrite an
ordinary reply into purported shopper-supplied JSON.

## Validation and limits

Focused command from `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests/test_mixed_round4_remediation.py
```

The focused suite contains 51 contracts, including 20 actual-entrypoint
scripted-proxy cases. The source must also pass the repository build/model/
preservation validators and the full integration suite before delivery. No
paid inference, practice world, live score, server acceptance or model-quality
claim is made by these tests.

Remaining limits are explicit:

- Arbitrary natural-language semantic equivalence, unusual negation and
  revisions still depend on grounded compilation or a fresh scoped shopper
  confirmation. Supported ordinary forms are not a general language proof.
- A potentially qualifying unobserved BM25 result can keep global cheapest or
  no-fit unresolved. The generic “Nothing found” sentence does not change it.
- The Stage A coupled fixture now demonstrates two item obligations sharing a
  SKU, a postapproval quantity shortage, removal of both lines, a different
  same-seller shared-SKU replacement, an actual voucher quote within budget,
  fresh consent and postapproval stock refresh. This is a scripted behavioral
  case, not exhaustive coverage of every seller/voucher or approval contract.
- The direct exact-SKU guard is tested with a parent-only refresh negative and
  a genuine variant refresh positive; it is separate from integrated cart-SKU
  recovery coverage.
- Removal, current payable evidence, fresh approval, step/message budget and
  unambiguous failed-order delivery are necessary where required. No local
  read reserves stock or controls future external price changes.
- The optional per-query scope/cursor representation supports supplied paths;
  missing guarantees, contradictory pages or unsupported scope stay unknown.
- Decimal inputs outside a conservative exponent magnitude of 10,000 remain
  unknown rather than risking escaping arithmetic overflow.

This is a new development candidate from the mixed baseline architecture,
not an automatically promoted or measured improvement over frozen v1.


## Stage A request semantics and recovery

The active broad orchestrator now extends its own intent/evidence graph;
it does not import either specialist implementation.

- `eligibility_by_item` uses bounded `all`/`any`/`not`/`atom` trees with
  pass/fail/unknown evaluation. Ungrouped hard rules remain conjunctions.
  Cross-field alternatives retain their branches; a withdrawn or softened
  grouped atom needs a grounded grouping update before it can prove eligibility.
- `clauses` records exact Python character spans for the full initial request,
  scope and represented targets. Explicit incomplete/unresolved coverage blocks
  both terminal outcomes. This deterministic ledger detects omissions and repairs uniquely grounded
  mechanical offsets, but does not establish that a natural-language clause was understood.
- `choice_groups` controls selected item cardinality. `fallbacks` requires
  current complete-scope evidence that every earlier tier is unavailable under
  the full hard basket, cost, relation and stock constraints. `relations` checks
  each actual selected line against its selected counterpart or exact reference;
  unknown/stale facts remain unknown. Choice optimum/no-fit checks cover the
  unselected item alternatives too; unsupported objective scopes remain pending.
- Tool result contracts bind actual dotted paths to affirmative supplied tool
  description declarations. Runtime outcome records separate confirmed delivery,
  accepted/refused/unknown business effect and finished state. A literal key named
  `refusal`, inner success flag, seller text or negated shopper declaration does
  not prove an order was refused or create shopper authority. Existing explicit
  recoverable stockout-error controls remain supported. An unknown terminal
  effect blocks another terminal mutation until actual declared reconciliation
  identifies the exact action as not applied. An accepted order/decline with
  `finished:false` also blocks any further terminal or cart mutation while
  allowing actual observations and remaining nonmutating duties.
- Contract-backed nested shopper statements receive separate source records,
  actual parent/path and observed step. Repeated delivered events are deduplicated.
  Exact sourced `transactions` apply atomic scoped requirement add/replace/
  withdrawal/strength, request-rule, procedure and semantic changes. Ordinary
  ambiguous revisions still use bounded exact confirmation. Retirement records
  stop old query text in a later plan from resurrecting a withdrawn condition.
- Explicit recovery phases and actual-interface step/message reserves protect
  cart reconciliation, removal/reselection, current quote, fresh consent,
  postapproval refresh and commit. Rejected proposals are keyed to relevant
  request/offer/cart/payable context, so fresh identical reads cannot restart a
  rejection loop; a real verified revision can permit the same arguments.
- `item_path` binds actual per-line item scope in arguments, cart observations
  and quotes when one physical SKU satisfies multiple distinct item obligations.
  Aggregate physical stock, same seller, vouchers, literal money and hard budget
  remain joint constraints. No quote or projection invents this argument.
- `search_capabilities` reports actual exposed modes and caps/cursors. Optional
  `work.search_mode` changes only one unambiguous schema-supported argument;
  observational count/top-k differences stay a hypothesis. Observed profile and
  request context prioritize actual-field questions without supplying answers.

Focused Stage A and existing controls:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests/test_mixed_semantic_update.py \
  tests/test_mixed_round4_remediation.py tests/test_mining_runtime.py \
  tests/test_independent_family_contracts.py
```

Five new scripted actual-entrypoint positives exercise grouped alternatives,
exactly-one item choice, grounded non-error order refusal, nested budget revision
and coupled shared-SKU/seller/voucher/budget recovery. Adversarial controls cover
unread tail clauses, invented/negated authority, uncertain business effect,
wrong cross-branch decoys, unavailable reference facts, scoped atomic rollback,
retirement, unknown logic and preserved finishing reserves. Natural extraction
and provider inference quality, live performance and unseen interface contracts
remain unmeasured. Unsupported compound relation/objective interpretations keep
uncertainty rather than inventing acceptance or no-fit.

## Current six-candidate repair checkpoint

The repaired primary is `agent.py`, identified as
`mixed_adaptive.orchestrator.v3`. The independently authored transaction
interpreter is `alternate.py`, identified as
`mixed_adaptive.transaction_workflow.v1`; see [ALTERNATE.md](ALTERNATE.md).
The builder publishes those sources as `agent.py` and `agent_v1.py` respectively.
The earlier reviewed v1 is an archived control, not the new alternate source.

The primary retains its broad planner/actor, LivePlan intent graph, observed
store profile and staged procedure engine. It does not import an alternate or a
specialist family. The accepted scopes in the independent Wesley assessment
are implemented as follows:

| Finding | Targeted primary change | New evidence |
| --- | --- | --- |
| F1 | Recover exact offsets from a unique verbatim quote; separate request/clause completeness from inventory completeness; accept canonical runtime-limit/stock/finish targets; expose omitted text/valid target diagnostics. Missing substantive operators also block coverage. | `test_unique_quote_offsets_inventory_namespace_and_runtime_targets`, omitted-tail/target/operator tests |
| F2 | Recognize bounded whole-response consent idioms, ordinary Yes and denial, retaining real conditions/questions/withdrawals. | Four positive real-controller idioms and conditional negatives |
| F3 | Interpret a complete literal same-unit spending statement directly; use plain old-to-new questions, scoped ordinary answers and one bounded simpler retry. Distinguish revision from purchase approval and retain the last real approval reserve. | Direct spending, scoped confirmation, reserve and retry tests |
| F4 | Recognize a literal definite no-order error sentence, preserving declared result-contract refusals. Uncertain/negated receipt failures stay unknown; accepted unfinished orders remain sticky. | Literal-refusal vs unknown real-controller tests; existing declared-refusal and accepted controls |
| F5 | Adapt documented one-unit mutations and reconcile quantity-less cart/quote rows from actual scoped operation/cart evidence. Represent a distinct supplied nonordering finish after an accepted order. | `SingularWorld` real controller, absent-default negative, separate-finish positive |
| F6 | Report a cart-dependent phase with no cart-view capability at compilation; retain valid cartless selection approval. | Cartless capability/selection test |
| F7 | Normalize supported strings only through actual stock bindings and separate availability from numeric quantity/shared stock. | Grounded stock string/quantity matrix |
| F8 | Support additional actual shopper-message descriptions and side-by-side raw product facts. | Four opaque-name message descriptions and raw-fact comparison controls |
| F9 | Use a genuinely shorter exact combined membership/purchase proposition; include bounded advisory diagnostics in model context. Fixed wording stays exact. | Long-title combined question test; context includes `advisory_diagnostics` |
| F10 | Interpret a complete independently quoted sentence separately from a later soft preference; retain real conditions over their clause. | Independent LED clause and conditional negative |

Same-context redundant reads are bounded while actual approval/request/cart
changes permit fresh reads. Finite-identity fallback optimization and a wholesale
planner-prompt rewrite are not claimed: ordinary lower tiers still require
complete relevant scope. The specialist pin still obeys its two-attempt cap.

Additional focused command:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests/test_mixed_v2_remediation.py \
  tests/test_mixed_alternate_contracts.py tests/test_mixed_candidate_parity.py \
  tests/test_mixed_round4_remediation.py tests/test_mixed_semantic_update.py
```

The scripted protocol adapters use the actual supplied request, tool schemas,
shopper replies and environment results. They establish the asserted runtime
contracts, not natural-language extraction accuracy, live score, paid latency,
measured cost savings, integrity-detector acceptance or server acceptance.
With insufficient messages to confirm an ambiguous revision and obtain mandatory
purchase approval, pending intent remains pending and buying is blocked.


## Seventh-review repair

The current repair is documented in
[the seventh repair record](../../notes/six-candidate-r7-remediation.md), with
family-specific source ownership, completion and monetary changes, validation
and remaining semantic limits. The primary is revision v10; the independent
alternative is revision v8. These are development candidates derived from the
unchanged frozen v1 base, not a measured improvement or automatic promotion.


## Eighth-review source repair

Register each usable semantic-role question before actual dispatch. Its fresh
Yes resolves only the named source role or optional property, preserving
established requirements, independent residuals, explicit unknowns and refusal
direction. Meaning confirmation never completes purchase approval. The role
ledger binds the original delivered source and spans, exact proposal/field,
current cart identity/SKU/quantity, literal payable unit, requirement revision
and live procedure/completion/recovery state. Stale or compound answers keep
the original debt; one root receives at most one semantic re-ask.

The complete monetary expression is evaluated before its numeric budget operand.
`short of` and `below the ... mark` are strict; complete inclusive, suffix-cap,
negation and minimum operators retain their directions. An unowned monetary
operand or unresolved outer negation cannot default to inclusive equality. A
trailing `limit` or `cap` does not relax a recognised strict operator. Literal
units, exact payable quantities, fresh quotes, cart recovery, final approval,
nonthinking model roles and actual two-dispatch Sonnet cap remain protected.


Registered meaning questions also accept a fully owned explanation such as
`There is no requirement. Please buy it.` Its act must match the original
registered direction and its current cart, unit, cost, quantity and phase.
That answer resolves meaning only; fresh purchase approval remains mandatory.
Extra clauses, compound envelopes and independent original duties stay pending.
Single genuine answer envelopes retain the same existing message-tool contract.

Every financial operand in the authoritative source is considered, including a
second tighter limit or an unsupported comparison with a different amount.
Only the exact grounded voucher discount/threshold span is separately owned;
neighboring budget clauses remain visible. A separately stated financial bound
in another literal unit remains unresolved, while independently scoped product
measurements and quantities retain their own roles. No conversion is invented.
The finite source grammar can still leave unsupported wording unresolved.


Independent and revision reply currency ownership remains literal. The primary's
initial authoritative query payable check alone uses its established normalized
cash labels; this retains complete strictness at that query's boundary. The
alternative retains its literal currency authority. A total-of-message-count
construction remains a quantity, rather than a financial operand.
