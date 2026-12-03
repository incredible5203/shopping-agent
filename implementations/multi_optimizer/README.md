# Independent multi-attribute optimizer

Implementation identity: `multi_optimizer.constraint_table.v2`.

`agent.py` is the readable, self-contained source for the multi-optimizer
submission. It is an independent replacement of the designated family's
current implementation. The frozen `multi_optimizer.v1` bytes and mixed
adaptive control are retained by the repository delivery workflow.

The model compiles a task-specific contract once. A candidate-domain table
then selects evidence acquisition, performs exact constraint/cost checks and
searches joint baskets. There is no universal plan patch, free tool actor or
import of `LivePlan`, `StrategyEngine`, `DecisionEvidence` or winner agents.

## Execution and evidence

1. Compile every current request proposition and actual tool capability into
   the typed contract. `complete:true` and no unresolved compilation fields
   are required. Sourced item/condition/rule/duty quotes are retained.
2. Execute required preliminary procedures, inspect a budgeted few listings
   and retain source paths, exact product/SKU, units and current observations.
3. Maintain separate pass/fail/unknown predicate results, item membership,
   inventory scope, listed subtotal, final-payable quote and approval records.
   A known hard failure survives an unrelated missing field.
4. Derive a provisional profile from opened titles, categories and attribute
   fields. Unknown, focused and mixed profiles change acquisition priority;
   underrepresented observed groups and relevant evidence are inspected first.
   Profile changes revise that priority without creating requirements or
   proving membership.
5. Prune demonstrably non-improving rivals before demanding their membership.
   Unknown competitive prices, better tie-breakers, coupled basket costs and
   full-frontier obligations remain relevant. Inferiority never proves no-fit.
6. Use bounded recursive basket search, pruning proven partial stock, seller
   and supported price-only budget failures. A truncated search stays unknown.
7. Revalidate actual cart, current selected offers, current total and required
   fresh approval before the exact purchase action. New observations and
   scoped shopper revisions invalidate their dependent records.

Ordinary semantic relations are interpreted records tied to the exact opened
source and actual/expected pair. Unbound fields get a proposed observed-field
question; only fresh confirmation rebinds the unchanged intent tuple. An
accessory's purchase approval is not kind membership. Material opening claims
require separate shopper authority; catalog metadata is not an instruction.

Optional hidden-needs questions use actual item fields, including observed
distinguishing properties without an initial hint. Each field retains its
answer/no-preference/unknown status. Required messages, reapproval and ending
steps take priority. Neither a partial reply nor no-preference deletes an
earlier condition.

## Typed model boundary

The `compile` response contains `complete`, `unresolved`, `items`,
`predicates`, `budget`, `same_seller`, `question_limit`, `objective`, `duties`
and `actions`. Optional capabilities include `voucher`, `requires_quote`,
`requires_cart`, `clarifications` and `opening_claims`.

Actions name an actual tool, fixed `args`, runtime argument `slots`, optional
`line_slots` and source-record paths. `records` describes actual root/list
records and fields; `variants` describes actual nested SKU arrays. Format and
conversion records contain source paths, never a built-in unit table.

`relate` receives one actual opened source and returns scoped `meanings`,
pair-specific `values`, and optional proposed `bindings`. `interpret` receives
one actual question/reply and returns proposition answers, explicit revisions,
unresolved changes and an optional one-field clarification result. Raw shopper
records remain distinct from these miner-authored interpretations.

A complete inventory claim requires an actual full-catalog or explicitly
requested-catalog enumeration guarantee, all pages/counts and unchanged
scope. A BM25 top-k query is not enumeration. Pagination needs an actual next
cursor and declared request cursor slot. Per-item scopes are retained.
Changed page totals, repeated/missing cursors and mismatched actual argument
echoes invalidate the traversal; a later matching total cannot erase an
earlier contradictory page.

Payable quotes bind actual echoed product/SKU/quantity lines, literal unit,
declared nonnegative charges, completeness and any actual local-step validity
limit. The concrete submitted arguments must also match the registered
argument/line slots; internal proposed lines alone cannot establish scope.
Unresolved charges and unexplained reductions below supported listed
cost remain pending. Supported voucher arithmetic preserves fixed/percent/
fraction discount, strict threshold, cap, eligible subset, same seller and
must-apply semantics. No price lock or future external price guarantee exists.
Every voucher term is validated even when its threshold is not reached.

## Inference and limits

OpenRouter is the sole provider. Roles are Haiku 5.5, bounded Sonnet 5 shopper
interpretation and GPT-6 Luna fallback; every request explicitly disables
thinking. `SANDBOX_MODEL` is a reference-agent variable and does not choose
models here. `ORO_MINER_MODEL_PIN` is an explicit approved-only pin, with no
silent fallback outside the pin.

There are at most two attempts per inference operation, two Sonnet attempts
per episode, 80 inference attempts and a 270-second episode deadline. The
500,000-byte request ceiling is a conservative operating bound. No context
size, absent cost or seed is treated as an accuracy/cost guarantee.
Before each dispatch, a conservative UTF-8-byte token estimate plus protocol,
actual output and safety reserves is checked against the selected model's
saved context limit. Estimated tokens are labeled separately from actual
provider usage; essential evidence is not silently truncated to pass a gate.

Successful missing-cost responses and dispatched transport uncertainty retain
separate conservative accounting. Explicit request rejection is not recorded
as successful unpriced inference. Reported costs and token usage remain
actual metadata, with missing values unknown. Error/refusal/truncation,
reported served-model mismatches and observed reasoning are rejected.
Quarantine separates incompatible request shapes from global contract errors.
Generic permission/status errors remain scoped to their request signature;
global account/model rejection requires explicit matching scope metadata.
Local JSON schema references and exclusive numeric bounds are validated.
Required reads and actual shopper-message procedures retain distinct effects.

## Validation and remaining limits

`tests/test_multi_optimizer_v2.py` exercises the independent table, pruning,
scope, semantic provenance, stock/seller coupling, voucher arithmetic,
variants, references, runtime conversions, numeric formats and profile routing.
`tests/test_independent_family_contracts.py` exercises actual entrypoints with
scripted inference and ordinary tool schemas. These are offline synthetic
checks, not a measured live score or server originality approval.

The extraction model must still correctly represent the request and actual
schemas; quoted output is not proof of arbitrary natural-language meaning.
Unsupported or ambiguous contracts, indispensable evidence beyond the request
bound, incomplete inventory and exhausted proof budgets remain unresolved.
Full-frontier output is retained as a distinct result; an interface without a
declared frontier-delivery action cannot be replaced by buying one member.
No live inference, practice world, wallet, registration or submission is
performed by the implementation tests.
