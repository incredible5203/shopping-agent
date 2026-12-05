# Mixed transaction workflow alternative

Current source identity: **`mixed_adaptive.transaction_workflow.v9`**. The latest source changes and checks
are recorded in [the eighth MIXED repair record](../../notes/six-candidate-r8-remediation/mixed.md)
and [the eighth six-candidate delivery record](../../notes/six-candidate-r8-remediation.md).
The checkpoint descriptions and test totals below document earlier revisions.
They do not supersede that current source record.

`alternate.py` is `mixed_adaptive.transaction_workflow.v1`. It is independently
authored around a source-document transaction reducer, a typed interface table
and one proposed environment effect per model turn. It contains no imported,
embedded, renamed or reordered LivePlan, StrategyEngine, DecisionEvidence or
specialist engine. It is a standalone submission with one `agent_main`.
The repaired primary remains `mixed_adaptive.orchestrator.v3`.

## Architecture and protocol

The model receives the actual request/tools, observed source documents, scoped
listings/cart/quotes/approval, pending changes, provisional observed-field
profile, remaining budgets and deterministic diagnostics. A concise independent
system instruction requests one JSON transaction:

- `goals` installs sourced initial item obligations, hard/soft tests, grouped
  `all`/`any`/`not`/`atom` logic, item-choice cardinality, selected/reference
  relations, ordered fallback tiers, literal budget/currency, seller/voucher,
  objective and procedural duties. Optional request-clause ledgers must cover
  meaningful characters, including mathematical/logical operators. Explicit
  incompleteness or unresolved clauses cannot be discarded.
- `interfaces` binds a supplied tool, effect, actual fixed enum mode, verbatim
  description and actual argument/result paths. Acquisition, cart mutation,
  shopper question, purchase, decline and nonordering session ending are separate
  effects. Result refusal/acceptance/nested shopper authority requires an
  affirmative actual description declaration naming its path. Seller/product
  records cannot become shopper instructions.
- `next` proposes actual tool/arguments plus scoped lines and question metadata.
  The runtime derives mutation/purchase scope from the dispatched arguments or
  actual verified cart, and rejects a parallel proof naming different goods.
  Flexible consent text is rendered from exact identity, item, quantity, current
  payable cost and currency; property answers cannot complete approval. Mandatory
  fixed text and exact duty bindings are retained.
- `updates` applies a fresh actual shopper source to an atomic scoped change.
  Supported targets include tests, quantity, budget, logic, choices, relations,
  fallbacks, objective and duties. Invalid transactions leave established goals
  intact. Older sources cannot undo newer target decisions. An explicit plain
  revision question can obtain authority for precisely its bound proposition;
  the delivered question/answer remains separately recorded from raw source text.
- `profile` can attach a provisional label only through attributes actually
  observed on opened listings. `members` can cite an actual scoped shopper
  certificate; named item identity otherwise needs a scoped actual question.
  Profile/source context steers the next model-selected search/read/question,
  and never supplies a hidden answer or establishes eligibility.

The model is not given the primary planner's schema or broad orchestration
prompt. The offline `TransactionProxy` adapter translates the existing scripted
world's extraction decisions into this new protocol. It does not change the
request, responses, tool budget or store behavior. `converted(world,snapshot)`
and `TransactionProxy(world)` are reusable by the independent parity suite.

## Evidence and transaction gates

Full opened facts, exact SKU offers and search summaries remain separate.
Declared variant paths can join observed parent attributes with actual variant
price/stock; a parent-only refresh does not refresh the selected SKU. Literal
money units stay exact; unknown/incomparable units cannot establish affordability
or objective dominance. Stock strings are parsed only through bound stock fields;
Boolean availability does not prove two shared units. Purchase quantities and
choice groups, same seller, vouchers, selected/reference compatibility and
aggregate physical SKU use are checked jointly.

Cart mutations require reconciled actual lines. Documented one-unit operations
can support quantity-less cart rows without inventing a universal default.
Current quote evidence binds exact cart scope, goal revision, offer facts,
currency and an actually declared local-step validity. A price increase, stockout,
new cart or relevant revision retires consent and cost evidence. Recovery removes
stale lines, selects a suitable replacement, obtains the actual payable quote,
asks fresh required consent and refreshes the selected SKU after approval.

