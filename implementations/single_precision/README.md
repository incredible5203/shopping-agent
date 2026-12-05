# Single precision: independent verification state machine

Current source identity: **`single_precision.verification_fsm.v9`**. The latest changes and checks are
recorded in [the single remediation record](../../notes/six-candidate-r6-remediation/single.md)
and [the six-candidate delivery record](../../notes/six-candidate-r6-remediation.md).
The checkpoint descriptions and test totals below document earlier revisions;
they do not supersede that current record.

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

Current fresh rule-revision targets include budget, quantities, individual
conditions, explicitly typed objectives and procedures. An arbitrary new money-unit, voucher or seller rule
requires a supported typed revision contract; an unsupported target remains
unresolved instead of silently changing the existing rule. A complete-frontier
cart or an interface lacking a real completeness guarantee likewise remains
unresolved. These limits must be distinguished from measured performance.

Offline checks are in `tests/test_single_precision_v2.py` and the independent
external entrypoint suite. Source/generation checks and exact source-size
verification remain the release gates. No paid inference or practice-score
measurement is represented by those tests.

## Round-four remediation

The December 4 update retains this FSM and frozen development identity. It
repairs the accepted S1–S13 scopes; it does not adopt missing-stock/currency
defaults, trust schema-valid model role labels as shopper authority, weaken
global cheapest/no-fit, normalize literal identifiers, or assume an unpriced
dispatched inference was free.

Observation records are reconciled once before updating a listing. Grounded
model bindings supersede technical fallback paths within that observation, so
an unchanged stock-key reread no longer manufactures two revisions. Membership
uses current listing content; semantic value answers use the exact condition,
actual and expected values. Actual changes still invalidate dependent approval
and cost. Flat-record identity/title/offer bindings are excluded from optional
property questions, and equally discriminating observed fields have a stable
order. New conditions schedule current listings for fresh interpretation.

`single.observe.records[].availability` optionally binds `path`, the full actual
scalar `quote`, `in_stock:boolean`, and an optional actual numeric
`quantity_path`. No absent field becomes availability. An affirmative text
interpretation contradicting a bound false/zero stock fact remains unknown.
`currency_semantics:{unit,quote}` may bind a declaration in the actual tool
description that prices use that unit; negated declarations and missing
declarations cannot fill an absent record currency. Existing source-backed
conversion records remain supported; there is no alias table.

Ordinary buyer/client messaging and incidental purchase words in read-tool
descriptions are classified by actual action semantics. The independent effect
and mutation gates remain. Contractually one-unit `order(id)`, current-cart
argumentless checkout, and full listing search records without a detail tool
have supported shapes. A quantity greater than one is never omitted from a
tool lacking the required quantity semantics. When search is the listing read,
the actual search is repeated to refresh the selected record before purchase.

Definitively delivered business errors invalidate local evidence and preserve
unrelated candidates. Stale opening store IDs are not inspected as listings.
Cart mutation errors require an actual cart view before recovery; uncertain
purchase effects stay unresolved. A recoverable failed order is refreshed and
can select an alternative, without replaying the rejected exact order as a new
purchase. Transport ambiguity still retains its exact outstanding envelope.
Arithmetic failures remain local unknown evidence, and construction has a
defensive outer guard.

Flexible approvals name exact product/SKU, quantity and payable total, with an
ID-only schema-fitting fallback. Fixed wording stays exact. Proposal refusal
is retained without converting every No into permanent product ineligibility;
identical duty retries are bounded. Listing-local unanswered membership does
not block a verified different candidate. Rejected revision proposals are
retired; omitted budget units get an explicit current-unit confirmation.
An actual approval counterquestion cannot become consent through a model's
quoted `answer:true`; the bounded next proposal supplies the factual current
identity/quantity/total and still requires a fresh affirmative reply.
Unresolved property answers receive one value follow-up and remain scoped
pending if still incomplete. Recovery questions use shopper-facing wording.

Conditional words trigger one bounded whole-reply verification rather than an
unconditional lexical veto. The verification extension requires
`conditions_accounted:true`, complete reply quotes, and explicit empty
`conditions`/`changes` before treating suspicious language as unconditional.
Genuine or unresolved conditions stay pending. New soft conditions retain
`hard:false`; literal `exact:true` and existing operator/unit/reference/hardness
are preserved instead of silently rewritten.

Selected stock is read after approval and before purchase. Cart insertion,
approval-time shortage and definitive atomic stockout use removal, fresh
selection/cost and reapproval. Logical allocations sharing one product/SKU are
summed into exact physical cart, quote and order quantities. Removing the last
unavailable line can reacquire invalidated coverage before a sound no-fit.
Missing removal/quote/approval capacity prevents a stale purchase. A last read
does not promise future availability or create an atomic reservation guarantee.

