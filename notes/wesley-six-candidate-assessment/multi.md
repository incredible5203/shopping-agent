# Independent assessment and update plan: multi six-candidate review

Assessment date: 2026-12-04. This is **assessment and planning only**. No candidate,
generated artifact, review, manifest or historical evidence was edited.

## Exact targets and method

The reviewed sources at `f85f1bc`, delivered at `36a046b`, remain the current
bytes at assessment HEAD `3aeecaca518479ce0840c89cd4baa1ea60f17933`:

| Target | Current implementation and byte-identical built artifact | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| M0 | `implementations/multi_optimizer/agent.py`; `miners/02_multi_optimizer/agent.py` | 198850 | `f75a7b8bb14bd6f5470c8251f67bee904287d1ac0b8a5d0a9b3d9b09f599ce08` |
| M1 | `implementations/multi_optimizer/alternate.py`; `miners/02_multi_optimizer/agent_v1.py` | 110402 | `7fa8a70405dd22ad090b119230db26409ec88ffcba307d99873b66a46415d85b` |

The identities remain `multi_optimizer.constraint_table.v3` and
`multi_optimizer.basket_frontier.v1`. References below use these exact current
source line numbers: **M0** means `implementations/multi_optimizer/agent.py`;
**M1** means `implementations/multi_optimizer/alternate.py`.

I read the complete original
[`REVIEW_Wesley_six_candidates.md`](../../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates.md).
The review-six commit contains only the three review documents. No review6 or
six-independence scripts are tracked or present in the targeted accessible
`/tmp/claude-0/-work--tensor-oro` scratch path. Consequently the following is
**independent reproduction, not a replay of P21/P23–P52**. Their exact fixtures,
241-second measurement, fuzz counts and race incidence cannot be reconstructed
from the review text alone.

[`probe_multi.py`](probe_multi.py) and [`probe_multi.json`](probe_multi.json)
record **90 independent cases: 84 through current `run_episode` entrypoints and
6 direct current-ledger proof cases**. Both current sources receive the same
external World/CartWorld contracts, shopper scenarios and scripted model output.
Only the selected implementation changes. All tools have ordinary schemas;
there are no agent-created environment certificates. A module-local clock
advances 0.1 seconds per deadline poll to expose no-action loops without waiting
270 real seconds. It is not a latency measurement. The two 4-by-10 entrypoint
cases have an explicit independent 8-second safety cap; their interruption is
recorded as such, not an actual episode timeout or Wesley's 241-second result.

The runner imports only active current sources and existing external fixtures,
rejects socket/network use, uses scripted inference, and verifies all twelve
active source/artifact hashes before finishing. It does not execute archived
agents. It preserves the approved model/non-thinking assertions in TraceProxy.

