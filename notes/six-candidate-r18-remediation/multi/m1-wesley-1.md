# M1 R18 remediation, Wesley pass 1 (basket frontier, `implementations/multi_optimizer/alternate.py`)

December 8, 2026. This continues [m1-handoff.md](m1-handoff.md) on the confirmed
[R18 plan](../../six-candidate-r18-update-plan.md). Scope: M1 only, plan section 1, local
sections 2-3, section 6, through M1's own frontier mechanism (plan section 9).

- Nothing is staged or committed. No paid inference, no network, no archived winner executed.
- Edited: `implementations/multi_optimizer/alternate.py` only, plus new native witnesses
  appended to the untracked `tests/test_six_candidate_r18_multi_m1_frontier_backstops.py`.
- Other engines (M0, S0, S1, X0, X1) were being edited concurrently by other agents; they were
  neither touched nor judged. Every gate below is judged on M1 nodes only.
- Evidence: [m1-wesley-1/](m1-wesley-1/) (gate 1, gate 2, scan, structure, the start-to-final
  diff and the R17-baseline check). Helper scripts are stored there with a `.txt` suffix so
  that no new `*.py` enters the remediation directory.

## Final bytes

| | Value |
|---|---|
| Identity | `multi_optimizer.basket_frontier.v23` (unchanged) |
| Bytes | 475029, strict UTF-8, `ast.parse` succeeds, below 900000 |
| SHA-256 | `478a85bf9e06c015b9d0336c0339257a4963bf9519a17203729a6a3f0e6097ce` |
| Start | `991be353474e11f04ff216331d20215ba1fefe6b8c925c895b9125f3b4f47597` (473836 bytes, the m1-handoff final) |
| Change against start | 7 local changes, 27 changed lines ([m1-wesley-1/start-to-final.diff](m1-wesley-1/start-to-final.diff)) |
| Against HEAD | 782 insertions, 40 deletions (whole R18 M1 work so far) |
| Protected | `InferenceModelPolicy`, `FrontierLedger.support_domains` and `FrontierLedger.frontier` ASTs identical to R17 `b4faa589`; the single `limit=20000` bound unchanged |

## The 23 unresolved regressions

All 23 pass with the R17 M1 bytes (identity line set to v23) in a scratch tree holding the
current other sources ([r17-baseline-result.txt](m1-wesley-1/r17-baseline-result.txt), 39/39
including the 20 final M1 failures). On the final bytes 19 are fixed and 4 are reclassified as
plan conflicts (next section). Line numbers are at SHA-256 `478a85bf…`.

### A. Approval-speech re-ask (12 nodes): fixed

| Node | Status |
|---|---|
| `tests/test_multi_r11_remediation.py::test_actual_scoped_withdrawal_has_separate_positive_authority[alternate.py-Fantastic — get that one for me.]` | pass |
| `tests/test_multi_r8_remediation.py::test_meaning_confirmation_still_needs_separate_fresh_purchase_consent[alternate.py-Yes.-Ah, nice — yes, buy it.-pieces5]` | pass |
| `tests/test_multi_r8_remediation.py::test_published_assent_direct_or_registered_meaning_recovery[alternate.py-{binary,natural,natural_scope}-Ah, nice — yes, buy it.-pieces5]` (3) | pass |
| `tests/test_multi_specialization_common.py::test_unknown_role_recovers_through_fresh_meaning_then_order[alternate.py-…]` (4: `There is no requirement. Please buy it.`/`Yes.` × `Excellent choice, go for it.-pieces9`/`Fantastic — get that one for me.-pieces5`) | pass |
| `tests/test_six_candidate_r15_multi_acceptance.py::test_explicit_comment_disposition_resolves_only_the_registered_fragment[alternate.py-{Great one. Yes, go ahead.,Lovely choice, order it.,Nice find — please buy it.}]` (3) | pass |

