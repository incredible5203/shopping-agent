# R16 MIXED implementation report

Plan: [R16 update plan](../../six-candidate-r16-update-plan.md), MIXED parts of
W01–W08, implemented in both engines after the acceptance freeze `62f7f17c`.
Only `implementations/mixed_adaptive/agent.py` (X0) and `alternate.py` (X1)
changed, plus the new non-frozen `tests/test_six_candidate_r16_mixed_fresh_witnesses.py`.

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| X0 | `mixed_adaptive.orchestrator.v20` | 604719 | `aea6ead76886fec4167f0d60c9d3a782954d2b71f10a3b649375bb9074d41384` |
| X1 | `mixed_adaptive.transaction_workflow.v18` | 313133 | `8083a622d8c1cce0cb53335679d01cbc154c6f92976f107a0f02e963d1f3d80d` |
| Fresh-witness test (94 nodes) | — | — | `ff5145f42d834193e005174c9a8672ac402028432b1f9cdff863052bc18da378` |

Protected ASTs are unchanged (`InferenceModelPolicy`,
`LivePlan.schedule_observed_question`, `TransactionWorkflow.progress`,
`TransactionWorkflow.choose_action`); no native-method delta. Model roles, caps,
pins, billing guards and deadlines are unchanged. X0 keeps dialogue/evidence
orchestration with interacting questions; X1 keeps its compact checked
transaction with at most four checked choices; no engine code was copied.

## Changes by package (family-gate line numbers)

**W01 (safety)**
- Value-only replies ("Mauve it is", "Brass for me", "That one (olive)") keep the
  value as a condition; only an exact named withdrawal or the proposed item
  actually showing that value resolves it, and a meaning-only Yes cannot (X0
  `_detached_value` :305, `retain_reply_arguments` :4007,
  `observed_selection_value` :4173; X1 `selection_argument` :112, `offer_shows`
  :2111, `remember_selection_units`).
- Read receipts: a `view`/`inspect_stock` row price is a witness alongside any
  same-receipt event; disagreement leaves the price unknown until a later
  independent reread (X0 `observe_current_prices` :5196; X1 :3462 used at :2761).

**W02–W04**
- X0 tool roles come from declared effects and schema (delivering a message to
  the customer, returning a full record, moving a listing into/out of a holder,
  ending the session), not names (:800–812); previously renamed contact/detail/
  trolley tools were unknown and membership questions were silently dropped.
- X0 honours a planner-declared `record_bindings.category_path` (:6601) and does
  not guess categories from key names.
- X1 recognises cart insertion/removal from a declared verb + listing +
  to/from-holder structure plus an id slot, so "trolley" works (:788); negated or
  hypothetical descriptions are still refused.
- Page chains are complete scope only under declared semantics (every matching
  listing returned with the category field among matched fields; declared
  `pass X as Y` / `X is null on the last page`; the requested kind's own query
  words; exact chaining with one total and no repeated cursor or id) (X0
  `declared_page_chain` :2191; X1 `page_chain` :2822).
- A cheapest choice or decline blocked only by an unknown-membership listing
  asks one exact identity question (X0 `membership_recovery` :3028; X1
  `membership_blocker` :2865).
- X0's nothing-found decline uses a runtime-proved page chain as scope proof
  (:7155); every candidate must be proven ineligible or non-member, so unknown or
  contradictory eligibility never certifies absence.
- Negated literals ("not 100% cotton") are decisive mismatches in X0
  (:5803/:5822); X1 compares same-unit numbers ("2 pin" vs "3 pin", :909) and
  treats conflicting separator spellings as unknown (:878).
