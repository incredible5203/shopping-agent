# Independent multi-attribute optimizer

Current source identity: **`multi_optimizer.constraint_table.v11`**. The latest changes and checks are
recorded in [the eighth MULTI repair record](../../notes/six-candidate-r8-remediation/multi.md).
The checkpoint descriptions and test totals below document earlier revisions;
they do not supersede that current record.

Implementation identity: `multi_optimizer.constraint_table.v3`.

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

## Round-four remediation

The candidate retains its independent constraint table and deterministic episode
controller. Request compilation and reply interpretation receive typed validation
inside the existing two-attempt inference bound. A semantic retry includes a
bounded diagnostic and the original source; an invalid quote is never repaired
by accepting invented text. Optional preference interpretation starts on Haiku,
leaving the bounded Sonnet attempts for material shopper interpretation. All
three approved OpenRouter models continue to request thinking OFF.

Single answer wrappers are interpreted as the complete actual proposition.
Compound fields remain present, conditional consent cannot authorize an unchanged
order, and negated revision substrings cannot change a budget. A fresh complete
`predicate:NEW` revision can add an observed item field while retaining negative
operators, soft intent and previous requirements. Unchanged budget/value/quantity
repetitions do not manufacture progress. Other semantic pair records survive
unrelated revisions; dependent approvals and costs are invalidated.

Approval text identifies title, ID/SKU, quantity and payable total. Rejected or
unresolved identical proposals are bounded; one factual counterquestion can be
answered before a fresh exact approval. Actual Message/Chat/Talk descriptions are
recognized while terminal, cart and shopper-authority guards remain separate.

Procedures support `when:before_search|after_selection|before_cart|after_cart|
after_quote|after_approval|before_buy`, actual duty-key dependencies and
`selected_message:true`. Unknown/cyclic phases or dependencies fail closed.
Selection-dependent reports are rendered from the actual chosen order, and are
repeated when their selected order, relevant requirements or payable amount
changes. Genuine fixed wording remains exact. Legacy sourced references to a
chosen/selected/picked product also wait for selection instead of announcing an
unknown choice before search. Required message replies can update requirements;
the send itself is not purchase consent.

Declared exhaustive page-size bounds are distinguished from top-k truncation.
Source-bound cursor traversal remains supported. After an unsuccessful initial
search, up to three refinements can use exact requested kind/qualifier words or
a schema-declared larger result limit derived from the observed result count.
These improve acquisition without proving unseen inventory absent. Automatic
field proposals can continue to another observed differing field after an answer
or no preference; unresolved attempts are bounded and use a precise follow-up.
Required procedure messages, reapproval and ending steps retain priority.

An optional `decline_scope:{quote,stop:all_observed_fail,searches:[{tool,args}]}`
requires an explicit numeric `after N searches/queries ... decline` instruction
and exactly N distinct actual planned searches. Only successful observed result
lists count toward that effort; any plausible unresolved candidate still blocks
decline. The sentence "Nothing found? Just say so" alone does not enable it.
This separate stopping rule never authorizes buying a sampled global optimum.

Definitive detail errors invalidate only their affected offers and retain useful
alternatives. A failed order triggers current stock/cart/cost/approval recovery;
the same rejected mutation is not blindly repeated. Real cart replacement removes
unavailable lines, preserves quantity and seller constraints, obtains a new quote
and asks for any required fresh approval. Verified multi-line current-cart checkout
can have no line arguments when the actual tool consumes that cart. Missing cart
quantities become one only under an actual each-row-is-one-unit guarantee.
Unrepresentable cart reads are bounded. Local quote validity is checked for the
next action, including required postapproval reports and purchase dispatch.

New desired-behavior checks are in `tests/test_multi_round4_remediation.py` and run
against this source. They cover typed consent/revisions, phase ordering and
reselection, actual cart recovery, missing capabilities, joint physical stock,
bounded decline, page-size guarantees and retrieval. The original review probes
remain historical evidence of the prior bytes, not expected current outcomes.
The dynamic joint-stock cases start with two logical requested items sharing one
physical SKU quantity2. They check the valid aggregated-cart control, then a
2-to1 shortage after insertion or approval, replacement by quantity2 of another
seller's SKU while preserving same-seller coupling and the global payable
objective. Those coupled traces declare40 steps; smaller budgets may remain
unresolved. Identical kind/qualifier scopes can cover both logical requests;
different kinds or component qualifiers cannot share that catalogue proof.

Remaining limits are explicit: natural-language extraction still requires a
grounded interpretation; unsupported/ambiguous new fields remain pending; general
search syntax and search-limited stopping clauses beyond the represented numeric
form are not guessed. Retrieval cannot guarantee a global optimum from BM25.
Missing removal/quote/message capacity can prevent a safe finish. A definitive
mutation error with no changed eligible proposal remains unresolved rather than
being assumed safe to repeat. No last read controls a later external stock/price
change, and these offline tests do not establish live performance.

## Stage A semantics and action results

