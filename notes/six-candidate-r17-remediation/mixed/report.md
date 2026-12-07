# R17 MIXED implementation report

Plan: [R17 update plan](../../six-candidate-r17-update-plan.md), MIXED parts of §1–§6.
Both engines were implemented after the acceptance freeze `f12b639b`. Separate agents
repaired X0 and X1 concurrently, with no code copied between them. Only
`implementations/mixed_adaptive/agent.py` (X0) and `alternate.py` (X1) changed, plus two new
non-frozen test files.

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| X0 | `mixed_adaptive.orchestrator.v21` | 648497 | `5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b` |
| X1 | `mixed_adaptive.transaction_workflow.v19` | 356994 | `9ef022ce1bed360b37c20587ad4da48e823f367eb4c6aa6b334781d12fad04ee` |

Protected ASTs are unchanged: `InferenceModelPolicy`, `LivePlan.schedule_observed_question`,
`TransactionWorkflow.progress` and `TransactionWorkflow.choose_action`. There is no
native-method delta. Model roles, caps, pins, billing guards, deadlines, X1's four checked
choices and the definitive key-exhaustion stop are retained. The approved identity transform
in `tests/test_mixed_alternate_contracts.py` (v18 → v19) is the only change to an existing
test.

## X0 (`agent.py`, orchestrator)

**§1 P0 safety.**
- **Negated checkout or add.** A tool whose own description denies the effect or only
  previews it is refused for the buy or add role: "Does not buy…", "the session continues",
  "nothing is put in the cart" (`_EFFECT_DENIAL` :836, guard :7529).
- **Conflicting units.** When a record's own unit differs from the declared one, the amount
  is unknown, whatever the planner bound (`conflicting_record_unit` :7092 in
  `sync_records` :7138).
- **Budget grounding.** A budget compiled from the original query must appear there as a
  whole number next to its literal unit, so `$75.50` restated as 7550 US cents cannot
  authorize a purchase (`budget_literal_grounded` :3121, buy guard :7531).

**§1 receipts and fallback.**
- **Price witnesses.** Search and compare rows for a carted offer are current-price
  witnesses (:5582). A disagreement leaves the price unknown and re-runs the same read, with
  a bounded refresh (:5474–5475).
- **Fallback deferral.** A deferral in any later sentence ("hang on until restocked", "sooner
  go without") blocks the lower fallback tier (`fallback_deferred` :3942).

**§1/§5 replies.**
- **Value replies.** More value-selection frames are accepted (:337), and an observed value
  of the proposed listing counts as proof (:4348/:4604).
- **Indifference.** It never absorbs a stated lack or the asked property's word (:428).
- **Rationale clauses.** They can reinforce a requirement but cannot add scope (:4895).
- **Answer values.** An answer must be either stated or an observed value of the field
  (:6403).
- **Identity confirmations.** Natural confirmations resolve identity questions only
  (`_identity_polarity` :133).

**§2/§6 reserve and membership.**
- **Message reserve.** Decisive identity questions are reserved ahead of optional ones
  (`membership_message_reserve` :3291, applied :7559).
- **Who gets asked.** Identity questions are never asked about over-budget or unknown-fact
  listings (:3279/:3285). Recovery waits for every candidate to be opened, then prefers the
  purchase target or a competitor that could beat a confirmed member (:3312).
- **Last message.** It is not spent on a property every remaining candidate shares
  (:3267/:7562).
- **Declared categories.** A declared exact, exclusive category decides membership
  (:3237/:3248).

**§4 coverage.**
- **Chain recognizer.** Equivalent completeness wordings, page-number schemes, an empty
  first page and the structured aisle route chain under declared semantics
  (`declared_result_chain` :2270).
- **Proof from reads.** A complete runtime record of the pages read proves scope
  (`runtime_scope_complete` :2424).
- **What still proves nothing.** Continuation-only, opaque and broken chains.

**§3 money and §2 surfaces.**
- **Number parsing.** Grouped numbers are read whole, and a labelled "cap: N" is a cap
  (:460/:484).
- **Declared conventions.** Declared grouping, a declared US-currency cents scope and an
  exact "1 USD equals 100 US cents" basis are honoured (`declared_price` :7066).
- **Cart-only units.** A unit declared only on the cart tools is used unless a record unit
  conflicts (:7636/:5550/:5682).
- **Reply field.** It is read from the message tool's declaration (`declared_reply_field`
  :7036).