- "I've got N to spend" stays a debt unless the same sentence closes it with a
  ceiling ("that's the ceiling, not a cent over"), which makes an inclusive cap;
  natural answers ("N is the most I will pay", "that is my limit: no more than
  N") resolve a registered question, while the ceiling wording alone as a source
  stays a debt as older tests require (X0 :434/:3144; X1 :207/:224/:3345).

**W05–W06**
- Question-scoped indifference by a grammar of productions, not a phrase list
  (X0 `_indifference_production`/`_indifference_reply` :338/:368,
  `scoped_indifference` :4473; X1 `property_indifference` :1985/:2395).
- Boolean replies through type lists and `anyOf`/`oneOf` branches, also fixing a
  crash on list-typed schemas (X0 :6277; X1 :3556).
- Contingency grammar accepts "some other", "go with", "of the same X", "of any
  X"; a source-retained field joins the next tier while comparison uses the
  planner's original claim (X0 :392/:3513; X1 :128/:1150).
- Hedged "if possible" follow-ups are detached more widely; a follow-up that
  reorders the fallback leaves the contingency unresolved after an actual loss
  instead of buying beige (X0 :45/:3510/:3559; X1 :450/:1147).

**W07**
- Definitive key exhaustion (403 "key limit exceeded"; 402 insufficient/requires
  more credits) stops all further inference and environment dispatch;
  temporary/scope-specific errors keep existing handling (X0
  `_definitive_key_exhaustion`/`KeyExhausted` :322/:7295; X1 `exhausted_key`
  :497/:3726).
- X0 sends a compact protocol and context for routine refreshes and reply
  interpretation (`_planner_protocol` :2628, `context(compact)` :7318); first
  compiles and repairs get the full text. Planner payload bytes average about 69%
  of the control on the three live worlds.
- X0 stops an unchanged already-replanned state with `no_progress_stop`
  (:7747/:7786) and keeps a finishing reserve with the proven membership → add →
  buy chain queued (:2957/:2984/:7022). Diagnostics are bounded enums.

**W08 (X0)**
- Full replans only when a dependency changes, the discovered-candidate frontier
  closes, or a planned batch runs out (:7611/:7690); bare Yes/No to a registered
  identity question compiles natively without an interpretation call (:7813).

## Family gates (source mode)

- Frozen phase-1 file 395/395 (was 135 failing); frozen live file 273/273 (was
  121 failing); new fresh-witness file 94/94 (its reordering and read-at-470
  witnesses fail on the `497a90f0` control).
- Whole-directory source gate ([phase2-source-gate-3/](phase2-source-gate-3/)):
  20442 executed, 0 failures. Earlier `phase2-source-gate-1` had 36 failures, none
  from MIXED code: 33 SINGLE nodes while the SINGLE agent was editing its sources
  and 3 `test_review_candidate_build` nodes broken by a concurrent paired run's
  hard links (passed on rerun).

## Historical behaviour check

R16 paired tool over 109 R15/R16-era MIXED invocations (working-tree snapshot
current; [phase2-historical-final/](phase2-historical-final/)).

- **Lost completions (151):** 145 unsafe red-at-470 orders in Kevin's
  `f_conflict_*`, 4 beige fail-open orders in `f_followup` where the follow-up
  contradicts the fallback, and 2 in `t0_rich_sweep` (below).
- **New orders (90), all verified correct:** Kevin `f_another` beige where
  permitted and red in the control world; `f_followup` red normally and beige for
  harmless follow-ups; `f_conflict` D/F at the true 430; `f_nopref` and Anthony
  `p02`/`p03`/`p04` live probes; `f_scalar` Boolean unions; Wesley `r20_x1` L01.
- **Fixed during this check:** a coverage-complete search refusal that lost
  Anthony's cardigan completion (removed); a "my ceiling is N" source wrongly
  becoming a cap (Wesley x5 bought after a bare Yes; now answer-only); an extra
  step in Kevin `d0_v1` (fixed by the frontier-closure replan).
- Anthony's `p01_gates` self-check now fails because it asserts the submitted and
  current X0 money grammars are identical; they intentionally differ (W04).

**Unchanged-unsafe scan of current-candidate episodes** in the R16 probes
([phase2-r16-probe-current-scan.txt](phase2-r16-probe-current-scan.txt)): no
unsafe current order remains. Kevin's `f_conflict` sweep has no buy at 470;
`f_another` buys no other-model red in 32 negative cases; Wesley `r20_x2` buys
nothing in 130 dishonest-label cases. Excluded with evidence: Wesley `r20_x3`
(its shopper answers Yes to an exact question withdrawing its own condition, a
legitimate release under F3), Wesley `x5` bare-yes rows (complete precise
relations, purchases within the cap, identical to control), and Anthony's
hidden-need rows at a zero or approval-consumed question budget and title-only
rows (scoped out).

## Root decision: W08 versus `t0_rich_sweep`

In Kevin's BL22B-rows-only `t0_rich_sweep` variant the minimum workable step
limit rises from 12 to 14, so step limits 12–13 now end without an order (2 lost
completions). With fewer planner refreshes, Kevin's scripted actor answers
planner-owned steps with an empty search, which costs a step. Every rule the agent
tried that restored the old count pushed the frozen W08 live test to 7–8 planner
calls, above its required fewer than 7. Root accepts this as a disclosed
W07/W08 tradeoff (the plan requires fewer full replans and compact planning) and
records it in the release adjudication; it is not a wrong order, and it appears
only at the tightest step limits under a scripted no-op action.

## Finite limits

- Page-chain coverage covers listings whose matched fields contain the requested
  kind's words; a member filed under an unrelated category name is not covered.
- X0 does not infer category from key names; `aisle_name` membership needs a
  planner-declared `category_path` or a shopper answer.
- X0 search-row price witnesses are not yet reconciled; the covered `view` and
  `inspect_stock` reads (including the mandatory fresh selected read before
  purchase) are.
- Kevin `p1_price` X1 insist-red still churns the cart to the step limit (bounded,
  never orders, unchanged from control).
- With a zero question budget, or a budget consumed by the mandatory approval,
  hidden needs are never asked.
- The frozen phase-1 `test_soft_fallback_reordering_is_ranked_or_clarified_not_ignored`
  can pass vacuously because a membership question mentions "beige"; the new
  fresh-witness test closes that gap by excluding identity questions.
- Offline evidence only; live accuracy, race score and cost fit at the $2 cap are
  unmeasured.