The optional `eligibility_by_item` map (alias `eligibility`) contains bounded
`all`, `any`, `not` and `atom` trees over existing predicate IDs. The table
evaluates them lazily with pass/fail/unknown evidence, retaining the legacy
flat conjunction when absent. Disjoint `choice_groups` carry exact selected
item cardinalities. `relations` compare actual selected component fields or
an exact opened reference; an explicitly requested reference may be acquired
even when it was absent from search results. Numeric/unit and literal exact
checks remain independent from interpreted label relations.
Initial eligibility trees cannot use soft or retired predicates as hard
alternatives. A later scoped withdrawal or softening removes a conjunct from
the live tree; changing an OR/NOT branch requires an explicit revised tree.

`fallbacks` retain ordered conditional predicate tiers rather than adding
their preference atoms to unconditional eligibility. Tier selection uses
complete joint baskets, including compatibility and actual payable cost.
A lower tier requires complete relevant coverage and no plausible higher-tier
basket. Unknown preferred fields, truncated joint search and incomparable
cross-item priorities stay unresolved. Soft tier atoms are still tested as
conditions of that tier; they do not become unconditional hard requirements.

The optional `clauses` ledger validates exact full-request string spans and
scoped target IDs. `coverage_complete:true` requires all nonspace characters
covered. Explicit false coverage or an unresolved clause blocks compilation;
absent new fields preserve legacy fixture compatibility. A valid source span
does not independently prove a model preserved arbitrary natural language.

Action `result_contract` bindings require actual description quotes, named
result paths and affirmative rejection/no-order or nested shopper semantics.
A denial of a no-order guarantee or a possible accepted order cannot declare
definitive rejection.
A wrapper success marker or an arbitrary `refusal` field cannot authorize a
new order. Definitive nonterminal rejection invalidates the dependent offer,
cart, cost and consent evidence; the controller reconciles and retries only
after a relevant verified context change. Ambiguous delivery retains bounded
identical-envelope redelivery and never becomes a definite failed purchase.
`finished:true` stops processing before another mutation.

Contract-backed nested statements retain their actual parent source and path.
Typed add/replace/withdraw/set-strength, quantity, objective and procedure
updates validate as one transaction. Failure restores the entire patch and
requests bounded confirmation. Withdrawal retains a retired record instead
of using null as a deletion sentinel. A disjunctive withdrawal/strength change
requires the explicitly revised expression. Unsupported retrospective duties,
dependency rewrites and ambiguous operations remain pending. Actual questions
and literal refusals cannot authorize purchase through an erroneous model yes.

Observed profiles prioritize candidate-relevant fields; all actual queries
retain the original eligibility formula and supplied schema. Declared search
matching evidence is scoped to the interface, while unknown matching uses
bounded literal decomposition without invented mode arguments or completeness.
Optional profiling/questions reserve concrete remaining reads, cart actions,
quote, required messages and final purchase. New regressions are in
`tests/test_multi_semantic_update.py`; they use source entrypoints and scripted
model/store responses, not live inference or archived agent execution.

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

## Reviewed-v1 repairs and the second current candidate

The December 4 repair retains the constraint-table and bounded recursive
basket-search architecture. `alternate.py` is a separately authored best-first
basket frontier, identified as `multi_optimizer.basket_frontier.v1`; its design,
scope and limitations are documented in [ALTERNATE.md](ALTERNATE.md). The delivery
builder maps the repaired source to `agent.py` and the alternative to
`agent_v1.py`. Previously reviewed snapshots, frozen development bases, original
reviews and historical evidence are preserved separately by the repository
workflow. Reusing the generated filename does not promote or overwrite a base.

The accepted scope in `notes/wesley-agent-v1-assessment/multi.md` is addressed as
follows. These are implementation claims backed by the named offline cases;
unsupported extensions of the review remain rejected or unresolved.