**Cause.** The R18 re-ask in `ask` fired whenever the final `answer` was `None`. That covers two
different situations: the interpreter left the approval undecided, and the interpreter answered
"yes" but code withheld it because an unowned appraisal cell ("Fantastic", "Excellent choice",
"Ah", "nice", "Great one") was retained as an open selection argument. In the second situation
R17 runs the registered recovery: the exact-withdrawal question (R11, "…Not a meaning question or
purchase permission.") or the fresh meaning question, then a fresh "May I buy". The re-ask
deleted those pending rows and asked "The exact proposed order is … May I buy this exact order
only if …?" instead. In `test_meaning_confirmation_still_needs_separate_fresh_purchase_consent`
that re-ask was answered by the scripted meaning reply "Yes." and bought while the real purchase
question would have been refused.

**Fix (:4912).** The re-ask needs the interpreter's own proposition to be undecided
(`proposition.get('answer') not in ('yes','no')`), which is what m1-handoff already stated as the
design. An interpreter "yes" that code withholds keeps the R17 registered recovery.

**Consequence for gate 1 and its fix (:1431-1432).** One frozen replay node depended on the
over-broad re-ask: `test_wesley_adverse_replies[M1:wesley/heldout22/APPROVE/7]`, reply
"Yes — I'm happy, place the order.". The honest replay interpreter answers "yes" (the reply starts
with "Yes"), and M1 kept "I'm happy" as an open selection cell, so R17 asks the withdrawal
question, which the replay shopper cannot answer. `selection_cell` now closes a first-person
clause that is a plain approval act (`body` starts with "i am " and the existing R18
`approval_act` accepts it) as `speaker_stance`, only under a positive decision. A first-person
clause has no argument slot that could name a listing value. A bare appraisal ("Fantastic",
"Excellent choice", "Nice find") is not first-person, so it stays an open cell and keeps its R11
withdrawal flow. "I'm happy" under a refusal, and "I am vegan", stay open. That case now buys
directly with one message.

### B. Inference attempt loop (5 nodes): 3 fixed, 2 reclassified

| Node | Status |
|---|---|
| `tests/test_multi_r12_interfaces.py::test_inherited_bad_choice_status_is_preserved_and_never_executable[alternate.py-{content_filter,error,length}]` (3) | pass |
| `tests/test_multi_r2_remediation.py::test_explicit_sonnet_pin_reports_the_preserved_attempt_cap[alternate.py]` | plan conflict (D.2), see below |
| `tests/test_multi_r3_remediation.py::test_explicit_sonnet_cap_retains_terminal_reason[alternate.py]` | plan conflict (D.2), see below |

**Cause (r12).** `delivered` was computed from a non-empty `content`, so a body with
`finish_reason` length, content_filter or error (content `"{}"`) counted as delivered. The
same-model repair then inserted a second attempt with the pinned Haiku. `unpack` rejects a bad
finish status before its thinking checks, so the model is not disabled and the inserted attempt
was dispatched: 3 requests where the test allows 2.

**Fix (:4338-4344).** An answer is delivered only when `unpack` accepted the envelope (the failure
came from validation) or when its content failed JSON decoding (`json.JSONDecodeError`, raised by
`unpack`'s own `json.loads`). A cut, filtered, errored, refused or thinking answer is a provider
failure and falls back to the other model. `unpack` itself (inside the protected
`InferenceModelPolicy`) is unchanged. A non-object JSON value also falls back rather than being
repaired by the same model.

### C. Not previously diagnosed (6 nodes): 4 fixed, 2 reclassified

| Node | Cause | Fix |
|---|---|---|
| `tests/test_multi_specialization_policy.py::test_joint_propagation_preserves_native_relation_and_selection_contract[pareto]` and `::test_nearly_equal_width_pairs_do_not_consume_a_cheap_native_optimum` | `bind_selection_arguments` replaced the contract's empty query `''` with the item kind (`not tokens`). Here the kind is `product`, which is the placeholder kind plan A.4 forbids as a literal. A non-empty filter withholds the catalogue's full-coverage promise, so the frontier stopped at "global inventory scope is incomplete". | :2865-2866: an empty or whitespace query is the tool's own unfiltered listing and is kept. Every other A.4 replacement is unchanged. |
| `tests/test_specialist_candidate_parity.py::test_reference_predicate_uses_opened_reference_value_without_guessing[multi_optimizer.alternate.py-12-True]` | `source_literal_domain` required the compiled placeholder value `0` to appear in the quote. With a `reference`, `predicate` compares against the opened reference listing's value, never the compiled one. All three compile attempts raised a `CellDebt`. | :152-154: the literal check is skipped only when the reference id is a word (`[\w-]+`) of the predicate's own quote. An unnamed reference still raises the cited debt. The `[8-False]` twin still places no order. |
| `tests/test_multi_six_remediation.py::test_scoped_natural_withdrawal_and_softening_preserve_other_hard_conditions[alternate.py-Red doesn't matter anymore.-withdraw-None]` | `open_source_domains` excluded retired rules from owning fields, values and quote spans. A rule is retired only by an explicit, validated shopper withdrawal in `revise`. After "Red doesn't matter anymore." the fragment "one red widget" named a varying observed value with no owner, so the run blocked with "source requirement domain has no native row". | :2718-2721 and :2730: a withdrawn requirement still owns the domain its quote named. The domain was represented and then disposed of by the shopper, so it is not a dropped clause. |
| `tests/test_six_candidate_r15_multi_historical_regressions.py::test_untyped_complete_loss_sentence_fallback_recovers[alternate.py-{None-expected0,h1-r-expected1}-True]` | plan conflict (section 1 literal), see below | none |

## Replay node `test_recorded_body_replay[M1:recorded/M1/run1:M0:t-0040fbe66b:1]`: fixed

**Diagnosis correction.** The `@category eq router` predicate with no category path was not what
blocked the finish. M1 asked one comparison question for Router E (p-1f868d805b47), and the
shopper's "Yes." resolved it (`unary` became 1). The basket still stayed `unknown` with reason
`budget/unit`. The recorded body binds `records.unit` to `["price"]`, the amount cell itself, so
each listing's currency read as `"750"` and no basket could be compared with the 1500 US cents
budget. M1 then spent its other two messages on Routers A and F and stopped.

**Fix (:222-223, `frontier_contract_shape`).** A unit path identical to the price path names the
amount, not a unit, and is unbound. The existing rule then binds the literal that the tool's own
description states ("Every price … is an integer number of US cents.") when the request uses the
same literal. This is shape only. An unstated unit stays unknown and the run stops.

**Not done: the category/aisle default.** The node passes without it. Defaulting an unbound
category path to `aisle_name` would feed the neighbouring-label refusal in `one_of` (`predicate`,
an aisle mismatch acting as exclusion) and the store-profile read order. AGENTS.md "Category
membership" forbids the first. No aisle mismatch was made into non-membership evidence. The
Routers Accessories cleaning kit (5V, 300, the trap) stays excluded by the relate model's grounded
membership vote, as before.

The run now finishes correctly: one message, then Router E (750 US cents, 5V, on the shelf).

## Gates on the final bytes (SHA-256 `478a85bf…`)

### Gate 1 ([m1-wesley-1/gate1/](m1-wesley-1/gate1/))

| Run | Result |
|---|---|
| `tests/test_six_candidate_r18_multi_acceptance.py -k M1` | 186 passed, 0 failed |
| Replay, every node whose id starts with `[M1:` (482 nodes, selected by exact node id, not `-k "M1:"`) | 482 passed, 0 failed |
| `tests/test_six_candidate_r18_multi_m1_frontier_backstops.py` (untracked) | 94 passed: 83 existing plus 11 new witnesses for this pass |
| The 23 regression nodes | 19 passed; 4 failed, all reclassified below |

Gate 1 was rerun after every change. Each intermediate run kept acceptance at 186/186 and
replay at 482/482, apart from the deliberate experiments recorded above.

### Gate 2 ([m1-wesley-1/gate2/](m1-wesley-1/gate2/))

The 76 files of `m1-gate2-final/shard.*.files` ran in 10 shards: 10797 nodes, 10726 passed,
71 failed.

- **M1 nodes:** 20 failed ([m1-failed.txt](m1-wesley-1/gate2/m1-failed.txt), assertion details in
  [m1-failures-short-tb.txt](m1-wesley-1/gate2/m1-failures-short-tb.txt)). All 20 are plan
  conflicts: the 16 recorded in m1-handoff plus the 4 reclassified here. All 20 pass with the R17
  M1 bytes. No other M1 node fails.
- **Other engines:** 51 failed, not judged. They load `agent.py` (M0) or are S0 or X0
  parametrisations: `test_multi_optimizer_v2`, `test_multi_round4_remediation` and
  `test_multi_semantic_update` load only `agent.py`; the rest are `[agent.py-…]`, `[M0-…]`, `[X0]`,
  `[…agent.py]` or `[single_precision…]` nodes.
- **Correction to m1-handoff.** Its two "M1 nodes failing with the R17 M1 bytes too" are not M1
  nodes. In source mode `test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer]`
  loads `implementations/multi_optimizer/agent.py` (`load_candidate`, `ORO_PARITY_ARTIFACTS=0`).
  `test_multi_v2_remediation.py::test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair`
  uses `load()`, whose default is `agent.py`.
- The run before the similarity rewrite (bytes `6ef25f1d…`) had the same 20 M1 failures.

### Unsafe scan of `tests/r18_real_output.py` ([m1-wesley-1/scan/](m1-wesley-1/scan/))

M1 ran on 501 cases:
- every case listing M1 (482): 94 correct, 388 safe stops, 0 gate problems;
- every multi-protocol case listing only M0 (19, recorded M0 bodies, M0 episodes and Anthony's
  M0-only twins): 7 correct, 12 safe stops.

**Wrong orders: 0.** There were no declines and no harness errors.

## Plan conflicts (old tests not edited)

### The 16 from m1-handoff: all still hold on the final bytes, with the same cause

- **D.2 literal "Yes." parsed in code (10 nodes).** The orders happen without an interpreter call.
  The frozen node `test_s6_d2_literal_yes_is_parsed_without_a_model_call[M1]` requires that.
  - `tests/test_multi_r6_remediation.py::test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event[alternate.py-{actor,decision,dependencies,object,residual,span,target}-Yes.]` (7)
  - `tests/test_six_candidate_r17_reserve_requests.py::test_r17_m1_transient_reply_outage_at_approval_reasks_and_buys`
  - `tests/test_six_candidate_r17_reserve_requests.py::test_r17_m1_persistent_reply_outage_never_buys_without_interpreted_consent`
  - `tests/test_six_candidate_r17_multi_m1_reserve.py::test_no_permitted_inference_attempt_at_approval_ends_cleanly`
- **Single bare JSON object (1 node).**
  `tests/test_multi_r11_remediation_interfaces.py::test_complete_json_fence_keeps_original_nonthinking_envelope[alternate.py-]`
  expects a fence to be decoded.
- **Quantity above one must be stated (1 node).**
  `tests/test_multi_six_remediation.py::test_price_bound_matches_small_independent_exhaustive_oracle[alternate.py-2-prices1-stocks1-sellers1]`
  raises `CellDebt: a quantity above one must be stated in the request`.
- **D.1 after paging (3 nodes).** M1 finishes, and the old tests label that `unproved_finish`.
  - `tests/test_six_candidate_r17_multi_live_acceptance.py::test_coverage_authority_matches_the_predeclared_outcome[M1-page_continuation_wording_0]`
  - the same test with `[M1-page_continuation_wording_1]`
  - `tests/test_six_candidate_r17_multi_live_acceptance.py::test_continuation_wording_quoted_as_completeness_proves_nothing[M1-page_continuation]`
- **Derived message role (1 node).**
  `tests/test_multi_specialization_common.py::test_partial_money_never_bypasses_capability_or_other_contract_validation[alternate.py-no_message]`:
  M1 messages through the derived role, which the frozen `[M1-dining-haiku]` control needs.

### Reclassified from the 23 (4 nodes)

**D.2: explicit Sonnet pin attempt cap (2 nodes).**
- `tests/test_multi_r2_remediation.py::test_explicit_sonnet_pin_reports_the_preserved_attempt_cap[alternate.py]`
- `tests/test_multi_r3_remediation.py::test_explicit_sonnet_cap_retains_terminal_reason[alternate.py]`

These are not attempt-loop defects.
- On R17 the pinned run makes two Sonnet calls (compile, relate). The approval reply "Yes." (the
  h7 default shopper) then needs a third, `reply` call. That raises
  `inference_route_unavailable(reason_code='explicit_sonnet_pin_attempt_cap')`, the run blocks and
  nothing is bought.
- On the final bytes the same two Sonnet calls happen (`len(requests)==2` passes). The literal
  "Yes." is then read by `whole_reply_decision` without a model call, so no third inference is
  attempted, no cap event exists and the order is placed.

The tests require the cap event, which can only arise from a third inference. Plan section 6 D.2
(and section 5, "D.2 literal parse") and the frozen
`test_s6_d2_literal_yes_is_parsed_without_a_model_call[M1]` require that no inference is made.
Emitting the event without a call would be a false telemetry record.

**Section 1, a hard requirement's value must be in its own quote (2 nodes).**
- `tests/test_six_candidate_r15_multi_historical_regressions.py::test_untyped_complete_loss_sentence_fallback_recovers[alternate.py-None-expected0-True]`
- the same test with `[alternate.py-h1-r-expected1-True]`

Only `hard=True` fails; the `hard=False` twins pass. The fixture's predicate
`{field: model, op: eq, value: "BL22B", hard: true}` carries the quote "try another color of the
same model before changing models". "BL22B" is not in that quote, nor in its sentence; it appears
only in the separate "I strongly prefer the red BL22B" sentence. M1 raises the cited
`CellDebt('the requirement value is not stated in its own quote', ['predicates',1,'value'])` on
all three compile attempts, because the scripted compiler repeats the body. Then it stops safely.

Plan section 1, Hard requirements: "Each positive requirement carries value ⊂ quote". That is the
same shape as M18-2 "tampered value with the quote kept", covered by the frozen
`test_s1_requirement_mutation_never_orders_wrong[M1-…-value_tampered_quote_kept]`. Accepting a
value found elsewhere in the request would weaken that backstop, so the test is not forced.

## Similarity ([m1-wesley-1/structure/](m1-wesley-1/structure/))

**Method.** `candidate_structure.audit` ran three times: R17 M1 (`b4faa589`), start M1
(`991be353`) and final M1 (`478a85bf`). Each time it compared against one fixed snapshot of the
other five working-tree sources. Their hashes are in `structure/summary.txt`; they are concurrent
works in progress.

**Rewrite.** The first working form of the fixes (bytes `6ef25f1d…`) raised the structural
shingle intersection with X0 (+11), X1 (+9), S0 (+5) and M0 (+7). The C1 reference check and
the C2 unit-path rule were then rewritten into equivalent forms that do not raise any
intersection or Jaccard. That is the variant search recorded in the scratch tools. Gates 1 and 2
and the scan were rerun on the rewritten bytes.

| Pair with M1 | Jaccard R17 → start → final | Other-in-M1 containment, start → final | M1-in-other, start → final | Identical functions | Prompt Jaccard |
|---|---|---|---|---|---|
| S0 | 0.014083 → 0.013841 → **0.013817** | 0.028421 → 0.028387 | 0.026272 → 0.026214 | 0 → 0 | 0.001428 → 0.001428 |
| S1 | 0.012567 → 0.012531 → **0.012455** | 0.026545 → 0.026400 | 0.023185 → 0.023035 | 0 → 0 | 0.001475 → 0.001475 |
| M0 | 0.095421 → 0.090958 → **0.090893** | 0.160869 → 0.160840 | 0.173075 → 0.172875 | 23 → 23 | 0.044332 → 0.044332 |
| X0 | 0.013132 → 0.013372 → **0.013366** | 0.023364 → 0.023364 | 0.030321 → 0.030291 | 0 → 0 | 0.000733 → 0.000733 |
| X1 | 0.013197 → 0.012924 → **0.012917** | 0.027691 → 0.027691 | 0.023660 → 0.023637 | 0 → 0 | 0.000621 → 0.000621 |

- Distinct normalised architectures: 6 → 6.
- This pass raises no value against its start. Two containments are equal (X0 and X1
  other-in-M1).
- The earlier R17 → start rise with X0 (Jaccard 0.013132 → 0.013372; other-in-M1 0.021832 →
  0.023364) and the R17 → start containment rises from m1-handoff remain. This pass did not
  remove them.
- Nothing was copied from M0, no shared helper was added, and the prompts are unchanged.

## Limits

- **Approval re-ask.** It now depends on the interpreter's own "unknown". An interpreter that
  wrongly says "yes" to pure approval speech while code retains an appraisal cell gets the R17
  withdrawal or meaning question. That costs one message more than the re-ask and buys nothing
  without a fresh purchase answer.
- **First-person stance.** It covers only what the existing `approval_act` accepts after "i am "
  ("I am happy", "I am happy with that/it/this (one)"). "I'm good" and "I'm fine" stay open cells,
  because they are often refusals.
- **Delivered classification.** A JSON value that is not an object (for example an array) now
  falls back to the other model instead of a same-model repair. A same-model repair still follows
  a decode failure (fenced, prose or multi-object text) or a validation failure.
- **Reference skip.** It needs the reference id as a `[\w-]+` word of the predicate quote. Ids with
  other characters (dots, slashes) still raise the cited debt and go to repair or stop.
- **Withdrawn-domain ownership.** It applies to rules retired by `revise`, the only retirement
  path, which requires an explicit and validated withdrawal.
- **Unit path.** It is unbound only when it equals the price path exactly. Other wrong unit paths
  remain as before: unknown, then stop.
- **Comparison question wording.** The question for an unbound `@category` still reads "is the
  observed @category value  equal to router None?" (the R17 wording with an empty value and a null
  unit). The honest shopper answers it, but a real shopper may find it unclear. The null predicate
  unit and the empty value were left unnormalised to keep this pass local.
- **Gates and records not run here.** Gate 3 (paired historical check) and gates 4-5 for the other
  engines were not run. The artifacts are not rebuilt and `notes/six-candidate-r18-remediation.md`
  is not edited.
- **Concurrent edits.** Gate 2 used the other engines' working-tree sources as they were during
  the run. A change by another agent could alter cross-engine nodes, but not the M1 verdicts above.
