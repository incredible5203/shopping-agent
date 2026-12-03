# Single precision: independent verification state machine

Implementation identity: `single_precision.verification_fsm.v2`.

`agent.py` is a standalone implementation with one synchronous `agent_main`.
It does not import, wrap, or embed the old `LivePlan`, `StrategyEngine`,
`DecisionEvidence`, family scheduler, or universal planner. The frozen v1
development identity remains provenance; this is a new development candidate,
not an automatically promoted baseline or a measured race improvement.

## Execution and evidence

The deterministic phases are compile, discover, sample, verify, resolve,
quote, approve and commit. Model calls extract a request or one scoped
observation/relation/reply; they do not choose executable actions. The FSM
constructs arguments through actual schema paths and validates them before
delivery. An independent effect check prevents a terminal/cart tool from
bypassing final gates through a model's misleading role label. A read tool
cannot become shopper approval/revision authority merely by being labelled
as a message or reply-bearing procedure.

Each opened product/SKU has current attributes, money unit, stock, price,
seller, source and revision. Parent title/category remain available as source
evidence for a variant; variant offers and attributes never come from the
parent. Every hard condition has pass/fail/unknown independently, so one absent
field does not erase another proven failure. Required quantities and aggregate
stock across shared SKUs are checked separately.

The initial few opened products create revisable category/field evidence,
confidence and unknown/mixed states. Those observations change inspection
order and question priority. Mixed stores balance category coverage;
homogeneous stores prioritize relevant observed structure. This never changes
shopper requirements or establishes eligibility. A bounded optional question
can target an actually observed distinguishing field even without an initial
hint; the answer, no-preference and unresolved outcomes stay property-scoped.

Named-kind and value interpretations cite actual listing paths/quotes and
retain qualifiers and contradictions. Ambiguous values have a precise shopper
question. A plausible intent-to-field relation generates a confirmation
question; matching values alone never rebind a property. Fresh revisions
preserve unrelated conditions, literal units, operators and hardness. An
ambiguous proposed change gets one explicit old/new confirmation attempt.
Unresolved additional conditions remain pending rather than disappearing on
the next approval. A material opening assertion has its own confirmation or
rejection; product metadata never becomes shopper authority automatically.

Required procedures have dependency ordering, exact actions and actual fresh
responses. Fixed approval wording is retained. A flexible approval can combine
membership and purchase only for its exact listing/SKU/quantity/cost snapshot.
Quantity, selected offers, cart, requirements and final cost invalidate dependent
approval. Optional questions preserve the outstanding approval and finish
steps/messages. An absent/null question quota does not manufacture zero.

## Small JSON extraction contracts

Every system prompt starts with one of these task identifiers:

- `single.request`: `complete`, `items`, `rules`, `objective`, `tools`,
  `searches`, `procedures`, optional `clarifications` and `opening_claims`.
  Each item has `id`, actual `kind`/`quote`, `generic`, `quantity` and
  `constraints[{id,field,op,value,unit,hard,quote}]`. Conditions may contain
  `exact` and `reference{id,sku,field}`. Tools contain actual `name`, `role`,
  base `args`, terminal `selectors`, and argument `paths` for query, ID, SKU,
quantity, lines or message. Duties contain `id`, `tool`, exact `args`,
  `when`, dependencies, quote, reply/approval/fixed/repeat flags.
- `single.observe`: `records` contain a raw-result `path` and per-record
  paths such as `id_path`, `attributes_path`, `variants_path` and `sku_path`.
  `coverage` references actual total, continuation and IDs plus the exact
  supplied description guarantee. `cost` references actual basket lines,
  quantity/SKU, final total, unit, charges and validity. Model-created product
  values, charges, validity periods and completeness certificates are unused.
  Paginated enumeration additionally binds the actual tool's `paths.cursor`
  and the response's `coverage.next_path`; optional `args_path` verifies an
  observed scope echo against the actual call.
- `single.relation`: `relations[{item,id,sku,member,preserved_qualifiers,
  contradictions,evidence:[{path,quote}],values:[{condition,actual,expected,
  relation,path,quote}],bindings:[{condition,field,evidence}]}]`. A binding is
  only a question proposal. Evidence remains interpreted, not certified.