Global single-item no-fit includes known payable budget infeasibility.
Retrieval may broaden a request-derived keyword phrase to the actual compiled
kind, then use at most two source-grounded refinement rounds via optional
`single.search`. No refinement creates coverage. Optional top-level
`decline_scope:{quote,queries:[{item,tool,args}],stop:
all_listed_queries_and_candidates_checked}` supports only a single-item
instruction explicitly authorizing decline after the specifically quoted
queries. Every listed action must actually complete, every discovered candidate
must be inspected and proven infeasible, and errors/unknowns do not count as
failures. The generic “Nothing found?” sentence, a deadline or an invented
query limit does not establish this authorization. Global purchase objectives
remain unchanged. Unsupported basket-scoped limited-decline contracts remain
unresolved.

Desired-behavior and adversarial entrypoint regressions are in
`tests/test_single_round4_remediation.py`; shared real-cart fixtures and recovery
acceptance are in `tests/test_round4_cart_recovery.py`. They cover positive
compatibility, explicit/negated scope and unit claims, local failures, scoped
consent/revisions, semantic versus literal changes, quantity aggregation and
stockout alternatives. Their scripted responses do not establish live model
accuracy, provider cost, race performance or server admission.

## Stage A semantic and nonterminal-result update

The FSM now accepts an item-scoped `requirement` tree with `all`, `any`, `not`
and `atom` nodes, retaining the flat-AND path. `eligibility_by_item` (or a
dictionary `requirements`) is an input alias. Trees are bounded by depth and
node count, bind existing stable condition IDs, and retain unknowns. Independent
hard conditions outside a tree remain mandatory. A retired or explicitly
softened condition is removed from the eligibility proof, with its source kept;
it is never implemented as a false numeric value.

`choice_groups:[{id,items,min,max,quote}]` activates explicit item cardinality;
ungrouped items stay mandatory. `relations` bind exact selected fields or an
opened reference, with actual numeric/unit comparisons and literal list
membership for declared compatibility IDs. Reference records are acquired
through the supplied detail tool. These records are not pooled with unrelated
components or variants. The existing physical shared-SKU allocation, seller,
voucher, quote and consent gates apply to each allowed activation set.

`fallbacks:[{item,quote,tiers:[{conditions:[IDs]}]}]` represents ordered soft
tiers separately from hard eligibility. A lower tier needs complete supported
item scope and proof that a potentially available earlier tier has not been
missed. A deadline, top-k result or unknown competitor cannot activate it.
Global objectives examine all allowed item alternatives and competitive unknowns;
combination bounds do not become no-fit evidence. Sourced hard budget/stock
rules survive fallback and recovery.

New compilers emit exact `clauses:[{span:[start,end],quote,kind,targets}]`.
Provided ledgers must cover every nonwhitespace character and bind valid targets;
explicit `coverage_complete:false`, unresolved rows, gaps and incorrect spans
reject compilation. Absent ledgers preserve the existing flat-contract input
interface and are labelled `legacy_flat` in telemetry. Neither a full span ledger
nor `complete:true` mathematically certifies an LLM's natural-language
interpretation; the source-bound structure and adversarial behavioral fixtures
are the available checks. No extra unconditional classification call is added.

Each delivered result records termination separately from an accepted/refused/
unknown business effect. The historical outer `refusal` wrapper is recognized
only when the actual tool description guarantees that it means no order was
placed. Explicit `result_contract` bindings use actual description quotes and
paths; negated guarantees cannot prove rejection. A definite refusal invalidates
affected cost, stock, cart and approval evidence and re-enters normal recovery.
Rejection memory includes the action and current request/offer/cart context.
Fresh reads alone do not revive the same rejected proposal; an actual relevant
change can allow identical arguments after fresh gates. A delivered order with
unknown effect stops safely rather than being repeated as a new order. Exact
envelope retry for uncertain transport remains unchanged.

A nested shopper source requires its exact path and an affirmative actual
description declaration; seller text and negated declarations remain data.
Ambiguous attribution receives one bounded actual-shopper confirmation. Typed
updates support add, replace, withdraw and set-strength, including complete
explicit tuple replacements, objective and procedure revisions. Transactions
validate all members and procedure dependencies before committing; failed
compound changes roll back together. No-op scalar updates do not manufacture
a new request context. Historical conditions and new update provenance remain
available; unrelated conditions and facts survive. Unsupported targets and
unresolved meanings remain pending. A nested update never promotes the whole
purchase result to shopper authority.

P1 routing retains the observed mixed/unknown store profile and actual tool
capabilities for every query producer. Refinement receives the same profile,
actual schema and scoped capability evidence; no unsupported query operator or
coverage is invented. Question candidates are conditioned on currently plausible
item records, and unknown tree branches prioritize useful atom questions.
Optional work reserves real outstanding duties, cart insertion/removal/view,
quote, confirmation and selected-stock refresh steps/messages. This is a bounded
heuristic scheduler, not a proven optimal information-gain policy.

