# Wesley remediation implementation record

Date: 2026-12-03. This record describes the shared implementation following
the [W1–W16 decisions](wesley-review-decisions.md) and
[C1–C8 reply assessment](wesley-reply-assessment.md). The earlier audit
outputs remain historical evidence of `b7d8c6c`; they are not specifications
requiring the old defects to remain.

The implementation is an experimental development candidate. Offline
regressions establish the behavior of synthetic inputs and scripted
transports. They do not measure race performance, real provider latency,
hidden-needs recall, or completion rates on ordinary live tool contracts.

## Scope and preserved development bases

There are three submission families and no additional miners. The selected
v1 development baselines under `miners/*/baselines/v1/agent.py` and
`miners/baselines.json` remain unchanged. Current bundles retain their
family's development-baseline identity and remain candidates; a rebuild does
not promote them. Historical winners remain research donors, not replacement
development bases, and their downloaded sources are unchanged.

The implementation belongs to [mining_runtime.py](../mining_runtime.py),
[decision_support.py](../decision_support.py),
[strategy_engine.py](../strategy_engine.py),
[profile_support.py](../profile_support.py), and the existing clarification
ledger. The builder includes these shared modules in each standalone source.
No fixed product-kind/property/unit lookup table was added.

| Family | Preserved policy |
|---|---|
| `single_precision` | Verification-first work order, three-product sampling guidance, five-step refresh interval when dependencies permit. |
| `multi_optimizer` | Comparison-first work order, four-product guidance, three-step interval, and extra priority for request-derived comparison questions. |
| `mixed_adaptive` | Refresh/question-first work order, five-product guidance, two-step interval, and the same required-process reserves. |

Sampling targets are clamped to the available steps and are planner guidance,
not evidence of eligibility or complete inventory coverage. All three
families use the same hard eligibility, authority, freshness, cost and
procedure gates.

## W1–W16 implementation map