- `single.reply`: `answers[{id,answer,quote}]`, `changes[{target,action,value,
  unit,quote}]`, `conditions`, `no_preference`. Targets are a stable condition
  ID, `budget`, `quantity:<item>`, or `new:<item>:<observed-field>`.
  A new-property answer additionally supplies `field`, `op` and `hard`.

Conversions and number formats point into actual records: `conversions[{source,
path,from,to,factor}]`, `number_formats[{source,path}]`; records themselves hold
`{from,to,factor}` or `{decimal_separator,group_separator}`. There are no built-in
product, synonym, unit or locale tables. All source paths are relative to the
actual opening/observation, with record bindings relative to their record.

## Ranking, cost and completeness

Feasible combinations are bounded at 4,096. Objectives include request-derived
lexicographic criteria, unit price, payable total and selection of a Pareto
member. Separate item objectives cannot invent an ordering between items: a
coupled tradeoff without the shopper's priority remains unresolved. Complete
frontier-as-cart requests need an explicit supported cart representation and
currently remain unresolved. Unknown competitive prices/units stay relevant;
proven non-improving rivals can avoid an unnecessary membership question.

Global optimality/no-fit requires current item-scoped coverage. Ordinary
enumeration must explicitly guarantee all products in the relevant scope and
the observed result must reconcile IDs, total and continuation. A BM25/top-k
query never establishes complete inventory. The current enumeration adapter
reconciles actual cursor pages by tool, item and unchanged non-pagination
arguments. It requires a stable total, nonrepeated next cursor and a final
observed union matching that total. Missing cursors, changed scope/count,
unreconciled caps or a store event invalidate completeness. Continuation stays
inside actual schema slots and the remaining time/step reserve. Different item
searches do not prove disjointness by themselves; current nonmembership can.

Current costs are scoped to exact lines, quantities, offers, cart and actual
validity. Final quote acquisition precedes requiring an eligible quoted total.
Unknown, negative or incomparable declared charges, wrong-line echoes,
incomplete totals, or unexplained discounts cannot be hidden behind a number.
Voucher handling preserves fixed/percent scale, strict/non-strict threshold,
cap, eligible SKU subset, seller coupling and `must_apply`. No imaginary fee,
percentage headroom or future price lock is introduced. Product or quote
changes after cart actions force the final gates and required approval again.
No local check controls future external prices after the final observation.

## Inference and validation

OpenRouter is the only provider. The exact approved models and explicit OFF
controls are fixed in `InferenceModelPolicy`. The reference harness's
`SANDBOX_MODEL` does not select a model. An explicit `ORO_MINER_MODEL_PIN` is
validated before client construction and remains a strict single-model pin.
Unsupported providers/pins stop with a clear metadata-only diagnostic.

There are at most 80 inference attempts and 270 seconds per episode, two
attempts per extraction and two specialist HTTP attempts. Definite rejected
requests differ from successful missing-cost responses and indeterminate
dispatches; no missing receipt is called zero cost. Compatibility failures are
task-shape-scoped; wrong served models or observed thinking are quarantined.
Generic 402/403/404 responses alone do not prove model-wide permission scope;
an explicit structured account/model/provider scope can establish it.
Errors, refusals, truncation and reasoning content are never used. Telemetry
contains hashes, actual usage/cost and timing metadata, not shopper text.
The 360,000-byte task cap is retained. Before each selected-model request,
UTF-8 prompt bytes plus protocol overhead form an explicit conservative input
token upper estimate, with actual requested output reserve and a 64,000-token
margin checked against the saved selected-model context size. These estimates
are labelled separately from actual reported usage; evidence is not silently
truncated to make a request fit.

Current fresh rule-revision targets are budget, quantities and individual
conditions. An arbitrary new money-unit, voucher, seller or objective rule
requires a supported typed revision contract; an unsupported target remains
unresolved instead of silently changing the existing rule. A complete-frontier
cart or an interface lacking a real completeness guarantee likewise remains
unresolved. These limits must be distinguished from measured performance.

Offline checks are in `tests/test_single_precision_v2.py` and the independent
external entrypoint suite. Source/generation checks and exact source-size
verification remain the release gates. No paid inference or practice-score
measurement is represented by those tests.