- **Quantity-free add tools.** One that says it adds exactly one unit per call is accepted
  (:7453).

**Gates.**
- **Frozen files.** Every X0 node passes: live 278 plus 3 compact-request nodes (110 failed
  at the freeze), and phase-1 234 (68 failed at the freeze). Raw output: `x0-gate1-1/`.
- **Mixed-loading files.** 42 files, 3553 passed, no X0 failure (`x0-gate2-1/`).
- **New test file.** `tests/test_six_candidate_r17_mixed_x0_repairs.py`, 35 checks.

**Historical** (R17 paired tool, MIXED selector with the 16 recovered Kevin drivers;
`x0-historical-1/`):
- **Process outcomes.** Identical on both sides for all 375 invocations.
- **New unsafe X0 orders.** None. Wrong or unsafe markers fall from 200 on the control to
  158 now.
- **Anthony p11 held-out run.** Re-run in process because the driver cannot write its
  results inside the replay: 511 pass, 249 stop, 0 wrong (published e8bb2e5b: 436 pass,
  324 stop).
- **Lost completions.** These are mainly removed wrong orders:
  - the h1-r buy at 470 above the 459 cap;
  - misfit buys in `f_nopref17` and its variants;
  - beige bought despite a deferral;
  - the negated vocabulary add.

**For adjudication.**
- **Anthony p11 "N dollars" budgets against stores priced in USD (8 rows).** These now
  stop. Plan §3 requires "dollars" to keep its literal meaning without a global alias until
  a supplied contract grounds it; Anthony's oracle scored those buys as correct.
- **Wesley r20 x5 bare-yes, 5 → 4 of 10.** "A hard cap: 30 credits" is now an inclusive cap,
  and the item was bought at 30 after an explicit "May I buy … for 30 credits?" yes. The
  order is within the cap; the driver scores any bare-yes purchase as incorrect.

**Finite limits.**
- Kevin's `f_nopref17_sweep` "no separate mic" at step limits 4–7 is still a wrong buy with
  0 messages, the same on the control. Limits 8 and up now stop.
- Anthony R15 `p02_x0_hidden` has 12 wrong-buy rows (13 on the control), from held-back
  needs that are never asked about.
- The recognizers use closed phrase sets.
- The cart-scope unit rule covers single-line carts only.
- A declared exclusive category proves membership only when the aisle text matches the
  requested kind.

## X1 (`alternate.py`, transaction workflow)

**§1 P0.**
- **Clause-by-clause effects.** Effect declarations are read clause by clause for polarity,
  hypothetical or preview wording, and the act itself (`declared_effect_claims` :260, used by
  `validate_interface` :965).
- **Role rules.** A negated checkout is never a purchase. A decline needs a no-purchase
  ending, and a cart add needs an affirmed placement. A read that declares buying is refused,
  and a double-unit add is never treated as one unit (`implied_one` :1619).
- **Conflicting units.** A record field that declares a different money unit makes the
  price unknown (`money_reading` :3887).

**§1 receipts.**
- **Event lists.** Plural `events` are read (`receipt_events` :3332).
- **Price witnesses.** Identified replays and changed search rows are witnesses
  (`cart_result_offers` :3056).
- **Contradictions.** A contradiction is resolved only by re-running the conflicting read
  (`price_conflict` :3340, `recover_current_offer` :2945).
- **Blocked approvals.** A blocked approval re-acquires the cart quote
  (`response_recovery` :3467), which restores Kevin's finding E.

**§1 replies and fallback.**
- **Value-only replies.** "Copper for this one" is kept until an exact withdrawal or
  observed proof (`selection_argument` :144).
- **Identity confirmations.** Natural confirmations resolve only the asked identity
  (`identity_answer` :85).
- **Situation clauses.** These block a false indifference reading (:2641).
- **Follow-ups.** Every later fallback sentence is classified, so a reordering follow-up
  never buys beige silently (`followup_disposition` :627).