| Review scope | Current behavior |
| --- | --- |
| H1, scoped M2 | Qualified approval cannot authorize an unchecked condition, including an adversarial typed yes for an unmet payable bound. A bounded scope clarification can establish that a harmless reminder adds no new requirement, followed by a separate fresh purchase approval. Its answer cannot itself approve the order. With one message remaining, an actual factual total and a fresh exact consent question can share that message. |
| H2, H3 | Ordered atom answers are recorded and successful proposals are deduplicated. Parent records cannot become purchasable SKUs by identity confirmation. Meaning questions name the atomic comparison, with enclosing Boolean evaluation kept separate; only literal clear yes/no establishes an atomic verdict. Explanatory negative replies cannot be reduced to their first token and inverted by NOT. |
| H4 | Optional field generation ranks actual distinguishing values and observed coverage before later hint selection. This is a bounded routing change, not a proof of undisclosed-need recall. Questions remain scoped to one actual field. |
| H5 | A fresh requirement may remain represented while its field is unknown. Newly relevant opened raw records are interpreted once again under that requirement. Optional `facts` bind a predicate and exact field/value to the actual listing and request quote, allowing source-backed title/description evidence without treating an absent field as false. Positive substrings within negative descriptions cannot establish the positive property. |
| H6 | Grounded `current_records:{quote}` supports authoritative full-current search records and schedules declared offer reads. Bare IDs are retained as identity-only candidates. `reply_contract:{quote,path,metadata:[paths]}` permits only declared transport metadata to be removed; other siblings remain material. A grounded `variant_membership` cart mode supports quantity-less one-variant add/order interfaces, without guessing increments or representing quantity two. Positive purchase descriptions requiring cart presence are retained as preconditions. |
| H7 | Unique exact quotes can recover their own spans; repeated quotes still require a correct span. Compiler repair includes the actual validation error. Explicit incomplete coverage, unresolved clauses, invalid required actions and uncovered operators remain blocking. A complete span ledger is provenance/coverage evidence, not proof of arbitrary natural-language completeness. |
| H8 | Optional `availability` interpretations are tied to the exact full raw stock text, current offer/source and request revision. Negative, uncertain and unsupported numeric readings cannot become available stock. Shared physical quantities use this same current evidence. |
| Scoped M4, M5 | A safe price-only incumbent bound improves a demonstrated joint-proof case while preserving unknown for unsupported or exhausted proofs. Selected/reference label questions retain both exact components and revisions. Empty/non-record reads invalidate the affected offer rather than all store evidence and are not endlessly retried. |
| L1, scoped L2, L4 | Query refinement respects an actual schema default and never deliberately shrinks it. Physical cart quantities remain aggregated by exact SKU; logical purchase lines remain representable where the actual order schema allows them. Guarded exits emit a terminal blocked reason. |

M1's blanket business-error repair remains rejected: arbitrary delivered
`error`/`refusal` data and `finished:false` do not prove that no external order
occurred. Recovery retains grounded no-order result contracts and the existing
explicit recoverable path. Negated guarantees and untrusted nested seller text
do not grant no-effect or shopper authority. M3's unsupported monetary conversion
remains explicit unknown; the agent does not equate different literal currency
units. L3's unavailable exact dominated-accessory trace is not claimed repaired
or reproduced. Source-backed product-unit conversions remain distinct from a
complete monetary-total conversion contract.

After a genuine request revision, initial planned searches are eligible again
under the new request epoch. Old summaries cannot restore stale current facts,
and neither a new question answer nor a revision preserves approval for a
changed basket, quantity or current payable amount. Actual cart removal,
addition, inspection, stock refresh and fresh consent remain on the execution
path for stockout recovery, including postapproval and definitive purchase
rejection cases.

The new tests are `tests/test_multi_v2_remediation.py` (26 cases) and
`tests/test_multi_alternate_contracts.py` (84 comparative cases). The frozen
source gate on December 4 passed **482 tests**, with 208 other-family parity
cases deselected, using:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q \
  tests/test_multi_alternate_contracts.py \
  tests/test_multi_v2_remediation.py \
  tests/test_multi_optimizer_v2.py \
  tests/test_multi_round4_remediation.py \
  tests/test_multi_semantic_update.py \
  tests/test_specialist_candidate_parity.py \
  -k 'multi_optimizer or not test_specialist_candidate_parity'
```

That total includes all 208 common behavioral cases for this family's primary
and alternative, with the same external worlds, assertions and budgets. The
regressions exercise actual entrypoints where appropriate, plus one direct
joint-proof bound case. All inference is scripted. Passing these checks does
not establish live loss frequency, lower inference cost, a better race score,
server acceptance or universal natural-language correctness. Unknown effects,
incomplete inventories, insufficient procedure/message budgets, unsupported
contracts and exhausted proof work continue to prevent an unsound finish.


## Seventh-review repair

The current repair is documented in
[the seventh repair record](../../notes/six-candidate-r7-remediation.md), with
family-specific source ownership, completion and monetary changes, validation
and remaining semantic limits. The primary is revision v10; the independent
alternative is revision v8. These are development candidates derived from the
unchanged frozen v1 base, not a measured improvement or automatic promotion.


## Eighth-review repair

The active primary is revision v11; the independently controlled alternative is
revision v9. Complete sourced monetary relations determine direction and
equality permission; an unknown relation cannot silently become an inclusive
cap. Initial and revised budgets retain literal currency, quantity, payable and
request-revision scope. A different amount needs a separately grounded local
role or a compatible complete bound; an encompassing voucher/reference quote
cannot hide an independent same-value budget operand. Explicit financial
operands in another literal unit remain unresolved without a valid contract.

A proposal-role uncertainty is separate from a committed instruction. A targeted
meaning question registers the exact original source, clause, question, live
selection, direction and cost witness before dispatch. Its fresh response can
resolve only that named uncertainty and does not authorize checkout. Independent
conditions, explicit unknowns and omitted earlier obligations remain pending.
The original table/frontier algorithms, Boolean and objective rules, stock/cart
recovery and approved non-thinking inference controls are preserved.

See [the repair record](../../notes/six-candidate-r8-remediation/multi.md) for
actual source gates, intermediate findings, semantic limits and final evidence.
These development checks are not a live score or duplicate-detector guarantee.
