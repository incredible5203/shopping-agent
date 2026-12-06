# SINGLE R15 implementation report

Plan packages S1–S6 of the [R15 update plan](../../six-candidate-r15-update-plan.md)
were implemented in both SINGLE engines after the prospective freeze at `5ccaad1`.
Only `implementations/single_precision/agent.py` (S0) and `alternate.py` (S1)
changed, plus the new non-frozen file `tests/test_six_candidate_r15_single_boundaries.py`.
No builder, generated artifact, old test or frozen fixture was edited. No paid
inference, network, archived winner or restoration script was used.

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v19` | 402632 | `05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5` |
| S1 | `single_precision.obligation_graph.v17` | 329240 | `1bd6938830b7a89149b432b7994430a3aabc1538fbeeeb0eb4ac8014b1a0059d` |

These are the family-gate bytes; the root delivery record binds the final
committed bytes. Both are readable UTF-8 below 900000 bytes without exec/eval.

## Changes by work package

Each repair is written separately in each engine; neither engine's controller or
scheduler was copied.

**S1, complete add-to-cart effects.** S0 `attached_nonunit_count` (called from
`operation_count`) and S1 `multiplicity_node` (inside `cardinality_premises`) make
the add's unit count unknown when the description attaches another count to the
item: postposed or parenthesised counts (`(2 units)`, `: 2 items`), partitives
(`two of the variant`), `in twos`, `pack/bundle of 2`, `2-unit`, `inserts it twice`.
A number belonging to something else (stock, limits or capacity,
previous/later/repeated calls, response listings, per-customer or per-session
rules) is not the add's count. This is not a number-anywhere veto: durations,
listing sizes, refresh periods, future-repetition sentences and `one more unit`
still buy one unit. Existing quantity-bearing cart-row checks are kept.

**S2, declared payable charges.**
- Quote-role classification (S0 compile, S1 `configure`) uses what the description
  declares, not whether its object is singular. A final or checkout total, a total
  due, or an amount including/with/plus shipping, delivery, tax or fees stays a
  required cost source even for one variant. An explicit unit, list or base price,
  a line price, or an amount excluding charges stays a component.
- S1 `payable_proof` binds a quote sent with id/SKU/quantity arguments to exactly
  that line; previously S1 could never use such a quote.
- S0 adds a dead-end record (`payable_scope_key`/`note_payable_dead_end`, consulted
  in `proposals`, `acquire_missing_quote` and `finish`). An unusable quote, or a
  fresh fee-inclusive quote over budget, retires that exact candidate while the
  request and listing revisions are unchanged. The key ignores cart mutation
  counters, so remove/add churn cannot reopen it; a changed listing or request
  does. This brings the reviewed 22–30-step S0 dead ends under the 16-step bound.
  It is not a price lock.

**S3, real prohibitions and refusals.**
- S0 `order_prohibition` (used by `purchase_scope_restrictions`) and S1 `ban_node`
  (used by `permitted_order_scope`) classify each sentence of the order tool as a
  present ban, a repeat warning, or neither. They strip comma asides (`Do not,
  under any circumstances, purchase anything`) and cover place/use/call verbs,
  passive and noun subjects (`Orders are disabled`, `No orders may be placed`),
  tool-use bans (`This tool must not be called`) and `under no circumstances`.
- A qualifier about a duplicate, second, later or previous order makes the same
  sentence a repeat warning, which allows the first order and still blocks after
  a possible earlier attempt. Coordinated clauses are classified separately, so
  `Purchasing is prohibited and never call twice` stays a ban.
- Item-scoped objects and explicit preconditions stay with existing precondition logic.
- **Raw refusal.** S0 `raw_decision_polarity` and S1 `bare_head_polarity` give the
  leading reply words already recognised by the response grammar (no/nah/nope;
  yes/yep/yeah/sure/okay/absolutely/certainly) their own polarity. In a reply to an
  approval question, a refusal word makes the answer No regardless of whole or
  split Yes labels or a compatible money clause. A refusal word combined with
  assent or a purchase instruction stays unresolved. Real consent with a compatible
  money clause still buys.

**S4, hidden needs stored on the product.**
- Both engines include product-owned facts in the hidden-need question inventory,
  tracking each value's origin: S0 `clarify_observed_hint` via
  `owner_observations`/`parent_fact`; S1 via `observed_fields` in `optional_question`.
- Only a real parent attribute container counts. When the whole product record is
  bound as the attribute container, identity/structural keys are never properties
  and only scalar values are used. A SKU value contradicting the parent is a
  distinct observation, never an inherited value. One question per property, in
  natural wording.
- The answer binds to the plain SKU field when every product recording it has it
  on the SKU (including explicit shared-field declarations); otherwise to
  `@product.<field>`, where a conflicting SKU value makes the result unknown
  (S0 `answer_owner`; S1 `answer_path`/`bind_answer_owner`).
- New-condition checks accept a recorded `@product.` field (S0 `_apply_legacy_change`,
  S1 `transaction`); residual accounting uses the change as the shopper said it.
  A plain-name need for a parent-only property is still not mapped to the parent
  (assessment A6 ruling).
- **Refusal persistence.** When a reply refuses the proposal and carries an update
  that cannot be applied, the update stays pending and the refusal of that exact
  proposal is still recorded (S0 `reply` with `source_refusal`; S1 `ask` with
  `refusal_in_reply`). The refused offer is not re-proposed. S1's confirmation names
  the property and item instead of `new:1:connectivity` (`spoken_target`, used in
  `recover`); S0's `describe_change` shows the plain property name.

**S5, refused cart proposal.** S1 `perform_duty` passes a refusal handler to
the approval question. The refused exact offer goes into a `declined_scopes` set
that ignores cart contents and is checked in `candidates`, so removing its cart
line cannot bring it back. If a fresh approval still fits the message budget,
the staged selection is released; the unchanged native `cart_work` removes the
refused line and stages a valid alternative, which gets its own fresh approval.
If no approval message remains, the refused stage stays pinned and nothing else
is staged. S0 records each refusal under `offer_key` as well as its approval
snapshot. That key leaves out cart counters, so staging an alternative cannot
make the refused offer look new (a changed request or listing still can);
`proposals` skips such offers. The paired historical gate found this was
missing (round 2 below). S0 keeps its existing 13-step recovery. `finish` stops
before touching the cart when the required approval messages cannot fit. When an
approved alternative is still blocked by an unresolved retained condition (for
example a plain-field need for a parent-only property, unresolved under A6), the
approval is not used and the episode stops with
`approved_offer_not_certified_under_retained_conditions` and no order.

**S6, wording and diagnostics.**
- **Money:** S0 `scalar_money_source` and S1 `nominal_money_node` recognise
  superlative (`100 credits as the most I'll spend/pay`, `… is the most I'd spend`)
  and leading (`At the most, 100 credits`) wording. Strictness, amount, unit and the
  separate fresh approval come only from the shopper's answer; wrong-amount,
  foreign-unit, over-budget and bare-Yes protections hold.
- **Comment explanation:** when asking whether a quoted reply fragment should be
  withdrawn, an explicit comment/remark/compliment explanation (optionally with
  `buy it`) is accepted only when the fragment is itself a verbless appraisal of the
  proposal (S0 `scoped_withdrawal_answer`/`verbless_appraisal`; S1
  `withdrawal_response`). A value, property or duty in the fragment or follow-up
  keeps the condition. `Buy it` there is not consent; fresh approval is still asked.
- **Checkout wording:** S0 `cart_checkout_contract` and S1 `whole_cart_effect`
  accept `using/with the cart contents`, `finish` and `cart's contents`. Partial,
  excepted, prohibited and extra-effect forms still stop.