The new source-entrypoint positive/adversarial tests are in
`tests/test_single_semantic_update.py`, alongside the existing single and shared
contracts. They include the unchanged historical probe's tool description and
wrapper shape with exactly one rejected order followed by B and fresh approval;
the original research script/results remain unchanged. Live LLM parsing,
unseen contracts, live scores and provider acceptance are not measured here.

## Current review remediation and second independent candidate

The current primary source identifies itself as
`single_precision.verification_fsm.v3`. The unchanged historical reviewed
`agent_v1.py` is evidence, not the implementation input to overwrite. The final
packaging workflow preserves those historical bytes before mapping the repaired
primary and independent alternative to the requested `agent.py` / `agent_v1.py`
review filenames. `alternate.py` implements
`single_precision.obligation_graph.v1`; see `ALTERNATE.md` for its different journal,
dependency-graph scheduling and verification design.

The primary now derives spans from unique verbatim quotes, publishes accepted
clause targets, repairs typed-null extraction fields from their source, and emits
an episode outcome on failed compilation. It does not convert an unknown
constraint/objective into an empty one. Uncovered comparison/logical/arithmetic
operators still block; only harmless separator punctuation can be omitted.

Actual no-order error/refusal contracts take precedence over a tentative purchase
uncertainty latch. Generic business errors and `finished:false` do not establish
no effect. Message-result evidence is deduplicated against the same ordinary
reply, preserving real nested shopper changes instead of replaying approval as a
new revision. Ordinary affirmative shopper messaging and incidental cart wording
are recognized while explicit combined mutation/purchase tools retain their gates.

Schema-grounded single-unit cart/order shapes, including numeric/single wording,
work without inventing a quantity slot. Unit-only insertion requires known cart
state and real cart reconciliation; quantity two cannot take that path. Declared
invariant parent facts retain provenance and variant overrides; parent offers are
not inherited. References without a SKU resolve only when unambiguous or when the
actual referenced field agrees across all opened variants; futile reacquisition
is bounded. A finite exact product/SKU fallback tier can be discharged without
pretending a color/model search exhausted the store.

Unresolved field-name targets get a uniquely scoped confirmation, retired
requirements can be explicitly restored, and sourced soft `add` hedges preserve
their softness. Counterquestions and silence never become no preference.
Observed-field questioning can use more than two useful questions when actual
step/message/time/inference reserves permit. Recurring event notices are
reconciled with fresh records; explicit stale/after-record events still invalidate.
Affirmative `all matching products/every matching item` guarantees retain their
actual scope. Essential interpretation/quote/approval/refresh calls receive a
latency-aware finishing reserve; an empty pinned model route reports a safe
diagnostic without an indexing error. Short source-scoped recovery wording fits
small message limits where possible, and display wording retains literal units.

The new desired-behavior/adversarial tests are
`tests/test_single_v2_remediation.py`; the original single regression files remain
unchanged. Both candidates run against identical external contract worlds through
`tests/test_specialist_candidate_parity.py`. Passing these offline checks does not
measure a live score, discovery rate or future price/stock guarantee. Ambiguous
identity, missing cost/authority, exhausted question reserves and incomplete global
inventory remain unresolved rather than weakening a hard condition or objective.


## Seventh-review checkpoint

The prior repair is documented in
[the seventh repair record](../../notes/six-candidate-r7-remediation.md), with
family-specific source ownership, completion and monetary changes, validation
and remaining semantic limits. That checkpoint used primary revision v10 and independent
alternative revision v8. These are development candidates derived from the
unchanged frozen v1 base, not a measured improvement or automatic promotion.


## Eighth-review repair

The active primary is `single_precision.verification_fsm.v11`; the independent
alternative is `single_precision.obligation_graph.v9`. The
[family repair record](../../notes/six-candidate-r8-remediation/single.md)
records complete literal monetary-operator coverage and the distinct registered
meaning-only FSM transition/graph obligation. Named semantic clarification does
not supply purchase permission, reverse a refusal, erase an independent duty or
reuse stale proposal/payable evidence. Fresh approval and finishing reserves
remain mandatory. The record links stable source-family results; the root
committed-input build and artifact gate govern delivery.

Model-policy ASTs and approved inference controls are unchanged. Frozen bases,
controls and historical tests/reviews retain their original bytes. These remain
offline development candidates with bounded language coverage, without a new
live score or a guaranteed future price/stock state.


### Literal financial-unit follow-up

The source checkpoint above is supplemented by the
[literal-unit follow-up](../../notes/six-candidate-r8-remediation/single/literal-unit-followup.md).
Explicit financial operands must retain their literal unit even when it differs
from the compiled budget unit; no currency allowlist or invented conversion is
used. Scoped property measurements keep their actually declared units. The
follow-up preserves the earlier source/test/evidence checkpoint and records the
new final source-family gate before the root committed builds.