A definite declared/literal no-order result permits recovery. Arbitrary business
errors and `finished:false` do not prove no effect. Unknown order effects block
another purchase/decline. Accepted unfinished orders cannot be repeated or used
to mutate the cart. A separately supplied session-only ending operation can run
after accepted business effect and completed duties. The same environment
envelope is retried at most three times for transport uncertainty; the runtime
never substitutes a different action when delivery is unresolved.

Duties bind actual effects, exact tools/arguments where needed, fixed wording,
phases, dependencies and effect prerequisites. Required reads need explicit
action bindings. Optional probes/questions must preserve actual finish,
cart/quote, mandatory messages and refresh reserves. Ambiguous changes remain
pending when those reserves make confirmation impossible.

OpenRouter is exclusive. The approved Haiku, Sonnet and Luna literals retain
explicit supported nonthinking controls; unsupported providers/pins stop before
calls, served-model mismatches or returned reasoning quarantine that path, and
unknown billing suppresses specialist calls. Every Sonnet attempt counts toward
the two-attempt cap, including an explicit Sonnet pin; no silent pin fallback is
introduced.

## Tested behavior and stop boundaries

`tests/test_mixed_alternate_contracts.py` exercises actual `run_episode` calls for
ordinary purchase, insertion/postapproval stockout, purchase rejection, price
increase, grouped alternatives, coupled shared-SKU/seller/voucher/budget repair,
a delivered budget cut, conditional consent, accepted unfinished orders,
quantity-less documented operations and a separate nonordering finish. Additional
adversarial contracts cover dispatched-scope mismatch, unrelated consent text,
negated/unknown no-order results, stale/partial/unauthorized revisions, soft-OR
escape, incomplete/operator-omitting ledgers, exact duty prerequisites, explicit
confirmation scope, variant refresh and nonthinking/cost limits.

`tests/test_mixed_candidate_parity.py` runs both actual `agent_main` functions
against the same scripted worlds and outcome/budget assertions. Its 24 cases
cover six recovery conditions including quantity two, three conditional consent
cases, grouped components, coupled SKU/voucher recovery and accepted unfinished
orders. These shared cases establish those specific offline contracts; they are
not a general feature-equivalence or model-extraction measurement.

The runtime has explicit conservative stops:

- At most 80 inference attempts and the actual environment step limit, with a
  270-second local deadline and dispatch reserve; two model repair proposals per
  turn and three consecutive unresolved proposal rounds stop the episode.
- At most 4,096 joint basket/choice proof combinations, logical-tree depth 20 and
  inference request size 450,000 UTF-8 bytes. Exceeding these bounds retains an
  unresolved outcome; it does not select a guessed winner.
- Identical reads are bounded in unchanged request/cart/approval/fact context.
  Relevant revisions or a required postapproval refresh open a new context.
- Complete inventory requires an actual complete-enumeration contract, matching
  actual total and `has_more:false`. Generic BM25/top-k counts do not prove a
  global optimum or no-fit. Unsupported pagination guarantees remain unknown.
- Attribute objectives support explicit comparable lexicographic or Pareto axes;
  payable-total objectives require current comparable cost evidence. Unsupported
  ordering semantics and units remain unresolved.
- Unknown business effects currently remain guarded. Generic external status
  reconciliation is not implemented in this alternative; an arbitrary status
  label cannot clear uncertainty. Actual refusal/acceptance declarations are
  recognized on their original business action. The tests do not claim every external status
  API or every natural-language revision shape is supported.
- The JSON-schema validator handles common object/array/scalar/ref/combinator,
  enum and range/string facets; unusual unsupported schema semantics may require
  a new grounded adapter. No particular tool name or product-domain lookup is
  used to infer missing arguments, requirements or answers.

No network/paid inference, live race/practice run, natural-language extraction
accuracy, measured latency/cost saving, submission integrity threshold or server
acceptance is established by these offline fixtures. Source size/model/import
preflight and preservation/build validation are separate delivery gates owned by
the six-candidate integration step.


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