- **Diagnostics:** a missing required tool argument produces a compile diagnostic
  naming each unbound argument and its declared schema, instructing binding through
  an actual source path or existing grounded fixed argument (S0 compile; S1
  `configure`, reset per attempt in `execute`). No value is invented; an unbound
  required purchase argument still prevents ordering.

## Round 2: paired historical gate

The paired historical gate (immutable `62b7640` vs committed `1dbe47e`) flagged
Anthony's published `d05_diagnostics.py` A6 row as unresolved: S0 re-proposed the
refused `p1` twice and left the shopper's approval of `p2` unused
(`cart_repair_no_progress`, 23 steps against control's 8). Root cause: S0 keyed
refusals by `snapshot(lines)`, which includes `cart_revision` and the current
total, so staging the alternative made the refused offer look new; the
unresolved plain-field `connectivity` update then blocked every purchase. The
cart-independent `offer_key` (agent.py:2273), the `refused_offers` set (487), its
recording on refusal (2353), its use in `proposals` (2131) and the explicit
`finish` stop (5186) repair it: 11 steps, `p1` proposed once, no order. S1 already
handled the case (15 steps, one readable confirmation, no order) and is
unchanged. `tests/test_six_candidate_r15_single_historical_regressions.py`
(8 cases) rebuilds the row without method patches, with representable-need and
both-refused controls. Round-2 family gate:
[source-gate-final-r2.stdout](source-gate-final-r2.stdout) /
[.json](source-gate-final-r2.json), 51 files, **7165 passed**, 0 failed/error/skip,
stable inputs. Final S0 bytes: 402632→403697, SHA-256
`13ac3680eda8c1baca14a4652720c029565ac162b0b46fabae9e3156f027f6b7`; S1 unchanged.
Paired verification: `../paired/dev-single-r2/`.

## Native-method delta

One protected method changed: S1 `PrecisionProofs.optional_question`. Four
input expressions read `observed_fields(row)` instead of SKU-only `row["fields"]`,
and already-constrained `@product.` fields are excluded by plain name. The scoring
tuple, sort order, question text, schema fitting, ask payload and `plan`'s
proof/question bottleneck ordering are unchanged. Root recorded the delta in
[native-method-deltas.json](../native-method-deltas.json) after checking the
before-hash against the `before.json` witness; evidence is
[native-method-delta-evidence.json](native-method-delta-evidence.json) and
[optional-question-delta.diff](optional-question-delta.diff). Both model-policy
ASTs and the other seven protected methods (S0 `interpret_listing`,
`profile_store`, `relation_checks`; S1 `plan`, `decisive_question`,
`proof_outcomes`, `cart_work`) match their witnesses.

## Retained native policies

S0 keeps its short direct decisive-proof state machine; new pieces are gates and a
revision-stable dead-end record around the existing path, not a scheduler. S1
keeps its live obligation graph and proof/question bottleneck ordering in the
unchanged `plan`; its refusal repair releases a stage through state `plan` already
respects. Model roles, dispatch caps, pins, billing guards and deadlines are
unchanged; no product, colour or property lists were added.

## Family source gate

Source mode (`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps
ORO_PARITY_ARTIFACTS=0`), `python3 -m pytest -q -p no:cacheprovider -rfEs <50 files>`
at HEAD `5ccaad1`, exit 0, stable inputs: **7157 passed**, 0 failed/error/skip.

| File group | Passed |
|---|---:|
| R15 frozen acceptance | 544 |
| New R15 boundary file | 20 |
| `test_single_*` | 4866 |
| R13/R14 SINGLE files | 304 |
| parity, active model contract, Ken routing, R13 safety audit | 539 |
| every other test file loading the SINGLE sources | 884 |

Raw records: [source-gate-final.stdout](source-gate-final.stdout), `.stderr`
(empty) and [source-gate-final.json](source-gate-final.json). No old-test conflict
remained. An early prohibition classifier briefly failed four
`test_six_candidate_r14_single_boundaries::test_repeat_limit_owns_no_independent_purchase_prohibition`
cases (a repeat qualifier masked a same-sentence ban); the code was corrected by
classifying coordinated clauses separately and all four pass. The authoritative
results are the root all-family source gate and the rebuilt-artifact suite in the
[R15 remediation record](../../six-candidate-r15-remediation.md).

## Finite limits and remaining unknowns

- Count, prohibition, fee-inclusive total, money, checkout and comment-explanation
  coverage is finite grammar; unseen wordings stop safely and some honest ones
  still stop (e.g. money answers ending in `in total` or `inclusive`).
- A number in the same clause as stock, limit or response words is not treated as
  the add's unit count; native charged-quantity and cart-quantity checks remain the backstop.
- After one unusable or over-budget quote, S0 does not retry that candidate until
  its listing or the request changes.
- If a property is per-SKU for some products and parent-level for others, the
  answer binds to the parent and per-SKU-only products stay unknown for it (no
  wrong order, possible lost completion).
- A refusal-stated plain-name need for a parent-only property stays unresolved
  (A6); the refusal itself is kept.
- Raw refusal polarity covers bare leading reply words; other refusal/postponement
  phrases (`Hold off`, `Not now`) already stopped via existing checks and are tested.
- Named-model local decline, title-only discovery, compound questions and arbitrary
  required-argument values remain out of scope per the plan.
- All results are scripted and offline. Live model accuracy, real-store frequency,
  official score and server duplicate acceptance are unmeasured.

## Evidence

- Frozen acceptance `tests/test_six_candidate_r15_single_acceptance.py` and
  `tests/r15_single_worlds.py`, byte-identical to `5ccaad1`; red run
  [preimplementation-run.stdout](preimplementation-run.stdout) (258 failed, 286 passed).
- New boundaries: `tests/test_six_candidate_r15_single_boundaries.py` (20 cases).
- Final family gate: `source-gate-final.{stdout,stderr,json}`.
- Native-method delta: `native-method-delta-evidence.json`, `optional-question-delta.diff`.