| Finding | Implemented behavior and limits |
|---|---|
| W1 | `PlanValidationError` identifies the field path, reason and expected shape. Critical patches are validated transactionally; malformed actual store changes are quarantined. Explicitly registered unresolved revisions persist independently of later patches. Invalid advisory work, labels and notes can be isolated without discarding valid critical state. Refresh passes the detailed failure into bounded repair. After repeated initial failures, one schema-derived search using the actual query is possible only when the conservative bootstrap checks permit it; procedural requests do not bypass duties. There is no fabricated complete plan, product id, question or purchase fallback. |
| W2 | `DecisionEvidence` records discovered hits separately from opened offers. Named item intent, checked membership, earlier pending hits, exact result ids and scoped coverage participate in decline and objective proof. A narrower empty query cannot erase earlier hits. Count/continuation fields alone cannot prove relevant inventory exhaustion. |
| W3 | Original requirement intent is retained separately from its observed binding. Initially unobserved fields remain unbound. A correction requires a matching structured authority record or a fresh answer to the runtime-authored binding question; value coincidence and token overlap do not authorize a new property. Dependent proofs and approval are invalidated. Automatic successful rebinding is bounded per stable intent revision. |
| W4 | An exact single-field answer can revise its own value. Other revisions/withdrawals require fresh scoped authority for the actual decision tuple. Ambiguous genuine revisions remain pending across omitted patches, including protected-rule revisions; returning to the old value is not a way to forget them. Incidental substrings, negation and unrelated replies do not grant authority. |
| W5 | Canonical decision fingerprints separate requirement/procedure meaning from citation text. A cosmetic quote/source refresh does not alone lose approval. Changed quantities, selected facts, request meaning, cost, duties or exact approval actions still invalidate dependent approval. |
| W6 | Typed rule comparison canonicalizes equivalent finite numeric representations and documented defaults. Real changes, currency distinctions, preference order and booleans remain distinct. Protected-rule replacement/correction now has an explicit provenance protocol; merely quoting a number is insufficient. |
| W7 | The ranking engine distinguishes pending purchase eligibility from a competitor's ability to improve the selected objective. Pruning needs current comparable values or supported optimistic bounds, with the actual item/quantity and lexicographic/Pareto semantics. It never makes that competitor eligible and never supplies missing inventory coverage. Selected lines still pass every cart gate. |
| W8 | Work can declare source, candidate, requirement and cart dependencies. Referenced changes invalidate queued arguments, including required work. Explicit independent discovery can survive unrelated observations. Unannotated optional work retains alternatives semantics. The controlled eight-action case retains 2/3/4 initial-plus-interval planner calls; this is not a universal call cap. |
| W9 | Metadata telemetry records context/payload sizes, model, phase, output budget, timeouts, elapsed time, retries and terminal outcome. Raw request/observation content is excluded. Context removes uncited history and duplicate presentations before refusing an oversized essential view; stored/cited evidence is not silently truncated. Truly oversized essential evidence can still leave the episode unresolved. Timing adequacy remains unmeasured. |
| W10 | Environment recovery uses the inspected idempotent session contract: at most three deliveries of the identical session/step/action envelope. Structured permanent errors stop recovery. The local step and observation advance only after one matched valid result; returned step/binding mismatches are rejected. An unresolved envelope is never replaced with another action. |
| W11 | Actor inference receives bounded retry/replanning recovery instead of stopping after its first failed pair. There are at most three consecutive actor recovery cycles, subject to the existing inference/time limits. New shopper evidence remains latched; failure does not authorize an old plan to finish. |
| W12 | A descriptive checkout-total noun no longer makes a supported quote read a mutation. Actual order/cart actions and ambiguous mutating names remain gated, including read-like names whose descriptions mutate state. Tests exercise quote compilation, not merely classification. Classification remains conservative schema/text interpretation, not a proof about arbitrary undocumented side effects. |
| W13 | Live profile labels use the profile evidence API, including `@title` and `@description`. Evidence must belong to an actual current opened record; supporting text changes invalidate the label. Labels do not create shopper requirements or membership proofs. |
| W14 | Nested change keys/fields must have typed shapes. A malformed actual change stays pending and quarantines affected evidence rather than becoming character-level scopes, silently disappearing, or clearing stale facts. A valid repair still requires fresh supporting observations before purchase. |
| W15 | Generic literal operators remain exact. Requirement-scoped value resolutions can establish a particular observed/expected relation from actual structured authority; missing semantic overlap remains unknown. Neither a planner literal flag nor an equal inventory value establishes exact-only shopper intent. Semantic passes cannot override other fields, stock, price/unit, budget, quantity, freshness or procedures. |
| W16 | Arbitrary opening data remains environment evidence. An actual supplied `opening_contract.shopper_path` can identify separately sourced shopper content. Otherwise material authority issues can be retained as pending claims and confirmed through a budgeted runtime question. Generic store imperatives receive neither shopper authority nor an unconditional finish veto. |

The regression suites include
[ledger tests](../tests/test_wesley_ledger.py),
[inventory tests](../tests/test_wesley_inventory.py),
[engine tests](../tests/test_wesley_engine.py),
[runner tests](../tests/test_wesley_runner.py),
[catalog tests](../tests/test_wesley_catalog.py),
[evidence-question tests](../tests/test_wesley_evidence_questions.py), and
[generated-candidate tests](../tests/test_wesley_delivery.py).
The [budgeted trace](../tests/test_wesley_budgeted_trace.py) and
[payable-cost tests](../tests/test_wesley_payable.py) cover positive completion
and complete mandatory-charge objectives.

## C1–C8 decisions in the implementation

