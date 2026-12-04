# Independent assessment of Wesley's mixed agent_v1 review

Assessment date: December 4, 2026. **Review decisions only; no miner repair is
implemented by this assessment.** Repository records are English.

## Exact target and evidence boundary

The reviewed [snapshot](../../miners/03_mixed_adaptive/agent_v1.py) is 371,771
UTF-8 bytes with SHA-256
`1c6ca9c726a69693eb8665c37b52e8194709dcdbdf49566669e42144b2fa4e3b`.
At inspected commit `fdb05b34de70965d0fa6c49cde55b45ad9ef4f54`, it is byte-identical
to the active mixed implementation. Wesley's
[original review](../../miners/03_mixed_adaptive/REVIEW_Wesley_agent_v1.md),
all candidate snapshots, active implementations, controls and older evidence
remain unchanged.

Wesley's `review5/*` and `v1-regression` scratch scripts were not available in
the committed repository. Their claimed 600 corruptions, exact 7/10/36-step
traces, 30-read run, 1.2–1.75 planner calls per step and cross-family similarity
measurements are **not independently replayed here**. Missing scripts do not
prove the claims false. The saved [independent probe](probe_mixed.py) executes
only our exact review snapshot and existing private invented-store fixtures.
Its [JSON evidence](probe_mixed.json) records 87 cases, including real
`run_episode` controls. Time is fixed in that script for reproducible bytes;
it does not measure latency. No winner source, paid inference, live environment
or network is executed.

## Decisions at a glance

| Finding | Decision | Valid scope and necessary correction |
| --- | --- | --- |
| F1: clause-ledger failure and flags | **Partially supported** | Malformed exact spans can exhaust initial planning before any action; reserved runtime targets are incomplete; inventory and clause coverage flags collide. Missing final punctuation does not fail this agent, the pending flag is repairable, and blindly dropping a ledger or bypassing prerequisites is unsafe. |
| F2: reply whitelist | **Confirmed**, with a narrower remedy | Ordinary affirmations remain unknown; some consent idioms become false and can exclude a valid candidate. Conditional/counterquestion replies must still remain unresolved. The exclusion is tied to current membership facts, not an immutable lifetime ban. |
| F3: confirmation deadlock/latch/flip | **Partially supported** | The budget-message reserve conflict, ordinary-reply latch and verbose confirmation are reproduced. A blue change after a fresh Yes to the exact explicit change question is not evidence of an unauthorized wrong purchase; before confirmation the old red rule remains. |
| F4: unflagged order errors | **Partially supported** | Undeclared alternative error shapes remain unknown and prevent another order. The claim that only `recoverable:true` can recover is false: a declared no-order result path recovers without it. `finished:false` plus arbitrary error JSON does not prove no effect. |
| F5: TF6/quantity-less order interface | **Partially supported** | The actual historical no-quantity cart schema is rejected by the cart-add gate; several unambiguous one-unit wordings are unsupported. This is a real compatibility gap, not evidence that every current world has that schema. Absence of a quantity argument alone cannot certify one-unit effect. |
| F6: cart-less approval phase | **Partially supported** | A cart-dependent `phase:approval` cannot run without an actual cart. Ordinary cart-less approval works with the supported initial/selection proposal phases; compile-time phase diagnostics need improvement. |
| F7: stock strings and Boolean/quantity predicates | **Partially supported** | The listed strings are unsupported; canonical Boolean equality and numeric stock quantity are different facts. Numeric stock 2 correctly passes the physical one-unit stock gate. Global string guessing or treating every Boolean as an arbitrary quantity would be unsafe. |
| F8: message/compare keyword roles | **Confirmed** for the listed contracts | The alternative message descriptions remain unknown and cannot supply shopper authority. TF6 `compare` is classified as search and cannot be relabeled as a full comparison under its present wording. |
| F9: bounded question text/diagnostics | **Partially supported** | The combined question lacks an independently shorter fallback, and generated advisory diagnostics are omitted from planner feedback. A 100-character schema succeeds for a short title, so a universal 100-character failure is false. |
| F10: whole-reply hedge scan | **Confirmed** | An independent soft cable wish makes a clear hard LED clause pending. Keep the extra wish and hard answer separately, rather than deleting either or accepting a positive substring. |
| Low: fallback under BM25 | **Partially supported / refinement proposal** | A lower tier requires scoped completeness in the current representation. One out-of-stock example does not exhaust an attribute-defined preferred tier. A truly finite exact-identity tier could support a narrower proof, but that identity scope must be established. |
| Low: explicit Sonnet pin | **Confirmed behavior; existing cost-policy limit** | The pin remains subject to the two-specialist-attempt and finishing/unknown-billing restrictions; no fallback is allowed. This is a usability limitation of the selected policy, not permission to remove its cost controls. |
| Low: repeated identical reads | **Confirmed**, frequency unverified | An independent run repeats the same search 26 times. There is no general duplicate-read suppression; a permanent ban would also suppress required post-change/approval refreshes. |
| Low: prompt size/planner rate | **Partially supported** | The actual planner prompt is 26,304 UTF-8 bytes and the independent stalled run reaches a 40 KB request. Wesley's precise rates and cost impact are unverified without his traces; the independent rate is different. |

