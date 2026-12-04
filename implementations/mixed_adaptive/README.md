# Mixed adaptive orchestrator v2

Standalone build input: `agent.py`. Family: `mixed_adaptive`. Implementation:
`mixed_adaptive.orchestrator.v2`.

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
- Dynamic multi-item shared-SKU replacement, unusual coupled vouchers/seller
  changes and every before-cart approval variant are not measured by the
  single-item integrated stockout matrix. Joint stock allocation is checked,
  so these paths must not overbuy; unsupported recovery remains unfinished.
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