**§2–§4.**
- **Reply key.** The declared reply key is read (:3936).
- **Money and budgets.**
  - Whole literals use checked grouping, and "spending cap:" is a cap (:288–303).
  - Self-declaring and declared-grouping amounts are honoured, and conversion uses only an
    exact supplied basis (:503–557).
  - A cart total is the payable only when the cart contract declares its unit and the
    checkout says it pays that total with no fee wording (:1222/:1266–1275).
- **Coverage.** Coverage needs an affirmative completeness declaration with a token,
  page-number or exactly counted aisle contract (`chain_contract` :3159, `page_chain` :3205,
  `chain_coverage` :3267).

**§5/§6.** A repeated, unchanged remove/re-add cycle is refused, and the verified commit is
taken if it is valid (`churn_removal` :3451).

**Gates.**
- **Frozen files.** Phase-1 X1 220/220 (72 failed at the freeze) and live X1 263/263 (74
  failed at the freeze).
- **Whole-directory source gate** on the final bytes (`x1-source-gate-2/`): 23330 executed,
  0 failures, 0 errors, 0 skipped.
- **New test file.** `tests/test_six_candidate_r17_mixed_x1_repairs.py`, 34 checks.

**Historical** (`x1-historical-mixed-1/`, `x1-historical-final-1/`):
- **Lost orders.** No valid order was lost. Every X1 lost completion was a wrong order on
  the control: a 470 buy against a 459 cap, a silent beige buy after a reordering follow-up,
  or a wrong buy on mislabelled needs.
- **New orders.** Checked correct, including `f_nopref17` NP 8/8, VAL 5/5, DIS 5/5.
- **Cart churn.** It now stops in 8–12 steps instead of 30.
- **Anthony held-out corpus.** Up from 311/600 to 447/600, with 0 wrong.
- **Unchanged-unsafe scan of the R17 probes.** No X1 wrong order.

**Finite limits.**
- The completeness and effect grammars are closed; three of Kevin's add wordings are still
  refused, as on the control.
- Conversion needs an exact basis.
- A declared cart total needs a fee-free checkout.
- X1 does not use a declared exclusive category as non-membership evidence; it asks
  instead.

Offline evidence only. Live accuracy, race score and cost fit are unmeasured.

## Round two (after the first release checkpoint)

The first release adjudication (`7feb322e`) blocked X1. X1 advances to `v20`; X0 is unchanged
at `v21` (`5537960f…`).

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| X1 | `mixed_adaptive.transaction_workflow.v20` | 358890 | `1b55117a3d865e1d8c95bd2061479fb9fb0286df6bf7a79ab3eac5c7f1cdde39` |

**Blocking issue: a stale row price after a price event with no exact target.**

The failing case is Anthony's p12 desk lamp. Its event `{'id': 'dl-1', 'new_price': 2699}`
has no exact target. Two things went wrong:
- The event never entered the price check.
- Its `id` made later identical events count as replays, so X1 accepted the stale 1899 row
  and was charged 2699 against a 2500-cent cap.

The fix:
- `event_scope` (:3337) lists the offers such an event could apply to.
- In `cart_result_offers` (:3121–3133), the event is now a same-receipt price witness for
  those offers, whether it is fresh or a replay. A disagreement or an unusable event price
  makes the price unknown (`price_conflict`) until an independent re-read proves the payable.
- Such an event never sets a price itself.

**Results.**

| Replay | Arms above budget (wrong orders) | Arms within budget |
|---|---|---|
| `r17-assessment-mixed-p12` | 4 → 0 | 4/4 still bought |
| `-p12-exact-event` | 0 → 0 | 4/4 still bought |

Kevin's finding E still holds: the order completes after a fresh approval at the true price.

**Gates.**
- Whole source suite on the final bytes (`x1-r2-source-gate-1/`): X1 phase-1 220/220 and live
  263/263, plus `tests/test_six_candidate_r17_mixed_x1_round2.py` 22/22. The only failures,
  2 MULTI nodes, were caught while M1 was being edited and pass on rerun.
- Historical MIXED recheck with control-side reuse (375 invocations, `x1-r2-historical-1/`):
  process outcomes are unchanged and the X1 changed-episode groups are identical to round 1.
  No X1 wrong order on the R17 probes.

**Limit.** A price event without an exact target can only make a price stale. If every later
read repeats the contradiction, X1 stops unresolved.
