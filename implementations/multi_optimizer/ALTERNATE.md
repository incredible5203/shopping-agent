# Multi optimizer: basket frontier alternative

Current source identity: **`multi_optimizer.basket_frontier.v9`**. The latest changes and checks are
recorded in [the eighth MULTI repair record](../../notes/six-candidate-r8-remediation/multi.md).
The checkpoint descriptions and test totals below document earlier revisions;
they do not supersede that current record.

`alternate.py` is the standalone source for
`multi_optimizer.basket_frontier.v1`. The six-candidate builder publishes it as
the family's `agent_v1.py`; the repaired constraint-table implementation remains
the source `agent.py`, identified as `multi_optimizer.constraint_table.v3`.
The earlier reviewed v1 snapshot is a separate preserved historical artifact.

## Independent execution design

This alternative was authored directly as a best-first basket frontier, rather
than by copying, wrapping or rearranging the primary's `CandidateTable` or its
controller. `FrontierLedger` retains a raw observation journal, versioned offers,
request-scoped interpretations, current cart/quote records and completed
procedures. Its `frontier` method builds domains, orders logical items by the
most restricted domain, and expands partial baskets through a `heapq` queue.
Every expansion checks partial constraints; completed baskets remain separately
verified, unknown or excluded. The bounded queue must be exhausted before a
global result is certified. A work bound yields explicit unknown.

The primary instead keeps its predicate/candidate table, recursive joint
enumeration and controller. The sources have independently worded prompts and
separate observation, revision and execution code. Both retain the external
compile/relate/reply JSON boundary prefixes so the same scripted external
worlds can exercise them; those prefixes do not call the primary engine.
Neither source imports the other or private runtime modules.

Both implementations must obey the same schema and safety contract. Consequently
some generic JSON/path/schema helpers and mathematical invariants overlap: exact
SKU quantity aggregation is addition, and componentwise fallback dominance is
the same partial-order relation. These overlaps do not establish independent
behavioral performance or server originality acceptance. Local structural
comparison is evidence to inspect, not a threshold that grants clearance.

## Constraint and evidence contract

The compiler emits the compatible task-specific items, predicates, action
bindings, objectives, budget, voucher and procedure records. Optional features
include `eligibility_by_item` Boolean trees, disjoint choice cardinalities,
selected-component/reference relations, ordered fallback tiers, clause spans,
and grounded result/reply/full-record declarations. Missing optional fields
retain the legacy external-fixture contract. Explicit incomplete coverage or an
unresolved clause blocks; unique exact quotes can recover their spans, but
uncovered operators cannot disappear as punctuation.

The frontier propagates three-valued AND/OR/NOT conditions and preserves
unreferenced hard conditions. Initial soft or retired predicates cannot release
hard obligations inside a tree. Later scoped withdrawals or strength changes
can remove a conjunct; OR/NOT changes require a supplied revised expression.
Unknown facts cannot satisfy a hard condition. Choice counts, same-seller and
shared-SKU stock apply to complete logical baskets, while dispatch/cart evidence
uses the aggregated physical quantities. Selected/reference comparisons retain
the exact components, source values and revisions.

Ordered fallback tiers use complete joint baskets and actual payable cost.
A lower tier requires proven earlier-tier unavailability, including relevant
complete inventory. Unknown higher-tier candidates and incomparable priorities
remain blocking. Lexicographic and Pareto selection retain actual objective
scope; full-frontier output cannot be replaced by buying one member when no
frontier-delivery action exists.

Money uses exact decimal arithmetic and literal units. Supported declared
vouchers include thresholded fixed/fraction/percent discounts, caps, eligible
subsets and seller coupling. A declared quote must match current exact physical
lines, quantities and unit, include required charges and remain valid for the
next required action. Unit conversion and number formats require actual
source-backed evidence. Different monetary units are not silently converted.

Observed profiles revise acquisition order using actual category diversity and
candidate fields. Optional field questions rank actual distinctions and retain
each field's answer separately. Scoped missing-field proposals require fresh
confirmation; title/description facts require exact source-backed bindings and
cannot discard a negative context. Atomic meaning questions do not confuse a
NOT-wrapped requirement with its leaf. Explanatory replies stay unresolved
unless their intended proposition is established.

