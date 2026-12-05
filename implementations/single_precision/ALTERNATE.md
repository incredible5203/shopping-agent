# Independent precision candidate: obligation graph

Current source identity: **`single_precision.obligation_graph.v7`**. The latest changes and checks are
recorded in [the single remediation record](../../notes/six-candidate-r6-remediation/single.md)
and [the six-candidate delivery record](../../notes/six-candidate-r6-remediation.md).
The checkpoint descriptions and test totals below document earlier revisions;
they do not supersede that current record.

`alternate.py` is the standalone source for
`single_precision.obligation_graph.v1`. The repaired primary source is
`agent.py`, `single_precision.verification_fsm.v3`. Packaging maps these sources
to the current family `agent.py` and `agent_v1.py` review filenames respectively.
Those filenames do not replace the identity of the historically reviewed v1;
its original bytes and Git witnesses are preserved by the packaging workflow.

## Independent execution design

The alternative does not import, wrap, embed, rename or reorder the primary FSM.
Its source imports only standard Python modules and the supplied public
`src.agent.proxy_client.ProxyClient`. The commonality is the externally specified
shopping behavior and the `single.request/observe/relation/reply/search` JSON
boundary, allowing identical scripted environments and assertions to exercise
both implementations.

The alternative uses an immutable observation journal, a current offer/fact
index, scoped interpreted evidence and a repeatedly rebuilt `DemandGraph`.
Each graph node has dependencies, a witness state and optional evidence-acquisition
work. The graph's frontier selects an unproved dependency before its consumer;
the terminal node is unreachable while its eligibility, payable cost, procedure
or post-message refresh dependency lacks a witness. State changes rebuild the
graph rather than advance a named episode stage.

Procedure dependencies are real graph edges. Read procedures precede retrieval;
selected scope and current cost precede approval; the fresh approval and every
required duty precede final stock/offer refresh. Verified receipts bind actual
tool, arguments and source step. Relevant request/offer/cart changes invalidate
the corresponding cost, approval and refresh witnesses. A refusal-context digest
does not become new merely because the same offer was read again.

## Functional scope

- Scoped hard/soft predicates, grouped `all/any/not`, choice cardinality,
  ordered fallback and selected-item compatibility relations remain distinct.
  A withdrawn tree atom is removed without turning an OR branch into unconditional
  truth. Stock is checked against aggregate physical SKU quantities.
- Semantic membership/value evidence must cite current observed fields. An
  optional field-binding proposal needs a fresh scoped shopper confirmation.
  An absent numeric value or ambiguous reference SKU cannot be certified by a
  generic yes. Reference variants resolve only with exact identity or actual
  agreement of the referenced field.
- Price, literal monetary unit, current mandatory charges, quantities, seller
  rules and declared voucher flags are checked before eligibility. Final quotes
  bind the exact physical basket, current request/offer facts and supported
  validity. Negative/unknown charges and unexplained lower totals do not pass.
- Cart edits are separate graph demands. Actual cart lines are reconciled and
  unavailable/old lines removed before an alternative is inserted. Unit-only
  tools require a real one-unit contract and a known cart; quantity two cannot
  use the one-unit path. Approval and post-approval stockout trigger refreshed
  alternatives and fresh consent.
- Typed shopper updates apply atomically. Add, replace, withdraw and explicit
  strength changes preserve unrelated requirements. An actual soft preference
  such as "prefer blue if possible" stays soft. Field-name targets need a unique
  scoped confirmation; retired conditions need fresh restoration authority.
  A non-answer remains unresolved after its bounded follow-up.
- Actual no-order contract guarantees permit refusal recovery, including nested
  nonterminal refusal wrappers. A generic delivered business error or
  `finished:false` alone does not prove no effect. Transport uncertainty is
  retried only with the identical unresolved envelope, at most twice, then blocks
  further mutations. Wrong step/binding receipts are not accepted.
- Initial product observations build a revisable category/field profile with
  evidence, confidence and mixed/unknown states. It changes inspection order,
  observed-field question priorities and subsequent search proposals. It does
  not invent shopper requirements, conversions, product properties or eligibility.
- Exhaustive coverage requires an actual affirmative scope guarantee plus
  reconciled totals/pages. Missing/repeated cursors or changed scope/total cannot
  prove optimum/no-fit. Top-k results remain incomplete. A bounded decline needs
  an explicitly authorized finite search scope and actual candidate disproof.

## Inference and execution bounds

OpenRouter is the sole supported inference provider. Explicit pins accept only
Haiku 5.5, Sonnet 5 and GPT-6 Luna; `SANDBOX_MODEL` does not select a model. Each
request has the approved model's explicit non-thinking control. Thinking output,
wrong served model, refusal/error and incomplete output are rejected. There are
at most two attempts per extraction and two Sonnet dispatches per episode.
Unpriced or ambiguously billed responses disable specialist expansion. Request
shape failures are scoped; a generic HTTP status is not global permission proof.

Context uses the selected model's explicit bound, an estimate labeled as such,
output reserve and margin, together with a 360 KB prompt byte ceiling. Actual
usage and elapsed time are recorded separately from estimates. A 270-second
deadline, 80-call ceiling, real environment step/question allowances and essential
finishing reserves bound acquisition. They never authorize relaxing a requirement.

## Validation and limits

The same 104 external behavioral cases run against this source without weakening
their assertions or changing their worlds. They cover budget/quantity/stock,
membership, approval, revisions, final totals/vouchers, variants, references,
numeric evidence, tool effects, profile steering, cart workflows, transport
binding, pagination and unknown protection. The independent graph also has its
own actual-entrypoint tests in `tests/test_single_alternate_contracts.py` and
shares accepted-remediation behavior fixtures with
`tests/test_single_v2_remediation.py`; no runtime engine is shared.

These are offline scripted behavior checks, not a live extraction accuracy,
hidden-need recall, race performance, latency or provider-cost measurement.
Unseen language still depends on source-grounded typed extraction. Ambiguous
reference variants, unresolved duties/answers/charges, incomplete competitive
inventory and unsupported schemas remain unresolved. Candidate combination
enumeration is bounded at 4,096; an entire Pareto frontier requiring an unstated
output representation cannot be purchased as an invented basket. A limited
question channel cannot guarantee recovery of arbitrary unstated preferences.
No local stock check reserves an item or controls a future external price change.

The final task handoff records exact source digests, byte counts and test totals;
the packager records artifact provenance separately. Source size remains below
900,000 UTF-8 bytes with no compression, encoding, dynamic loading or padding.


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