| Condition | Final behavior |
|---|---|
| C1 | Requested kind and component/use qualifiers are explicit intent. A routing map or provisional store profile cannot prove membership. Named-kind membership uses actual authority or a fresh runtime-authored shopper confirmation; disputed membership remains relevant to coverage. |
| C2 | Authoritative current search-row hard failures and properly scoped unit-price bounds can avoid opening every hit. Hard exclusion can support decline; inability to improve an incumbent cannot. State-level positive proof cases cover supported exclusions and certified suffixes; quote, approval and finish gates remain mandatory. Without a usable certificate or complete inspection, the objective remains unresolved. |
| C3 | The proposed value-occurrence/token algorithm was replaced with evidence-backed binding. Numeric thresholds, excluded values and every `one_of` alternative need not occur in inventory. Coinciding values do not identify a component or property. |
| C4 | Genuine unresolved cross-topic revisions persist. Independent supported answers can compile separately. Missing question allowance leaves dependent outcomes unresolved instead of reviving an old preference. |
| C5 | Interpretation needs sourced authority. A matching inventory value does not make the entire natural-language requirement literal; an exact identifier can remain literal even when absent from inventory. |
| C6 | Independent-work controls, dependent/required invalidation and actual argument freshness are covered. Terminal preflight refreshes, repair calls and transport attempts are separate from the 2/3/4 interval control. |
| C7 | Field-specific repair feedback is implemented alongside the new critical-state shapes. Record-only telemetry is available before any measured comparison. Bootstrap discovery remains bounded and conservative; no live measurement was performed for this change. |
| C8 | Membership, binding and opening questions consume actual message allowance and retain required approval/reapproval and finish reserves. Opening claims keep environment provenance until supported authority or an actual confirmation establishes a separately scoped shopper source. |

## Protocol and authority boundaries

The following fragments illustrate synthetic protocol inputs. They are not
promises about real worlds and must never be added by the miner to a supplied
tool or response.

An environment response certificate is authoritative only at an exact path
listed by the **actual tool function** that produced it:

```json
{"evidence_contract":{"certificate_paths":[["membership"],["scope"]]}}
```

For example, an actual opened response at source `2` might contain:

```json
{"membership":{"kind":"widget","field":"@category","member_values":["Widgets"],"nonmember_values":["Cases"]}}
```

The corresponding plan binding is:

```json
{"membership_evidence":[{"id":"a","sku":"","item":"1","source_id":"2","quote":"membership","authority":{"source_id":"2","path":["membership"]}}]}
```

The actual requested kind/qualifiers, current listing facts and authority
must agree. An arbitrary product JSON object with the same keys is not an
authority certificate. Coverage similarly needs an actual `{kind,
complete_scope:true,tool,args}` record bound to the exact observed call,
reported ids, pagination and earlier pending hits. Exclusions and suffix
bounds require their additional scope, freshness, quantity/unit and variant
guarantees. A payable lower-bound exclusion must expressly include discounts
and basket coupling and exceed the actual comparable budget.
Structured amount units must agree with the certificate's explicit unit;
a parsing default cannot conceal an incompatible unit in the actual value.

**Ordinary live tools may provide none of these extensions.** The miner does
not synthesize certificates from a sort/filter name, a consistent sample,
title word, planner confidence or a count. A plain-tool world can therefore
retain unknown membership/coverage or an unresolved global optimum. This is
an explicit capability limit, not evidence that the store has no valid item.
Structured shopper/contract relations can also supply authority when they
are genuinely present in the input; test-injected contract fixtures do not
establish that live tools supply them.

Source-grounded initial extraction of request meaning, component qualifiers
and objectives remains model-dependent. A quote's presence and a valid shape
do not mechanically prove an arbitrary natural-language interpretation or
that the planner represented every instruction. The deterministic checks
enforce the compiled protocol's authority and scope; they do not supply a
general language-understanding proof.

The budgeted trace tests perform exactly five actual guarded actions in each
family: search 25 hits, open one item, obtain its required complete quote,
ask the exact cart approval, and buy. Both the certificate and quote expire
at step 5, so the test exercises the inclusive boundary within `max_steps=20`.
Without the bound guarantee, the same four-action prefix retains 24 pending
hits and withholds purchase. These are scripted local state traces, not a
model-generated trace, live completion guarantee or provider timing test.

