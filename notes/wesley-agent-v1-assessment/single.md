# Independent assessment of Wesley's single agent_v1 review

Assessment date: 2026-12-04. This assesses the unchanged
[original review](../../miners/01_single_precision/REVIEW_Wesley_agent_v1.md),
not a subsequent implementation. All source line numbers below refer to the
[reviewed snapshot](../../miners/01_single_precision/agent_v1.py), 197,752 bytes,
SHA-256 `4cfa75d88b2cea95643ab422e504ca1837ab8e45bd1c60af9d6427f5126a7b9b`.
It remains byte-identical to the implementation source and active single agent.

The review identifies real completion and robustness gaps. Its blanket fixes
for nulls, purchase errors, unanswered clarification, parent facts and arbitrary
reference variants would weaken existing evidence gates. Those extensions are
not accepted. An unfinished episode, an unsafe purchase, a deliberately unknown
outcome and an unmeasured performance concern are distinguished below.

## Evidence and limits

[probe_single.py](probe_single.py) and [probe_single.json](probe_single.json)
record **69 independent probes: 53 through the reviewed `run_episode`, 16 direct
helper checks**. They use local scripted model/environment responses and the
private ordinary-schema fixtures. They do not execute archived/winner agents,
contact a provider, spend inference money or modify runtime code. They are new
reproductions, not replays of Wesley's unavailable `review5` scratch scripts.
The recorded environment actions and helper level make that distinction explicit.