Reproduce from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-six-candidate-assessment/probe_multi.py
```

Rerunning the runner overwrites its new result file; `process_seconds` and the action count at a wall-clock safety interruption can change. Those timing fields are not normalized into a claim of exact replay. The controlled semantic comparisons and protected-source checks are the intended reproducible evidence.

These are diagnostic scenarios, not a pass/fail performance competition. M0
purchases in 19/42 entrypoint cases and M1 in 21/42; cases intentionally include
invalid contracts, hard negatives and a procedural violation. Those counts must
not be used to rank candidates. There are two reproduced uncaught `re.error`
results and two explicitly capped large-basket runs. No paid/live evaluation,
extraction-accuracy estimate or hidden-need recall rate was measured.

## Most consequential findings

The alternate's Pareto and no-progress defects are confirmed. A separate
**before-cart authorization bypass** is independently demonstrated below and
needs priority over liveness improvements. M0 also has real defects: textual
stock evidence becomes unusable after a disclosed requirement, natural fact
answers cannot resolve semantic conditions, and an obsolete consent condition
can trap a valid revised proposal. It is incorrect to treat the primary as
already defect-free.

The stronger review claim that a **disclosed** sugar requirement is dropped and
violated is not established by the available reproduction. My explicit sugar
and caffeine disclosures stop M0 safely with text stock; boolean-stock controls
buy the correct `c2`. A separate latent-need miss buys `c1` without ever receiving
the sugar instruction. Those are different failure classes, requiring different
acceptance tests and severity claims.

## M0: every finding/status row in section 3

| ID / subclaim | Verdict | Exact evidence and decision boundary |
| --- | --- | --- |
| H1 qualified approval | **Confirmed residual liveness defect** | M0:2161–2182,2190–2192,2265–2277. `qualified_scope_literal` finishes in8 steps; `qualified_scope_natural` stops in5 with the harmless actual answer “Yes, that was just a reminder.” The scope answer is forcibly replaced by `literal_answer`. The clarification wording includes “Does that add no new requirement”, so the readability criticism is supported. Preserve the guard against unmet/new conditions and require separate fresh order approval. |
| H2 condition replies; repeat fix | **Confirmed residual liveness defect; repeat repair supported** | M0:2193–2207 and2391–2419. `ordered_meaning_literal` buys in5 steps; natural “Yes, 20000mAh is plenty.” stops in3 even with interpreted yes and no contradictory explanation. The proposal is remembered, so it does not repeat. Literal-only interpretation was a safety repair for the preceding explanatory-negative wrong purchase; accepting arbitrary model booleans is not a safe inverse repair. |
| H3 negation fixed | **Supported within the tested contract; no universal guarantee claimed** | M0:2193–2207 keeps the atomic answer separate from the enclosing NOT. Current `test_multi_v2_remediation.py::test_not_material_atom_keeps_factual_polarity_and_full_explanation` supplies the positive and adversarial entrypoint cases. The new review reports the same controlled repair. A longer explanation is blocked rather than reduced to its first token. H2's liveness issue does not justify restoring the old polarity error. |
| H4 field order / hidden sugar | **Partially supported** | M0:2501–2541 ranks actual distinct values, coverage and then field name; tied alphabetical ordering is real. `unasked_hidden_sugar_four_fields` and its text-stock twin ask brand and caffeine, then buy `c1`; sugar is never disclosed. M1 asks all four observed fields and buys `c2`. This demonstrates different bounded acquisition behavior, not an already disclosed hard-condition violation, universal superiority of one ordering, or a need-detection rate. With two relevant fields and boolean stock, `hidden_sugar_True_own` asks sugar and buys `c2`. |
| H5 unmatched/title-backed needs | **Partially supported** | M0:1210–1217,2339–2364; current source test `test_title_backed_new_need_can_be_bound_without_inventing_missing_attribute` exercises successful title-backed recovery. Raw unresolved rows still render operation/target/current/proposed values directly; an absent proposal can display `None`. That is a real communication/repair limitation. A yes cannot invent a missing property, and genuinely unsupported bindings must remain pending. The exact P44 pending row is unavailable. |
| H6 recorded cart / other contracts fixed when declared | **Supported for declared shapes** | M0:587–615,740–780,934–961,2448–2499. Current comparative `test_quantityless_variant_cart_is_membership_not_an_increment_counter` covers quantity1 success and quantity2 negative. The new `approval_before_cart` CartWorld control finishes in12 steps, with approval before AddToCart. Bare IDs remain identity-only deliberately. This does not prove arbitrary descriptions or undeclared quantity semantics are supported. |
| H7(a) casing | **Partially supported** | M0:389–398. `kind_case_actual_quote` uses an actual exact quote `Widget` but normalized kind `widget`, and compilation stops at0 steps. This is recoverable label-grounding brittleness. `kind_quote_case` separately uses a model quote absent from the source; rejecting that quote is correct. Do not repair by making all provenance quotes case-insensitive. |
| H7(b) comma/period gaps | **Partially supported: strict protocol behavior, robustness opportunity** | M0:564–584. `coverage_gap_.` stops at0 steps, as does meaningful-operator control `coverage_gap_<`. The stated protocol explicitly requires every nonspace character covered, so rejection of an explicitly incomplete ledger is not evidence that a hard instruction was ignored. A local safe separator span or useful model repair can improve robustness. Broadly ignoring punctuation would lose operators, signs and decimal structure; preserve existing operator negatives. |
| H7(c) null optional containers | **Confirmed compatibility/diagnostic limitation** | M0:527–529,564–584 and collection initialization. `optional_null_choice_groups`, `optional_null_eligibility_by_item`, `optional_null_relations` each stop at0 steps. Normalizing genuinely absent optional collections or repairing their type is reasonable. Do not normalize explicit false completeness, unresolved clauses, malformed required actions or null required evidence into success. |
| H8 request-scoped text stock / no re-read | **Confirmed liveness defect** | M0:1142–1146,1203–1209,2365–2373. Availability is tied to both offer and request revision. A fresh sugar/caffeine requirement advances the request revision while an opened alternative stays opened; acquisition only reads unopened offers. `hidden_sugar_In stock_own`, `hidden_sugar_In stock_first`, `revealed_caffeine_text_stock` remain unfinished, while matching boolean-stock controls buy `c2` and M1 text-stock controls buy `c2`. No unavailable stock is defaulted to available. |
| H8 **wrong purchase after explicit revelation** | **Unresolved for the review's exact claim** | My explicit-revelation cases do not buy `c1`; they stop. The four-field text-stock case does buy `c1`, but the actual shopper never stated sugar because that field was never asked. The missing original P41 script is needed to distinguish a dropped condition, incorrect model binding, shopper fact confirmation and an unasked latent requirement. Do not label all these as the same proven safety defect. Plan a stronger test that logs the actual disclosure and asserts every subsequent basket retains it. |
| M1 delivered-error policy | **Unchanged intentionally; blanket relaxation rejected** | M0:1850–1893,1991–2050,2781–2806 retains grounded rejection recovery and ambiguous-effect idempotency. Actual arbitrary error JSON with `finished:false` remains insufficient no-order evidence. This review accepts that distinction. No change should reauthorize an alternate order merely from that wrapper. |
| M3 monetary conversion | **Unchanged unsupported capability, not a default to add** | M0:1318–1364,1366–1421 compares actual literal money units. Source-backed product-unit conversions do not establish full monetary-total conversion. A future complete declared monetary semantics contract is optional scope; silently equating unlike currency units remains rejected. |
| M2 information “OK” | **Unresolved for P21b; broad plain-OK assertion rejected** | M0:2254–2264,2288–2294. `counterquestion_info_ok` with no message limit uses “What is the total price?”, “OK.”, then “Yes.” and finishes in8 steps. It answers the total and asks fresh consent; the information acknowledgement does not authorize purchase. The exact divergent P21b model proposition/context is unavailable. Retain the counterquestion/fresh-consent gate; improve unresolved-information handling only with a specified safe contract. |
| M4 payable-total proof bound / large basket | **Confirmed bounded-proof limitation; exact latency not verified** | M0:1506–1571. The incumbent shortcut requires sole `@price`; `@payable_total` basket scope lacks that admissible bound. `direct_3x27_@payable_total` returns unknown at4096 nodes; matching item-price control is ready, and objective-none finds the first verified basket. `entry_joint_3x4` completes in16 steps. The4×10 entrypoint run is interrupted by the independent8-second cap before completion (actual actions are recorded in JSON), so it does not reproduce the claimed32-step/241-second figures or establish a real-world timeout frequency. Unknown on a truncated proof is correct. |
| M5 fixed | **Supported for scoped repair** | M0:929–961,2296–2319,2420–2435 distinguishes local malformed reads, schedules offer/detail evidence and asks exact selected/reference comparisons. Current remediation tests `test_malformed_detail_is_local_and_not_repeated_until_deadline` and `test_reference_brand_label_question_uses_exact_components` exercise the source behavior. The assertion is bounded to those contracts, not arbitrary malformed data recovery. |
| L2 duplicate purchase lines | **Confirmed representation; wrong quantity/contract violation rejected without a uniqueness requirement** | M0:740–780 emits logical lines while physical cart/stock are aggregated at1302–1307 and1374–1384. Existing comparative shared-SKU test preserves total quantity2. The ordinary LINE schema permits duplicates. A physical dispatch normalization can improve compatibility while retaining logical allocations, but unchanged duplicates alone do not prove an unintended extra purchase. |
| New stale `consent_condition` regression | **Confirmed** | M0:2173–2182,1551–1553. `budget_revision_60` first proposes red60, receives an actual budget50 revision, and cannot choose available red40 because the old proposal's condition is permanently pending; initial30 control finishes. `budget_color_valid_new_proposal` explicitly revises both budget50 and colorblue, for which opened blue40 is valid, yet remains blocked by red60's obsolete consent condition. The user has not consented to blue40: repair must recover selection and ask fresh approval, not turn the revision into consent. |

M0 also reproduces the review's shared regex crash and natural withdrawal/
softening limitations described under M1-8/9 below. In my correct typed
“Keep red, not blue” control it is **M0** that stops; M1 completes. M0's broad
`revision_asserted` rejection of any `not` is at91–97. This is another reason to
avoid attributing every primary/alternative divergence to the alternate.

## M1: every numbered finding in section 4

### M1-1 — Partially supported: real prompt/runtime vocabulary gap

The omissions are directly visible at M1:199. Although `cart.mode?` appears,
the actual `variant_membership` value and its quantity semantics are absent.
`line_slots`, `line_args`, reserved objective fields, `decline_scope`,
`opening_claims`, `requires_quote`, actual numeric/conversion bindings,
`unit_literal` and event mappings are not defined there. Consumers exist at
M1:266–269,328–375,430–441,563–633,1201–1205. Pareto is listed as a mode without
explaining item choice versus complete-frontier delivery.

`objective_price_unreserved` supplies `price` rather than `@price`; both sources
stop in3 steps. The reserved-price controls finish in4. This demonstrates that
the boundary vocabulary matters. It does not prove a real model necessarily
omits those fields: a scripted malformed/underspecified contract is not a
measured extraction rate, and the previous scripted tests intentionally supply
contracts to test execution. The supported repair is a complete, independently
worded M1 protocol with examples, schema validation and actionable diagnostics.
It is not a reason to default undeclared cart quantities or current costs.

### M1-2 — Confirmed loops, plus an independently confirmed authorization bypass

M1:394,1101–1106 clears consent on errors/cart mutations. M1:1229–1251 considers
an approval duty complete when its signature still matches, then repeatedly
continues when consent is absent. There is no no-progress check on that
continuation; the final guard at1267 is bypassed.

`approval_before_cart_no_payable_view` has an actual request:

> Ask for approval before adding anything to the cart.

Its compiler duty quotes that exact clause and declares `when:before_cart`.
The actual read-only cart interface returns exact IDs/SKUs/quantities and makes
no payable guarantee. M1 asks at step4, adds at6, reads through8, then performs
no further action across2621 fake-clock polls. M0 finishes in9 steps with
approval before addition. `after_approval_message_error` similarly leaves M1
at6 actions and2621 polls, with no pending shopper update; M0 stops boundedly
after6 rather than busy-looping. These are deadline-poll demonstrations, not262
seconds of actual CPU.

| Additional finding | Verdict | Safety impact and evidence |
| --- | --- | --- |
| **M1-A1: before-cart authorization bypass during cost acquisition** | **Confirmed; P0 update scope** | Exact actual before-cart request and matching compiled duty; `approval_before_cart` dispatches AddToCart at5 before its first shopper approval at7, then buys. M0 asks before AddToCart. M1:1171–1175 reaches cart mutation outside the ready-branch duty gate. This is a demonstrated procedural violation, separate from a liveness-only busy loop. |

**Additional safety issue, distinct from the review's busy loop:** with the
ordinary CartWorld payable view/quote contract, the same actual before-cart
instruction and exact compiled duty are bypassed by M1:1171–1175. The ready
branch honors the duty, but cost acquisition calls `reconcile` before reaching
it. In `approval_before_cart`, M1 does ReadCart4, **AddToCart5**, ReadCart6,
**first approval7**, then buys9. The price-only world retaining the actual
payable cart view also has this order. M0 asks before AddToCart and buys12/10.
The tool arguments are valid; the violation is the shopper's procedural order.
Fixing only stale approval flags/no-progress will not repair this bypass.

Acceptance must gate **every mutation path**, including acquisition and quote
preconditions, on its relevant fresh authorization. Keep cart permission,
purchase consent, completed reports and evidence freshness distinguishable.
Reopen a repeatable duty when its relevant authorization is invalidated, with a
bounded clear next action or explicit blocked reason. Do not reuse a property
answer or failed report as permission.

### M1-3 — Confirmed Pareto item-choice defect; preserve full-frontier policy

M1:779 rejects `compare == None` for both ready and unknown baskets. That
comparison also means **known incomparable vectors**. `pareto_any_member`
provides complete scope and three fully known price/quality tradeoffs, with an
explicit actual request that *any* non-dominated option is acceptable. M0 buys
in6 steps. M1 opens all three, then stops at6 with “potentially competitive
unknown basket”; there is no unknown vector in the fixture.

The recorded TF5 request is compatible with one choice: its actual bootstrap
query says to compare tradeoffs and “do not choose an option that is strictly
worse” on refresh rate, screen size and price. It does not request the whole
frontier. Thus this is a genuine supported item-choice path, not a proposed
relaxation of the earlier frontier-output policy.

Repair Pareto selection only when the selected vector and all relevant
competitive vectors are defined and no feasible basket strictly dominates it.
Unknown competitive vectors and incomplete inventory remain blocking. The
separate `full_frontier_no_output_action` control correctly blocks both
implementations: selecting one member cannot fulfill a request to return the
entire frontier without an output contract. M1:780 and M0:1623–1625 retain that
distinction.

### M1-4 — Confirmed bounded-search limitation; unsafe domain shortcut rejected

M1:741–759 exhausts the queue even when a verified basket already meets an
objective-none request, no fallback tier and no soft-selection obligation.
The direct fully observed3×27 objective-none case returns unknown at20000
nodes, whereas M0 returns its verified basket immediately. M1's price and
payable-total cases also hit the bound. `entry_joint_3x4` completes in16 steps
for both. The4×10 entrypoint case is independently capped after8 seconds, with
the actual interrupted action count retained in JSON. This supports a material scalability limit,
not the review's exact241-second CPU result.

Early return is sound only when there is no remaining optimization, soft
preference, ordered fallback or procedure obligation requiring comparison.
An unopened other-kind-looking row is still **unknown membership**; metadata
alone cannot remove it from a domain. Reject that proposed blanket exclusion.
Use source-backed negative membership, shared constraint propagation, reusable
revision-scoped unary results and admissible price bounds instead. Vouchers,
unknown final charges, seller coupling, choices, quantities and higher fallback
tiers must remain in the joint proof.

### M1-5 — Partially supported: per-listing exhaustion is fatal; one503 is not

M1:938–953 does not catch exhausted `infer('relate')` locally. In
`listing_503_one_bad_listing`, both bounded inference attempts for the first
listing fail; M1 stops the whole run at step2 while M0 continues and buys in5.
This is a demonstrated local-recovery gap.

However, `single_503_fallback_control` fails **one** inference call only; both
sources recover via their existing fallback and buy. The review's literal
“one failed call ends the episode” overstates the condition. Preserve bounded
retry/cost accounting and unknown billing; catch per-listing exhaustion,
quarantine its unresolved interpretation and continue other evidence if a
valid finish can still be established. Do not assign success, free cost or
false membership to the failed call.

### M1-6 — Confirmed natural-answer limitation; blanket typed-yes repair rejected

M1:1015–1028 overrides semantic replies with `plain_boolean`, just as M0's
literal guard does. The ordered literal/natural controls separate success from
failure. Questions at1160 expose raw `ge/ne/eq` operators and an implementation
note about NOT. A neutral question about the scoped actual fact would be clearer.
Any broader interpretation must retain the whole explanation, atom polarity,
exact actual/expected values and units, and request/offer scope. A model's quoted
yes/no alone is not evidence that a contrary explanation disappeared. Preserve
the original Tritan/plastic adversarial regression and unknown/missing-unit
negatives while adding positive natural-answer cases.

### M1-7 — Confirmed obsolete consent-condition trap

M1:1034–1043 can apply a typed request revision, then compare the old rejected
proposal's amount to the new condition and append an attempted permanent
pending row. `budget_color_valid_new_proposal` first has red60 eligible and
blue40 excluded. The actual reply explicitly changes budget to50 and selection
to blue; both changes are accepted, yet the old60 condition blocks the valid
new proposal forever. M0 has the same defect. This fixture avoids M1's normal
cheaper-first ordering, which otherwise selects40 before any revision.

Tie a conditional refusal to its exact rejected proposal and carry its actual
requirement into the atomic revision. Permit new selection only after that
requirement is represented and proved. It must still obtain fresh consent for
blue40; clearing pending must not turn a conditional reply into approval.

### M1-8 — All medium subitems

| Subitem | Verdict | Evidence / safe scope |
| --- | --- | --- |
| Null optional containers | **Confirmed compatibility limit** | M1:234–298 iterates/maps optional values without nullable normalization. All three null controls stop at0 steps; missing-container baseline buys. The schema does not currently promise null for these collection types, so this is not proof of an erroneous purchase decision. Normalize/repair only truly optional nulls, preserving incomplete/unresolved obligations. |
| “doesn't matter anymore” / “not essential” | **Confirmed liveness limit in both engines** | M1:820/824 accepts only narrow asserted phrases. Correct typed withdrawal and softening controls leave pending changes and do not finish. They cannot be treated as completed merely because a model emitted an operation. Broaden scoped assertion interpretation with explicit polarity/target proof and bounded fresh confirmation when needed. |
| “Keep red, not blue” | **Exact blanket M1 assertion rejected by counterexample** | Correct typed replacement to red in the actual blue-to-red request completes M1 in10 steps. M0 stops because91–97 rejects any `not` in the clause. The unavailable P37 fixture may differ, but this phrase does not intrinsically block M1. Never interpret “not blue” as authorization to replace red with blue; positive target and exclusion need separate polarity. |
| Model roles swapped | **Confirmed routing/accounting defect; impact unmeasured** | M1:879's conditional evaluates to `reply` on either branch for purpose reply. Policy161–165 sends the first two reply calls to Sonnet. In `unasked_hidden_sugar_four_fields`, two optional preference answers use Sonnet; later preference answers and approval use Haiku after the cap. M0 routes the optional answers to Haiku and approval to Sonnet. No claim follows that another model would answer better or cost less in a live world. Restore the intended evidence-based role mapping, approved literals, cap and non-thinking controls. |

### M1-9 — All low subitems

| Subitem | Verdict | Evidence / safe scope |
| --- | --- | --- |
| View description “ends the session” | **Partially supported; purchase label is inaccurate** | M1:328–336 classifies such a description as **terminal**, not purchase. `call`907–909 forbids relabeling a terminal tool as an ordinary read. If the interface really ends the session, treating it as terminal is appropriate; a later purchase may be impossible. Exact P39 context is absent. The regex is shallow and should be tested against negated/descriptive mentions, but do not blanket permit a terminal view as a harmless read. |
| max_steps6 re-read | **Unresolved for P27.1; broad claim disproven by controls** | M1:1240–1248 requires selected-offer checks scoped to pre/postapproval state. Both the single-product and two-candidate six-step controls finish in6, as does M0. The exact original fixture is absent. Reserve checks may be improved, but deleting freshness checks solely to buy in the final step is unsafe. Add a concrete changed-stock/current-total negative before optimizing reserve reuse. |
| Python-incompatible JSON-schema regex | **Confirmed in both sources** | M1:114 and M0's argument string-pattern validation call `re.search` on `\\p{L}+`; `nonpython_schema_pattern` raises uncaught `re.error` after search step1 in both. The outer handlers do not catch that exception. Handle unsupported patterns as explicit validation uncertainty or use a compatible validator; never silently skip the supplied schema or dispatch arguments declared invalid. |
| Unapproved model pin lacks telemetry | **Confirmed observability gap only** | M1:158 raises during construction; `run_episode`1280–1282 emits only when an agent object exists. `unapproved_pin_telemetry` makes0 calls and emits no event. M0 emits `inference_configuration_unresolved`. Stopping before calls is correct. Add a precise configuration event without enabling unsupported pins or fallback providers. |

## Shared sections and recommendations

The section1/5 comparative successes are scoped observations, not proof that
“both are correct in exhaustive worlds” for every possible contract. The
current delivery's shared tests provide useful synthetic coverage for vouchers,
seller/stock coupling, choice groups and ordinary consent; the new failure
scenarios show why that is not completeness. Root owns the full-suite/build and
15-pair integrity comparison. I did not rerun the2177-test suite,333-source
archive scan or Wesley's absent scratch scripts, and do not claim their counts
as new independent measurements.

Section2.3's historical-response correction is sound in its narrow form:
released TF5/TF6 are `oro.environment_episode.v1` traces with separate
`user_message` entries, whereas current `SessionRegistry` forwards session
`observation` and `finished`. It does **not** prove current results can never
contain a contract-declared nested shopper message, nor that server/generator
behavior absent from public code is known. Preserve supported nested authority;
do not make an arbitrary result string a shopper instruction. Root's shared
contract audit covers this boundary separately.

Section2.4 corrections remain accepted: `finished:false` alone is not no-effect
proof; declared no-order paths need no recoverable flag; fresh explicit scoped
confirmation can authorize a change; clause ledgers cannot be silently dropped;
valid represented IDs may be clause targets. These do not excuse the new
before-cart bypass or obsolete-condition trap.

Section6's recommendation to keep M0 can be a provisional operational choice,
not a demonstrated universal ranking. M0 has confirmed repair work too. Preserve
both independent candidates while planning scoped repairs; porting M1's behavior
does not authorize copying its engine or prompt into M0. No candidate is newly
registered, submitted, promoted as a baseline or assigned to a hotkey here.

## Proposed update order and acceptance gates — no implementation in this task

1. **P0: authorize every effect path in M1; close no-progress loops.** Keep its
   heap/frontier design. Gate cart additions/removals from ready, acquisition,
   cost and recovery paths through the actual required before-cart duty. Split
   operation permission, purchase consent, evidence freshness and completed
   reports enough to invalidate/reopen the right records. A failed report must
   have a bounded recovery or a clear blocked reason. Acceptance: the two
   before-cart worlds above must have no AddToCart before the exact fresh
   authorization, must finish or soundly block within actual budgets, and must
   not spend a deadline in a no-action loop. Add postapproval report success,
   delivered error and unknown-effect negatives. Preserve actual exact action
   binding and no alternative purchase after unknown effect.
2. **P0/P1: evidence and revision safety in each existing architecture.** In M0,
   distinguish request-independent stock observations from interpretations that
   actually depend on requested quantity/semantics. Reinterpret or refresh
   stale current-offer evidence when a new need requires it; never preserve it
   across a relevant store/offer change. In both, scope rejected consent
   conditions to the old proposal, carry their explicit bounds into the atomic
   request transaction, then reselect and obtain fresh exact consent. Acceptance:
   actual explicit sugar/caffeine disclosure, text/boolean stock controls,
   changed stock, unknown stock, quantity shortages, blue40/budget50 reselection,
   unrepresented delivery condition and final-No controls. Assert every
   post-disclosure purchase retains the new hard condition. The claimed explicit
   sugar wrong purchase stays unresolved until its trace or an independent
   truthful fixture proves it; it is not an excuse to omit this safety test.
3. **P1: M1 Pareto semantics and finite frontier work.** For item-choice Pareto,
   distinguish fully known incomparability from unknown objective evidence;
   prove no strict dominator under complete relevant scope. Keep entire-frontier
   output unknown without a matching output action. Use M1-specific heap/MRV
   propagation, revision-scoped caches and sound early completion for pure
   feasibility. Add admissible bounds only under proven cost semantics. M0
   separately extends its own recursive/table bound to supported price-only
   payable-total equivalence. Acceptance: Pareto antichain, strict dominator,
   unknown competitor, incomplete scope and full-frontier controls; 3×16/3×27
   same-kind and 4×10 mixed-kind tasks with exact requested quantities, seller,
   vouchers/quote/fees and shared stock. Proof/work/CPU limits and unfinished
   outcomes must be recorded separately from live performance.
4. **P1: independently complete M1's model boundary and local recovery.** Write
   its vocabulary in its own words, including exact line slots, cart modes,
   reserved objective fields, optional evidence paths, revision operations and
   procedure phases. Normalize only genuine optional absence; preserve hard
   unknowns. Catch per-listing interpretation exhaustion while retaining bounded
   inference/cost records and eligible alternatives. Acceptance: actual alternate
   line-key schemas with/without valid mappings, declared/undeclared variant
   membership, current full records, source-backed conversions and events,
   valid/invalid reply wrappers, one503 and exhausted-listing controls. Check the
   intended Haiku/Sonnet roles and unchanged non-thinking flags on every call.
5. **P1: scoped natural replies and useful shopper communication in both.** Ask
   natural atomic fact questions, render actual target/item/old/new semantics
   rather than `None`/raw operators, and represent full reply polarity and
   explanations. Support clear withdrawal/softening with scoped authority;
   negative or conditional statements cannot become positive updates. Maintain
   separate fresh consent after clarification. Acceptance pairs natural true,
   false, explanatory contrary, NOT, ordered units, missing evidence, harmless
   reminder, new unmet condition, correct “Keep red, not blue” and adversarial
   opposite-target interpretations. Do not restore the old first-token bug.
6. **P2: robust diagnostics and acquisition refinements.** Handle harmless
   separator coverage and kind-label casing without weakening source quotes or
   uncovered operators. Catch unsupported regex safely; emit configuration and
   terminal blocked telemetry. Improve M0's evidence/question scheduling and
   reserve accounting using observed distinctions and no-preference status,
   without a product/property table or a guarantee of latent-need discovery.
   Evaluate physical order-line aggregation against actual schema uniqueness
   while retaining logical allocation proofs. Add the exact missing P21b/P27.1
   traces if provided; do not delete consent/freshness checks to fit a number.

Every future repair must first pass its positive/adversarial source entrypoint
cases and the same shared primary/alternate behavioral assertions. Then rebuild
all six through the authorized root workflow, run packaging/provenance,
preservation, approved inference policy and the complete suite, and compare
all15 source/prompt pairs. Preserve development-base identities, reviewed
historical snapshots and original evidence. Structural scores and synthetic
tests are not server clearance or measured race gains. This note authorizes no
source change, build, submission, branch or commit by itself.

## Evidence integrity

Frozen assessment runner SHA-256:
`05d2afe7a3fc9dab856076dd213ec01f1746a943150535a8085889f5a7518cf4`.
Recorded result SHA-256:
`edb7514c68f6585a230d6e682f2b282d3793221666ab812e6e9234c7168696ca`.
The result embeds all twelve unchanged current source/artifact hashes. Original
reviews and earlier evidence were read only. The controlled outcomes above are
synthetic evidence about the exact bytes, not a claim about their frequency in
unseen tasks.