Named membership without such a relation can use an actual supplied message
tool through this proposal:

```json
{"evidence_questions":[{"kind":"membership","id":"a","sku":"","item":"1","tool_name":"AskShopper","args":{"message":"placeholder"},"message_path":["message"]}]}
```

The runtime replaces the placeholder with its own question. Only an explicit
yes/no or boolean reply to the exact bound actual action can establish that
membership relation. Ambiguous replies retain uncertainty. The binding is
checked against current product/intent evidence; already observed, stale or
resolved evidence questions cannot be repeated by the actor. Confirmation
does not establish stock, affordability, coverage or purchase approval.
The membership snapshot includes the exact SKU attributes and units, so a
variant change invalidates a prior answer even when its parent is unchanged.
Answered or stale binding questions are also rejected before execution.

Opening confirmation uses `kind:opening,claim_id` instead. A yes creates
`confirmed_opening:<id>` containing the original quoted statement and actual
response source id; the original opening remains environment data. That
alias can ground the confirmed requirement, but cannot supply a generic
approval completion. A no does not promote the statement. A material pending
claim is not erased by omitting it from a later patch.

Protected-rule updates require an exact structured record in the same actual
fresh shopper source. For an actual response at source `5`:

```json
{"rule":{"field":"budget","value":150,"action":"replace"}}
```

the plan can submit:

```json
{"budget":150,"rule_updates":[{"field":"budget","source_id":"5","quote":"150","authority":{"source_id":"5","path":["rule"]}}]}
```

A plain mention of `150`, an old authority attached to a new reply, or a
`correct` record used as `replace` does not authorize that update. An initial
`rule_corrections` record needs action `correct` and genuine query/contract
provenance; it cannot roll back a later actual replacement. Requirement and
procedure binding/revision records likewise preserve their full decision
tuple and original intent. Arbitrary free-text revisions may require further
confirmation or remain unresolved; the planner cannot manufacture structured
shopper speech to pass these checks.
Persistent unresolved requirement, request-rule and store-change records are
shown explicitly to the planner. Their actual cited sources remain essential
context even when old patch metadata is omitted or overwritten.

## Objectives, cost and conflicts

`objective.kind` distinguishes `attributes`, `unit_price` and
`payable_total`; `scope` distinguishes `item` from `basket`. Unit-price
ordering is not payable-total ordering. Lexicographic order and Pareto
frontiers retain their mathematical meaning, including real ties. Pending
competitors are pruned only by a supported proof that they cannot improve
the selected objective, and keep their pending eligibility status.

For payable objectives, fresh final totals are used when present. With no
voucher, current prices plus complete, scoped mandatory charges can supply
the total without a separate `final_total` field. An unresolved declared
quote cannot become zero charges. With a voucher, a payable objective needs
an actual final total; the objective evaluator does not invent the final
discounted amount. Price-only worlds do not acquire assumed fees.

Joint basket optimization enumerates at most **4,096** combinations after
scoped inventory checks. It supports the implemented payable-total basket
case, using real quantities, seller restrictions, costs and hard constraints.
Unsupported joint objectives, larger proof spaces and unresolved competitive
costs remain unknown. Checking one replacement against a fixed companion is
not a global basket proof. The earlier 120-versus-80 same-seller counterexample
and unit-price-versus-final-total distinction are covered by regressions.

No optimization rule relaxes the selected basket's stock, budget, exact
SKU/quantity/currency, required quote, freshness or procedure checks. The
conservative budget floor `max(computed, observed final)` can block a
discounted price whose relation is not fully supported; it is not a claim
that raw list price bounds all actual world totals. Unknown discounts cannot
justify pruning a competitor.

## Runner, transport and evidence accounting