## F1: coverage failures are real, but the proposed safety bypasses are not accepted

Source: [clause validation:2499](../../miners/03_mixed_adaptive/agent_v1.py#L2499),
[terminal gate:4374](../../miners/03_mixed_adaptive/agent_v1.py#L4374),
[repair loop:4824](../../miners/03_mixed_adaptive/agent_v1.py#L4824),
[bootstrap restriction:4850](../../miners/03_mixed_adaptive/agent_v1.py#L4850).

Independent `F1.*` evidence confirms an off-by-one span fails atomically and a
scripted model repeating that mistake produces two planner calls, zero actor
calls, zero environment steps and `initial_plan_unresolved`. Exact quote
matching and a whole-request omission ledger are intended safeguards; their
mechanical input/repair ergonomics need improvement. An uncovered final period
is accepted: this mixed implementation checks uncovered **alphanumeric**
characters at line 2513, so the cross-family punctuation claim does not apply
here. Narrative text must have an explicit context record, rather than be
silently skipped.

The known-target set contains installed requirements, procedures, item IDs and
protected request-rule names. `max_steps` is not a valid target in the current
ledger. Explicit canonical runtime-bound records for step/message limits and
no-fit procedure/scope would remove this mismatch. A tool/step limit already
provided by the actual runtime is not necessarily a new shopping attribute;
conversely, a stricter shopper limit must not be dismissed as context merely to
make coverage pass. The model must preserve its actual meaning and authority.

`coverage_complete` already means **inventory** completeness for search and
optimality. Line 2517 also reads it as clause completeness when `clauses` is
present. This is a confirmed flag collision: a sound first-page plan can set
inventory completeness false and accidentally block both terminal outcomes.
Omitting `clauses` later does not clear the flag. The latch is not permanent:
a corrected full ledger with true inventory coverage clears it in the probe.
Separate request/clause/inventory completeness, keep explicit unresolved
request coverage blocking, and do not require a fictitious exhausted catalogue
merely to repair a request ledger.

Accepted follow-up: derive a unique quoted span deterministically; preserve
explicit scope and duplicates; return bounded offending-clause/uncovered-text
diagnostics; publish supported runtime targets. Mixed's existing repair
already contains `PlanValidationError`, the field and the reason, rather than
only an error class; it lacks the useful precise span/text context.

**Rejected remedies:** dropping any malformed ledger and then treating the
request complete would erase an omission warning. An explicitly unresolved
ledger must remain pending until repaired. Likewise a read-only bootstrap is
not automatically permitted: an actual before-search read/message/approval
requirement can forbid that search. Replace an overbroad keyword veto only
with a verified prerequisite-aware path, not unconditional search permission.

## F2: distinguish ordinary idioms, real denial and conditional replies

Source: [polarity:24](../../miners/03_mixed_adaptive/agent_v1.py#L24),
[evidence-question bindings:1644](../../miners/03_mixed_adaptive/agent_v1.py#L1644),
[membership observation:1667](../../miners/03_mixed_adaptive/agent_v1.py#L1667),
[procedure completion:3729](../../miners/03_mixed_adaptive/agent_v1.py#L3729).

The independent phrase matrix reproduces every listed parser result. `Yes.`
and `No.` work; `No thanks.` works, while `No, thanks.` is unknown. Ordinary
`Yes, please proceed.` is unknown. `No problem, but please hurry.` becomes
false, and an actual combined membership question records the valid widget as
`nonmember`. This is a concrete semantic denial error, not merely cautious
nonapproval. When the relevant title/identity facts change, the confirmation
snapshot no longer matches and membership becomes unresolved again; "for good"
is an overstatement.

The independent real-controller controls buy on `Yes.` and do not buy on
`Yes, please proceed.` or the consent idiom. Our step counts differ from the
unavailable Wesley traces, so only the behavior is independently reproduced.

Do not make every `No need`/`No worries`/`but` reply unconditional consent.
`No need to buy it` can withdraw a purchase; `No worries, but could you confirm
the price?` asks for information and does not authorize the old price. A
bounded interpretation must bind the full actual response to the exact
question, separate affirm/deny/condition/other clauses, and retain every
condition. A simpler re-ask is reasonable only with actual remaining message
and finishing reserves; an unresolved reply is not permission to omit a duty.

## F3: reserve/latch confirmed; the alleged wrong purchase is not established

Source: [ordinary budget form:2712](../../miners/03_mixed_adaptive/agent_v1.py#L2712),
[confirmation creation:2751](../../miners/03_mixed_adaptive/agent_v1.py#L2751),
[answer application:2810](../../miners/03_mixed_adaptive/agent_v1.py#L2810),
[authority conversion:2725](../../miners/03_mixed_adaptive/agent_v1.py#L2725),
[message scheduling:4306](../../miners/03_mixed_adaptive/agent_v1.py#L4306),
[repeat guard:4330](../../miners/03_mixed_adaptive/agent_v1.py#L4330).

`Actually, I can only spend 80 credits now.` does not match the direct-budget
regex, although `Actually my budget is now 80 credits.` does. With one message
remaining and one required approval reserved, the runtime-generated blocking
confirmation is rejected as `questions reserved for required process`.
Calling it required in the work queue does not change the generic optional
`Procedure` used by the guard. This proves the reserve conflict. It does not
make it permissible to spend two messages from a one-message budget; combining
revision and a precisely described new purchase proposition, where allowed,
or a direct grounded same-unit interpretation is the relevant repair.

`Yes, that's correct.`, `Yes, please change it.`, `No, keep it at 100.` and
`No, thanks.` leave the budget pending and the identical question cannot run
again. The simple `Yes.` and `No.` controls respectively apply and reject the
revision. Unresolved ordinary answers therefore have no useful permitted
recovery in this path. Preserve the target-specific pending record while
adding supported interpretation or one genuinely simpler bounded re-ask.

The negated-change probes deliberately supply the same erroneous model patch
that Wesley describes. For both `keep red, not blue` and `Do not switch to
blue.`:

- Before confirmation, red is retained and buying blue is blocked.
- `No.` to the generated change question clears that attempted revision and
  retains red; the blue product still fails.
- `Yes, keep red.` is unresolved and does not install blue.
- A fresh `Yes.` to the **explicit question asking to change red to blue**
  installs blue and permits its purchase.

The last result is reproducible, but it contains fresh shopper authorization
for the stated new decision. It does not, by itself, prove an unauthorized
wrong purchase or a negation-to-affirmation implementation flip. The mistaken
premise is treating the original rejection as the last authoritative response
while ignoring the later answer to a different explicit proposition. An ideal
shopper who wants to keep red should answer that change proposition No. The
recorded hidden task evaluator/actual shopper simulation for this scenario is
not supplied, and readability can influence how a real model answers.

The JSON-heavy confirmation is a confirmed usability risk and should be made
plain and single-proposition. "Keep red?" reverses the proposition; its Yes
must mean retain red, and its No must not silently mean authorize blue.
Preserve the exact question, target tuple, fresh answer and source when making
that improvement. Do not silently drop pending revisions simply because the
first statement contained negation.

## F4: exact effect evidence matters more than a particular error flag

Source: [result contract:2264](../../miners/03_mixed_adaptive/agent_v1.py#L2264),
[outcome classification:2291](../../miners/03_mixed_adaptive/agent_v1.py#L2291),
[unknown-effect gate:4292](../../miners/03_mixed_adaptive/agent_v1.py#L4292),
[reconciliation:3750](../../miners/03_mixed_adaptive/agent_v1.py#L3750).

The explicit recoverable-code control is narrow. Unflagged `out_of_stock`,
an error sentence explicitly saying no order was placed, and
`status:failed, ordered:false` without a bound result contract remain unknown
in our helper probes. A real-controller unflagged control also remains
unfinished after the initial refusal.

However the **same unflagged error** is classified refused and recovers to a
valid replacement when the actual tool description declares `error` as a
definite rejected/no-order result and `result_contract.refusal_path` binds
that actual field. The independent entrypoint completes this case. Thus
"only the invented recoverable flag recovers" is false. This capability was
already part of the reviewed implementation and the semantic regression suite.

Accept a repair to recognize additional actual declared no-effect shapes,
possibly with a bounded grounded interpretation, and avoid spending approval
messages before effect uncertainty is reconciled. Preserve source, action and
known/unknown effect distinctions. Do **not** implement the proposed blanket
rule that every delivered error with `finished:false` proves no order. An
error may describe a failed receipt after a commit. Session termination and
business acceptance are independent; inner success alone also proves neither.
The upstream miner guide's "don't run" guarantee applies to specified
pre-execution validation/budget failures, not every arbitrary business-error
payload. A known accepted order must also never be retried just because the
session remains open.

## F5: the historical tool-schema compatibility gap is supported

Source: [cart add gate:4350](../../miners/03_mixed_adaptive/agent_v1.py#L4350),
[terminal lines:4244](../../miners/03_mixed_adaptive/agent_v1.py#L4244),
[TF6 fixture](../../../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json).

The fixture's actual `add_to_cart(product_id,sku)` has no quantity parameter;
the actual cart rows also omit quantity. Binding this real schema as cart_add
is rejected at line 4351 before any invented observation/model answer is
needed. The request names headphones without a numerical quantity; the record
cannot be described as a current world universally requiring an explicit
quantity argument. The fixture provenance is historical runtime 0.2.0,
verifier 0.3.0 and `oro.env.v3`; it is valid evidence of a real contract shape,
not a current live-task replay or prevalence measurement.

The one-unit regex recognizes `Order one listing.` but misses `Place an order
for one listing.`, `Purchase a single listing and finish.` and `Order the
listing (one unit)`. Extending clearly stated singular operation semantics is
justified. A real verified cart is already a supported quantity scope for
cart-based ordering without an identity-path projection; the independent
control returns its actual line. An empty cart is not inevitable for every
quantity-less order interface.

For this historical add/order flow the required cart construction is genuinely
unsupported. Repair the operation adapter and cart-row interpretation from
actual declared/observed one-unit semantics. **Do not infer a one-unit mutation
merely because a quantity parameter is absent and the shopper wants one.**
An absent parameter alone says nothing about a tool's default batch size or
whether repeat additions accumulate; actual cart reconciliation must establish
what happened. Preserve exact SKU, aggregate stock and actual cost/approval.

The separate-order-plus-session-ending-tool claim is code-supported as another
interface gap: current terminal-role guards do not represent a distinct
non-purchasing `finish_only` effect after an accepted order. Such an effect
needs its own actual contract and prerequisites. It must not be emulated by
retrying a purchase, treating an unknown purchase as refused, or relabeling
an order tool as a read. No full hidden TF6 execution is claimed here.

## F6: a cart-dependent phase is not ordinary cart-less approval

Source: [procedure phases:2942](../../miners/03_mixed_adaptive/agent_v1.py#L2942),
[proposal binding:3700](../../miners/03_mixed_adaptive/agent_v1.py#L3700),
[planner phase contract:2054](../../miners/03_mixed_adaptive/agent_v1.py#L2054).

The cart-less helper with `phase:approval` is blocked by `this duty requires an
actual current cart`. The same real selected proposal with `phase:selection`
or `phase:initial` is allowed. The broad claim that cart-less approval itself
is unsupported is therefore rejected. The supplied phase protocol uses
cart/quote/approval for actual cart, payable quote and fresh process evidence;
it is not merely a spelling of the duty's approval purpose.

A model can nevertheless produce the unsupported phase and receive a runtime
block instead of a useful compile diagnostic. Validate capability/phase
compatibility and explain how a cart-less selected proposal is represented.
Automatic fallback is correct only when it preserves the actual shopper duty;
never replace a requirement to approve an actual cart/quote with a hypothetical
selection message.

## F7: stock parsing and quantity proof must remain separate

Source: [stock parser:39](../../miners/03_mixed_adaptive/agent_v1.py#L39),
[scalar comparator:903](../../miners/03_mixed_adaptive/agent_v1.py#L903),
[aggregate stock gate:1148](../../miners/03_mixed_adaptive/agent_v1.py#L1148).

The unsupported strings are reproduced exactly. `Only 2 left` parses to 2;
`@stock eq true` then fails literal Boolean equality, while `@stock ge 1`
and the physical one-unit stock gate pass. `In stock` parses true and passes
the one-unit stock gate, while numeric `ge 1` is unknown. These are concrete
type/normalization boundaries, not evidence that the miner universally misses
stock or that parsing itself turns two available units into out of stock.

Add field/contract-grounded availability interpretation and keep explicit
quantity evidence separate from a Boolean availability fact. An `in stock`
request need not create a redundant literal-Boolean predicate on a numeric
quantity field; the actual quantity stock gate remains mandatory. Never map
arbitrary `yes` or text outside a declared stock field to availability, or
interpret Boolean true as enough for two shared allocations. Actual TF5/TF6
records show Boolean stock, so current frequency of the text forms is unknown.

## F8: valid descriptive message contracts are overblocked

Source: [catalog inference:369](../../miners/03_mixed_adaptive/agent_v1.py#L369),
[authority effect gate:4273](../../miners/03_mixed_adaptive/agent_v1.py#L4273),
[comparison gate:4284](../../miners/03_mixed_adaptive/agent_v1.py#L4284).

With the opaque tool name `Relay`, all five listed descriptions are classified
unknown; `Send a message to the shopper.` is the positive control. A planner
message role cannot repair the unknown effect because the authority gate
requires the actual catalogue role to be message. This is a confirmed
schema/description coverage limitation. Ground role inference in the supplied
effect, recipient, parameter and result semantics while retaining protection
against seller data and mutations masquerading as messages.

The historical TF6 `compare` description says side-by-side raw product facts,
but the catalogue assigns search and the guard forbids a full compare role
without the narrower full/complete-attributes wording. `view` and stock/cart
reads can receive separate explicit roles where supported; the comparison
failure does not prove that every possible acquisition route is blocked.

## F9: a shorter combined proposition and observable diagnostics are needed

Source: [combined question:1587](../../miners/03_mixed_adaptive/agent_v1.py#L1587),
[schema fallback:1622](../../miners/03_mixed_adaptive/agent_v1.py#L1622),
[context assembly:4574](../../miners/03_mixed_adaptive/agent_v1.py#L4574).

`text` and `concise` are assigned the same combined string, so the second
attempt cannot help a long title under a restrictive message schema. Our
100-character short-title question fits and is queued; the longer observed
title does not fit and records a diagnostic. At 200 characters it fits. Thus
"maxLength 100 is never sent" is too broad, but the missing fallback is real.
A concise exact-identity/kind/quantity/payable proposition is acceptable only
if it keeps every qualifier and the purchase proposition; fixed wording
cannot be shortened arbitrarily.

`advisory_diagnostics` receives failed-question explanations but is not included
in planner `guard_feedback` or otherwise consumed as corrective feedback in
this path. Export a bounded relevant diagnostic rather than silently losing
why a generated question was omitted. The ordinary membership question's
empty-qualifier and attribute JSON are a readability/size concern; its existing
shorter fallback already works in some cases, so preserve that supported path.

## F10: independent clauses must be interpreted independently

Source: [whole-reply hedge scan:3478](../../miners/03_mixed_adaptive/agent_v1.py#L3478).

With an actual observed technology field, `LED only.` installs a new hard LED
condition. The same quoted hard clause inside `LED only. I would prefer a long
cable too.` instead leaves LED pending because `prefer` is scanned over the
whole reply. This confirms the overbroad scope. The additional cable wish is
not permission to soften the technology requirement. Parse/source both clauses
and keep a conditional scope where it actually applies; accepting an isolated
positive span while discarding its real condition would be the opposite bug.

## Low claims and shared conclusions

**Fallback completeness.** [Fallback proof:2568](../../miners/03_mixed_adaptive/agent_v1.py#L2568)
requires complete relevant inventory for lower tiers. This is correct for an
attribute-defined tier such as red BL22B when only one red example is known
out of stock. Other qualifying red SKUs may still exist. A task whose first
tier truly names one exact, observed identity can support a finite scoped
proof; implementing that scope is a feature/refinement, not justification to
remove all completeness checks. The exact proposed BM25/exact-identity probe
was unavailable, so its task-specific conclusion is unresolved.

**Sonnet pin.** [Policy:2097](../../miners/03_mixed_adaptive/agent_v1.py#L2097)
and [attempt gate:4609](../../miners/03_mixed_adaptive/agent_v1.py#L4609) return no
model once two specialist attempts are used, even with an explicit Sonnet pin.
The existing [cost policy](../inference-cost-policy.md) explicitly caps every
Sonnet HTTP attempt at two and forbids silent fallback from a pin. The probe
confirms this boundary. Document the consequence of that pin or make a separate
user-authorized policy decision; do not silently disable the cap as a review
repair. Finishing and unknown billing can restrict it earlier too.

**Repeated reads.** The independent stalled actor/plan repeats an unchanged
search 26 times and finishes unresolved. The existing
[observation bookkeeping:4978](../../miners/03_mixed_adaptive/agent_v1.py#L4978)
invalidates stale queued work but does not deduplicate all new actor proposals.
Bound same-context redundant reads while preserving current offers, newly
changed stores, outstanding action reconciliation and required postapproval
stock refresh. A read can be both byte-identical and necessary later.

**Payload and planner rate.** The actual planner prompt is 26,304 UTF-8 bytes.
The independent stalled run's largest request is about 40 KB; its 17 planner
calls / 26 steps is about 0.65, not the review's 1.2–1.75. This does not refute
higher rates on other fixtures; those traces are unavailable. Bytes are not
billed tokens, and no inference spend or latency is measured. Any later prompt
shortening must retain actual source authority, scoped requirements, current
cost/stock/consent and uncertainty; it belongs to controlled refinement unless
a demonstrated budget/deadline defect makes it required repair.

**Shared §2.5.** Under an ordinary top-k-only interface, a global optimum/no-fit
may remain unproved. That selected safety policy is distinct from a parser or
recovery defect. Explicit bounded-search instructions and actual complete-scope
interfaces are separate supported cases. The claim that these are the largest
live loss category is unresolved without matched practice/race evidence; the
30 public queries and this scripted matrix do not establish its frequency.
Nothing here authorizes a paid practice run or a policy relaxation.

## Concrete follow-up decision

Accept targeted pre-refinement repairs to mechanical quote-span recovery and
coverage namespaces; exact runtime-limit/duty targets; bounded reply/independent
clause interpretation; confirmation scheduling and plain proposition binding;
actual no-effect result shapes; quantity-less documented operation/cart
contracts; phase/capability diagnostics; source-grounded stock and message/read
roles; and concise questions with visible diagnostics. Keep the three independent
architectures and existing cost policy.

Reject blanket removal of pending ledgers, unconditional bootstrap searches,
all-error-equals-no-order classification, automatic consent for every idiom,
blind one-unit defaults and phase fallback that changes a real duty. Treat
finite-identity fallback proofs, redundant-read control and prompt shortening
as scoped improvements whose acceptance needs behavioral and cost evidence.
The review's alleged wrong purchase requires a corrected authority-aware
fixture before it can be accepted as such.

## Reproduction

From `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-agent-v1-assessment/probe_mixed.py --check
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests/test_mixed_round4_remediation.py \
  tests/test_mixed_semantic_update.py
```

The first command verifies all 87 saved independent cases byte-for-byte. The
second command passed **84 existing mixed regression tests** against the
byte-identical active source. Neither result measures live performance.
The saved cases are probes with asserted controls, not 87 new pytest tests or
an independent replay of Wesley's missing scripts.