## Execution and recovery

Fresh reads, cart reconciliation, payable evidence and exact proposal consent
precede purchase. Stockout on insertion, a numeric shortage, postapproval
change or definitive nonterminal rejection invalidates the dependent records;
the agent removes stale cart lines and reselects only when all hard, joint,
objective and procedure conditions can still be established. Shared physical
stock is checked against the aggregate quantity. A last read is not an external
reservation guarantee.

An affirmative interface declaration is required for nested shopper authority
or a definitive no-order refusal path. Arbitrary business errors, seller text,
negated guarantees and a wrapper success flag do not establish either. Unknown
purchase effects preserve the bounded exact-envelope/idempotency guard and do
not permit an alternative purchase. A terminal tool result stops processing.

Typed add/replace/withdraw/set-strength updates are atomic and retain their
shopper source. A failed patch remains pending rather than partially changing
the request. Quantity, requirement, selection and cost changes invalidate
dependent approval. A factual counterquestion cannot consent. Qualified
approval requires bounded scope clarification and then fresh purchase approval;
the clarification answer cannot be reused as approval. A combined factual total
and exact fresh consent question can use a final available message.

The optional quantity-less variant-cart mode requires matching affirmative
interface declarations. It represents exact single-variant membership, not an
invented per-add increment. Quantity two stays unknown without actual quantity
evidence. Full-current search records are usable only under a grounded actual
declaration; bare IDs remain identity-only. Wrapped shopper replies unwrap only
explicitly declared transport metadata, preserving other material siblings.

All mutation/procedure actions are instantiated against their actual schemas.
Required preliminary, cart and postapproval duties retain their own fresh
responses and dependency order. Optional exploration reserves reads, cart work,
quotes, approval/reapproval and purchase steps. A bounded decline requires its
actual sourced stopping rule or complete relevant no-fit proof.

## Inference policy

The source contains its own `InferenceModelPolicy`. It uses OpenRouter only,
the three approved model literals and their supported non-thinking controls.
Unsupported pins/providers stop before inference. Structured requests and
repairs are bounded; optional specialist use is capped and suppressed when its
cost cannot be established. Provider rejection, indeterminate transport and
thinking-contract violations remain visible rather than silently switching
models or enabling reasoning. No fixed product/property/unit route or winner
agent is imported.

## Validation and limits

`tests/test_multi_alternate_contracts.py` contains 84 comparative cases against
the two current sources. They cover ordinary quantity/budget/stock behavior,
AND/OR/NOT, exact choice cardinalities, coupled sellers/objectives, selected
relations, shared-SKU quantities, six real-cart recovery modes, grounded and
untrusted nested refusal paths, qualified/adversarial replies, uncovered
operators, quantity-less carts, and negative-context title evidence. The test
loader changes only the source module; worlds, assertions and budgets match.

`tests/test_specialist_candidate_parity.py` also runs all 104 existing common
behavioral cases against each source, or 208 for this family. The frozen focused
gate passed **482 tests** in 15.18 seconds, with 208 other-family cases deselected.
It also includes the primary's 26 new remediation cases and 164 existing focused
cases. Reproduction command:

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

Both sources parse as Python and remain below 900,000 UTF-8 bytes. The local
source gate did not rebuild generated files or execute archived agents.
All inference and worlds in these tests are scripted; this is behavioral
regression evidence, not a measured live score, cost advantage, hidden-need
recall rate or server acceptance result. Root integration owns the final build,
whole-suite checks, preservation checks and all-pair structural report.

Limits remain explicit. A model must correctly extract and ground arbitrary
natural language; syntactic clause coverage alone cannot prove that. The
frontier has a finite work bound, retrieval can be incomplete, semantic
interpretations can remain unknown, and external state can change after the
last observation. Unsupported monetary conversions, retrospective procedures,
full-frontier delivery, ambiguous effect/authority, missing removal/quote
capabilities or insufficient steps/messages can prevent a safe finish. Optional
questions are not a proof of undisclosed requirements, and no new batch-field
question protocol or fixed conversion table is introduced.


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