Work dependencies are `{sources:[ids],candidates:[[id,sku]],requirements:
boolean,cart:boolean}`. Empty dependencies can declare independent discovery;
`requirements:false`/`cart:false` do not override actual referenced arguments
or the common action guards. Required work is not automatically immune to
changed evidence. The 2/3/4 control uses eight independent nonterminal actions,
`max_steps=30`, successful inference and no meaningful changes, repairs or
finish filtering. Other traces can require more planning.

Inference remains bounded by 80 calls and the 270-second episode deadline.
The existing 8-second loop cutoff and finish reserve remain. The finish phase
begins at 60 seconds remaining or `max(3,ceil(max_steps/3))` steps: inference
timeouts are 45/15 seconds, environment timeouts 20/10, planner output limits
5000/2500 tokens and actor limits 2500/1800. These constants are not newly
validated latency recommendations. A planner refresh has two repairs, each
inference call has at most two attempts, and actor outage recovery has at
most three consecutive cycles. Invalid/withheld actions remain bounded.

The model context is capped at 420,000 UTF-8 bytes and the complete payload
at 500,000 bytes. Raw observations stay in local state. Cited/uncompiled
sources are preserved in the model view; uncited history and duplicate views
can be omitted with explicit accounting. An essential view that still does
not fit stops explicitly with uncertainty. Byte counts are not reported as
measured token counts.

Telemetry goes to an optional caller-provided list or stderr, never the
dialogue result. It contains metadata, not request text, arguments or raw
observations. It is capped at 512 ordinary events plus a terminal summary
with an omitted-event count. Real provider latency and completion effects
still require separately authorized measurement.

Environment redelivery uses `post_verbose` structured results where available
and keeps `ProxyClient(max_retries=1)`. It retries only the identical envelope,
at most three deliveries within the remaining deadline. Invalid/quarantined/
finished/budget-exhausted sessions, explicit environment failures and known
permanent statuses stop recovery. A valid response is observed once; step or
binding mismatch never permits a new action. Exhausted delivery recovery
raises an explicit unresolved error. This behavior relies on the inspected
upstream session's cached identical-step/action contract and must not be
generalized to arbitrary mutation endpoints without that contract.

## Final validation and delivery record

The following results bind to the exact final shared-source and candidate
hashes in the validation reports. The local implementation commit includes
this record; its parent is `7235cee`.

- Final implementation commit: the local commit containing this record; use `git log -- notes/wesley-remediation.md`.
- Offline command and environment: `PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests` (Python 3.12.15; exact temporary paths and JUnit arguments recorded in the JSON report).
- Final regression result: **657 passed in 9.39s**.
- Generated-candidate gate tests: **12 passed** within the full suite, importing only the three actual rebuilt development candidates and exercising positive purchase, stock/budget failures and pending store-change gates.
- Delivery verifier/archive verification: `python3 verify_strategy_delivery.py` and `python3 winners/verify_archive.py` both passed; exact rebuilds, source/provenance checks, three unchanged frozen bases, 181 original archive versions and 274 available raw-leader sources verified without executing archive code.
- Source/provenance report: [offline results and source hashes](offline-validation.json), [delivery report](strategy-delivery-validation.json), and [retained output/history](validation/wesley-2026-12-03/README.md).

| Candidate | UTF-8 bytes, strictly below 900,000 | SHA-256 |
|---|---:|---|
| `single_precision` | 261,660 | `6e6aa65a94c37246437f839495e638ea5d9652fe390d2a6c4ba5f8f28b637399` |
| `multi_optimizer` | 261,659 | `694a83c7c365627c7986523d024418fe732140ff6f27d1ca111e133a7ef33095` |
| `mixed_adaptive` | 261,658 | `605a10fde4860efa415fc217d40bd26a08d85202995236a5e8765fb323f8a6d7` |

No practice evaluation, paid inference, live submission, archived winner
execution, baseline promotion or measured performance improvement is claimed
by this record. Historical validation/evidence files remain unchanged.