Run from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-agent-v1-assessment/probe_single.py
```

Eight existing focused tests also passed (`8 passed in 0.16s`): contract-backed
refusal recovery, ambiguous nonterminal purchase protection, explicit false
coverage rejection, exact valid spans, verified argumentless checkout, and the
three generic/negated bounded-decline negatives. Their selected test names are
listed at the end. The root integration separately reports 1,409 passing tests;
this assessment did not rerun the broad suite or Wesley's 300 fuzz trials.

These are deterministic behavior checks. They do not establish extraction error
rates, hidden-need recall, real latency, race score or server acceptance. Exact
Wesley step counts may differ from these independently constructed fixtures.

## C1 — Partially supported: brittle clause validation, incorrect target premise

The offset/punctuation failures are confirmed. At lines 604–613 every
non-whitespace character, including a final period, must be covered by an exact
slice; an invalid target is rejected. `C1_offset`, `C1_punctuation` and the three
alias cases each take zero environment steps after two compile calls. The valid
ledger finishes in four steps. The repair at 2880–2885 supplies only a generic
validation explanation. Protocol line 338 does not enumerate the reserved names
accepted at 604. These are concrete robustness and protocol-documentation gaps.

The assertion that the decline sentence has **no valid target** is incorrect.
`known` includes item IDs as well as condition/duty IDs and reserved targets.
`C1_item_target_for_decline` assigns the exact sentence to item `1` as `hard` and
passes validation. This counterexample proves target acceptance, not that any
arbitrary ledger association faithfully implements every obligation. Generic
"Nothing found" still does not authorize a bounded inventory claim.

Accept a uniquely occurring verbatim quote as a safe source from which to derive
its span, publish accepted targets, and return a field/clause-specific repair
diagnostic. Reject ambiguous/repeated-quote rebinding and never discard an invalid
ledger, `unresolved` clause or explicit `coverage_complete:false` to finish.
Acceptance: unique-quote off-by-one recovery completes; ambiguous placement,
missing substantive clauses and explicit incomplete coverage remain blocked.
The review's claim about non-thinking models' offset error frequency is plausible
but unmeasured here; a critical live failure rate is not established.

## C2 — Partially supported: null handling fails, normalization needs semantics

All listed boundary classes are reproduced independently:

| Boundary | Result in these probes | Source |
|---|---|---|
| Request `constraints`, `procedures`, `opening_claims`, `conversions` | Caught `TypeError`, zero steps, one model call | 468, 487, 523, 528 |
| Request `searches` | Caught `TypeError` on first discovery, zero steps | 2469 |
| Request `objective` | Caught `AttributeError`, zero steps | 529–531 |
| Request `choice_groups`, `fallbacks`, `relations` | Two rejected compiles, zero steps | 540–598, 2880–2885 |
| Observe `records`, `events`, `conversions`, `number_formats` | Caught `TypeError` after first search result | 1124–1140, 1156 onward |
| Relation `relations`, row `values`, row `bindings` | Caught `TypeError` after opening a product | 1454–1468 |
| Reply `answers`, `changes`, `conditions`, `transactions` | Nontrivial approval remains pending | 1903–1909 |

These exceptions are contained by `run_episode` at 2990–2999; they do not escape
the public entrypoint. Exact `Yes` can take the shortcut at 1893–1898 without
needing those optional extraction fields. Thus "consent is never recognized" is
specific to the malformed interpreted-reply path, not every reply.

**Reject blanket null-to-empty conversion.** A null constraints/objective field
does not prove the initial request had no constraints/objective. Counterexamples
`C2_unsafe_empty_constraints_counterexample` and
`C2_unsafe_empty_objective_counterexample` manually simulate that proposed repair:
the former buys blue despite an explicit red request; the latter buys the
30-credit item despite a cheaper 20-credit alternative. The current null block
avoids those purchases. Normalize only genuinely optional empty metadata with a
defined absence meaning; repair source-bearing duties/conditions/objectives,
preserving unresolved state when completeness cannot be proved. Acceptance:
benign optional nulls recover, explicit red/cheapest/approval duties never vanish,
and malformed fields receive a bounded typed repair rather than aborting early.

## H1 — Partially supported: no-order contract precedence gap; blanket fix rejected

`H1_unscoped_error` stops with `purchase_uncertain:true`; the flag control removes
the unavailable cart line, selects `b`, reapproves and completes. This is a real
behavior difference, but absent `recoverable` is **not the only recovery path**.
`H1_declared_refusal` declares `refusal_path:["refusal"]` with an actual description
guaranteeing no order. It recovers to `b` without the flag. Existing semantic test
`test_historical_unchanged_contract_shape_recovers_without_nine_rejections` also
passes. Lines 815–843 implement this contract-backed path.

An additional definite defect is independently reproduced: `H1_declared_error`
declares that the actual `error` field guarantees no order and binds
`refusal_path:["error"]`. `normalize_result` classifies it as refused, but
`failed_action` already latched `purchase_uncertain` at 779–780, and the later
normalization does not clear it. The next loop stops at 2904. A valid no-order
contract therefore fails to override the earlier tentative error latch.

Reject "every delivered error plus finished:false proves no order." The upstream
miner guide's non-running guarantee is for unknown tools, invalid arguments and
over-budget calls; it does not guarantee every business `error` payload has no
effect. Session forwarding does not establish that either. A delivered order may
have uncertain effects while the session stays open. Preserve uncertainty when
the actual contract cannot establish rejection; transport ambiguity remains
separate. Accept normalization before effect-latching, with exact contract-backed
no-effect precedence. Acceptance: declared refusal/error no-order outcomes recover
with fresh stock/cost/approval, while ambiguous outcomes never issue a speculative
second order. No identical rejected-context loop may be reintroduced.

## H2 — Confirmed gaps in quantity/tool shape and scoped parent facts

`H2_no_quantity_cart_schema` removes only the unsupported quantity property/binding
from an otherwise working cart fixture. `sync_cart` still passes `quantity` at
2611; `arguments` rejects the unbound value at 711 and the episode stops with a
caught `ValueError`. This is not a hypothetical tool: the recorded TF6
`bootstrap.policy_view.tools[6]` declares only `product_id` and `sku`.

The independent id/SKU order control completes with "Order one exact listing."
but all three equivalent numeric/single wordings fail at the literal regex in
2767. TF6 `tools[9]` describes placing the order for a variant in the cart, and
does not include that literal one-unit guarantee. The actual contract also has
optional structured justification; a future adapter must preserve any requested
reason duty rather than use a quantity repair to skip it.

The `H2_parent_fields` helper uses the same `facts` key for parent and variants.
The parent's `model:M` disappears from variant attributes; the variant keeps only
its own color. Lines 1024–1027 intentionally avoid inheriting parent offers but
also omit shared parent facts. Parent raw context/title remain retained, so this
is not loss of the entire parent record.

Accept schema-grounded one-unit insertion/order and verified physical cart scope,
with actual unit semantics where the cart rows omit quantity. A missing quantity
field alone does not establish one unit, and omission is not valid for quantity
two. Preserve invariant parent facts with explicit provenance and variant
overrides, keeping parent price/stock out of variant offers. Unconditionally
merging every parent attribute would be unsafe if it is an aggregate or differs
per SKU. Acceptance must include real no-quantity schemas, count-two negatives,
wrong/extra cart lines, shared parent facts, and conflicting variant facts/offers.

## H3 — Partially supported: lexical effect classification is too narrow

Nine direct effect probes confirm that description variants "Respond/Chat/
Contact/Tell/Say/Reply ... shopper" on a neutrally named tool classify as reads;
"Send a short message to the shopper" classifies as message. Both read
descriptions containing incidental cart-add wording classify as cart because
758–759 precede the read-prefix check at 760. The reachable gates in `send` reject
using those misclassified tools as compiled message/search/detail roles.

However, **tool names alone do not cause the failure**. A tool named `respond`
with the recorded "Send a short message to the shopper" description passes.
The actual TF6 `message` description already passes; do not describe it as an
instance of this message-verb defect.

Accept broader affirmative shopper-message capability recognition and distinction
between actual effects and incidental examples/prerequisites. Reject blindly
trusting a compiler role, or blindly putting all read prefixes first: an actual
combined search-and-add tool is still mutating. Acceptance: ordinary affirmative
message/read descriptions work; seller contact, terminal/mutation smuggling and
combined-effect tools retain their actual authorization gates.

## H4 — Partially supported: unresolved targets/restoration; silence is not consent

`H4_field_instead_of_id` uses stable ID `shade`, actual field `color`, and a fresh
change targeting `color`. The update rejects, then `recover_pending` returns false
because only stable IDs are searched at 2326–2327. This is a missing repair path,
not permission to choose an arbitrary target when fields repeat across items.
`H4_retired_id` successfully withdraws `color`, records it retired, but a fresh
replacement on that retired ID cannot restore it (2141 onward). A source-scoped
restore or clarifying proposal is justified; preserve the prior full tuple and
require actual fresh restoration authority.

`H4_optional_nonanswer_False` reproduces the optional-question latch: a
counterquestion followed by generic "Yes, go ahead" leaves `clarify:1:color`
pending after a bounded actual value follow-up. The explicit `No preference`
control completes. Lines 2293–2314 and 2451 deliberately require an actual value
or no-preference answer. **Reject clearing this entry merely because its bounded
follow-up produced no value.** A non-answer is not evidence that the shopper has
no requirement. Preserve unresolved status; a shorter, precisely scoped recovery
or explicit abort/decline route is acceptable only if the task authorizes it.
Acceptance: unique field-to-ID recovery and fresh restoration work; ambiguous
targets, silence/counterquestions and unrelated yes cannot erase an obligation.

## H5 — Partially supported: demonstrated hidden-need miss, not general recall rate

The scheduling facts are confirmed at 2405–2431: generated unhinted questions stop
after two `clarify:` history entries; equal scores sort by the identifier, hence
field spelling. There is already a distinct-observed-value count in the score,
so field separation is not wholly absent; it does not identify which tied
property the shopper privately values.

`H5_hidden_oracle_hinted_False` gives three differing observed fields (color,
ports, wifi_standard), three available questions and a scripted shopper whose
latent requirement is wifi_standard 6. The agent asks color and ports, receives
actual no-preference answers, uses two questions and buys Wi-Fi 5. With a grounded
wireless hint the control asks wifi_standard, obtains the actual requirement and
buys Wi-Fi 6. This demonstrates a real miss **against that explicitly supplied
latent fixture oracle**. It does not show that any unasked field is a hard
condition, identify live-world hidden needs from product prevalence, or measure
the missed-need rate. This independent fixture also uses coherent request text
without an initial hard color condition.

Accept bounded information-seeking with observed fields, explicit hints, candidate
partitions, tool/question limits and finishing/reapproval reserves. Reconsider
the fixed two-question cap when actual reserve allows more useful acquisition.
Reject a universal "ask every field at once" fix: tools may forbid multiple
questions, replies may be partial, and all fields may exceed schema/step limits.
If bundling is actually allowed, keep each field's value/no-preference/unknown
separate. No limited question policy can guarantee discovering an arbitrary
unstated preference without a sufficient reply channel. Acceptance should test
the supplied hidden oracle, irrelevant fields, partial bundled replies and
one-property-only tool contracts; do not add a product-to-property lookup table.

## H6 — Confirmed add/replace inconsistency; wrong-purchase extension rejected

`H6_soft_add` rejects actual "I'd prefer blue if possible" with `hard:false`;
`H6_soft_replace` on the same new-condition target accepts it as soft. The outer
guard at 2055–2062 rejects `if` before dispatching `add`; the legacy path at 2151
allows a soft hedge. This is a concrete inconsistent interpretation/completion
gap. A source-preserved soft add should work, retaining all unrelated hard
requirements and reinterpreting candidates under the actual preference.

The review's own H6 says the rejected add **stays pending and never finishes**.
That does not establish the summary's second "wrong purchase" route. A different
fixture where the extractor omits the preference would require separate evidence.
Reject wholesale conditional acceptance: "only if blue" is not the same semantic
kind as "prefer blue if possible". Acceptance: harmless soft hedge adds a soft
condition; hard conditional clauses remain accounted for and cannot approve an
unchanged cart. Existing hard red must not be deleted to satisfy soft blue.

## Medium findings

| ID / verdict | Independent evidence, correction and accepted repair |
|---|---|
| **M1 — Partially supported** | `M1_fresh_row_and_recurring_event` performs 25 detail reads and remains unfinished. Record ingestion at 1136 precedes unconditional event invalidation at 1140–1153, and recurrent notices have no identity/order handling. Accept event identity, scope/order and actual-freshness reconciliation with bounded refresh. Reject "never invalidate same-step records": the same response can explicitly say an event occurred after and invalidated those values. Test repeated old notice + fresh row separately from a genuine new mutation, bare event and contradictory/stale row. |
| **M2 — Partially supported** | `M2_reference_exact_sku_False` makes 26 reads and cannot resolve a one-variant reference without a SKU; explicit SKU `R` completes in five steps. Both acquisition (1098) and comparison (1383) look up the exact `(id, sku-or-empty)` pair. Accept unambiguous single-variant or field-agreement reference resolution with provenance, or ask which SKU. Reject "match any opened listing": multiple reference variants can disagree, and choosing one changes the requested comparison. Bound futile repeated acquisition. |
| **M3 — Partially supported** | A straightforward contract-backed `reply:Yes` message wrapper **completes**, one question/five steps, contradicting a universal extra-confirmation claim. When price changes after the first approval, `M3_message_contract_after_reselection` reapproves at 31 credits but stops with `revision:nested:3`: the earlier plain approval was also queued as an independent nested revision, and empty changes become unresolved (852–900). Accept deduplicating the same actual shopper response and interpreting its approval/changes together. Reject ignoring every message-role result contract; a declared nested field can contain a real new requirement or a reply not available through an ordinary wrapper. Preserve such changes before terminal action. Wesley's exact extra-confirmation fixture remains unavailable, so its precise cause/count is not claimed reproduced. |
| **M4 — Partially supported** | Lines 680–685 conservatively require coverage before lower tiers. `M4_exact_sku_fallback_complete_False` blocks a narrowly requested exact `(product a, SKU A)` whose observed stock is false, while the complete-enumeration control selects `b`. A finite exact-identity tier can be discharged without catalog-wide enumeration when its whole identity set is proved unavailable. That narrow enhancement is justified. A red color/model tier spanning unknown other SKUs still needs scoped availability evidence; one stockout or BM25 exhaustion cannot discharge it. Preserve all hard predicates and the separate global objective gate. |
| **M5 — Confirmed wording gap** | Three actual-entrypoint controls use identical full observed rows/counts. "Returns all products" declines the 150-credit item under budget 100. "Returns all matching products" and "Returns every matching item" stay unfinished. The affirmative enumeration regex at 1223 omits `matching` (and singular `item`). Accept the declared matching scope with reconciled pages and actual query semantics; do not convert every matching scope into whole-store coverage. Top-k/negated/incomplete scopes remain unknown. |
| **M6 — Partially supported** | There are existing time guards: a 270-second deadline (375), eight-second inference guard and deadline-bound timeout (220,233), cheaper finishing routing below 60 seconds (217), plus environment step/question reserve (725–742). Thus "no time reserve" is too broad. There is no reserve calculated for remaining finishing model calls/procedures. `M6_simulated_twenty_seconds_per_model_call` advances a deterministic fake clock: after 14 calls/280 simulated seconds, an approval has been obtained but no purchase completes. Accept bounded essential inference/procedure reserve and earlier avoidance of optional work; never omit hard evidence or current consent to finish. This is a latency sensitivity probe, not measured provider latency or proof 20 seconds is typical. |

## Low findings

| Claim / verdict | Decision |
|---|---|
| **L1 pin + empty model chain — Confirmed** | `L1_empty_pinned_chain` produces `IndexError` before any dispatch: `chain` filters quarantine at 195; the pinned loop still iterates twice and indexes an empty list at 219. The public entrypoint catches this class, so it is a safe-unresolved diagnostic bug, not an escaped exception or fallback to an unapproved model. Return explicit no-approved-route metadata with zero calls. |
| **L2 long quoted recovery — Confirmed** | `L2_long_recovery` places a 178-character actual pending quote under a 200-character message schema. `recover_pending` cannot fit the full question, emits `revision_recovery_does_not_fit_schema` and sends no call (2334–2340). Use bounded source-scoped wording/targeted components or `fit_message` alternatives without dropping the actual proposition. If identity cannot fit, keep unresolved. |
| **L3 wording glitches — Confirmed cosmetic scope** | Source 2231–2232 and 2432 prefixes `your requested` to a verbatim item quote, so `a router` yields awkward grammar. Unit normalization case-folds literal labels in the numeric helpers; lower-case `us cents` is not proof of wrong monetary conversion or an incorrect amount. Preserve literal display labels separately where useful. No correctness or score effect is demonstrated. |
| **L4 failed compile lacks episode event — Partially supported** | Invalid contracts returning false twice exit at 2885 before the final episode emit (2972); all five C1 invalid-ledger cases and the three null semantic containers record no episode event. A raised compile exception **does** emit a caught error event at 2992. Ensure one safe outcome event on every attempted compilation exit without logging raw prompts; do not claim all failed compiles are currently silent. |

## Shared statements and S1–S13 status qualifications

The real TF5/TF6 descriptions and schemas are primary evidence that no-quantity
cart tools, parent/variant records and changing stock exist; the root's
[shared source audit](shared.json) records the historical contract examination.
Those records do not establish their frequency in current sealed tasks or imply
that arbitrary schemas have the same unit/cart semantics.

The review's section 2.5 overstates "every no-fit request" under BM25: an actually
authorized bounded decline is implemented at 491–504 and covered by existing
tests. Generic "Nothing found?" is insufficient. Global cheapest with incomplete
competitive scope correctly remains unknown. More observed hits do not prove
global cheapest; neither top-k exhaustion nor the task's step limit proves no-fit.
"Largest known loss category" and 9/30 requests are not a measured live loss
distribution. Public qualifying request frequencies are not sealed-task success
rates. Wesley's regression-finish counts and independence figures cannot be
independently endorsed from unavailable scratch outputs; even a reproduced finish
count would not be a correctness rate or structural clearance.

| Prior ID | Assessment of the review's status statement |
|---|---|
| S1 | Partially supported: declared text stock/unit paths exist and have current regression tests. An unknown ungrounded currency equivalence is intentional, not evidence that adding a conversion table is necessary. |
| S2 | Partially supported: H2 is confirmed; one-unit wordings and no-quantity schemas need the scoped repairs above. Do not equate any order lacking a quantity parameter with one unit. |
| S3 | Partially supported: ordinary "Send ... shopper" works; H3 covers additional truthful descriptions. Names alone do not decide capability. |
| S4 | Partially supported: local non-purchase errors are handled, but the statement that orders require the flag is rejected by the declared-refusal counterexample. The declared-error precedence bug remains. |
| S5 | Partially supported: complete-scope decline exists; M5 wording acceptance is a real gap. A generic no-fit request does not override scoped proof requirements. |
| S6 | Supported in existing tested scope: identity/amount approval and refusal/reapproval guards exist, and selected current tests pass. Unavailable original `p09/p05` traces are not independently replayed. |
| S7 | Partially supported: target repair and retired-ID restoration gaps are reproduced. Clearing a non-answer is rejected. |
| S8 | Supported in tested scope: whole-reply/conditional accounting is implemented at 1922–1938. This does not establish full language coverage for every hedge/negation; H6 remains distinct. |
| S9 | Partially supported: observed-field acquisition exists; the bounded hidden-oracle miss and soft-add inconsistency are reproduced. No hidden-need recall rate follows. |
| S10 | Supported in source/tested scope: question/history state is retained across ordinary refresh; the unavailable complete e2e scratch trace is not replayed. |
| S11 | Partially supported: short approval alternatives exist; the long recovery failure is independently confirmed. Exact original 178-character-title metrics are not claimed reproduced here. |
| S12 | Confirmed as intentional policy: indeterminate dispatches disable specialist expansion at 191–195; a generic 503 can have uncertain billing. Do not label it a model-permission quarantine or assume a timeout/503 is free. |
| S13 | The public exception boundary and contained null failures are confirmed. The exact numerical claim "zero escapes in 300 fuzz trials" is unresolved without the original script/seed/output; this assessment did not replay it. |

The review's suite-shaped examples and reduced-step hidden-needs outcomes remain
unresolved as exact traces without their scripts. The new hidden-oracle probe
independently establishes a similar bounded-question weakness; it does not prove
the original task's private preference or scoring outcome.

## Accepted priorities and verification boundary

First repair schema/compile diagnostics and recovery, valid no-order precedence,
recorded cart/unit tool shapes and truthful capability classification. Then
repair source-scoped unresolved-target/restoration and nested reply deduplication.
Address recurrent events, reference resolution, finite identity fallback and
matching-scope enumeration without weakening unknown/global-optimum protection.
Improve hidden-question and deadline allocation using actual observed evidence
and finishing reserves. Implement all justified behavior in each family's own
architecture; retain the completed checkpoint as the comparison control.

Every accepted fix needs desired-behavior **and** adversarial tests. In particular,
completion must never come from silently dropping a hard duty/objective, clearing
a condition on silence, treating an arbitrary error as no effect, selecting an
arbitrary reference SKU or promoting a top-k search to global inventory proof.
No miner changes, branches, submissions, paid practice calls or commits were made
by this assessment.

Focused existing test selection:

```text
tests/test_single_semantic_update.py::test_historical_unchanged_contract_shape_recovers_without_nine_rejections
tests/test_single_semantic_update.py::test_ambiguous_nonterminal_purchase_is_not_replayed_as_new_order
tests/test_single_semantic_update.py::test_explicit_coverage_false_blocks_legacy_complete_true
tests/test_single_semantic_update.py::test_source_bound_clause_spans_allow_complete_valid_request
tests/test_single_round4_remediation.py::test_argumentless_checkout_uses_the_verified_cart
tests/test_single_round4_remediation.py::test_generic_or_negated_scope_never_authorizes_limited_decline
```
