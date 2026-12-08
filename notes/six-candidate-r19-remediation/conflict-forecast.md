# R19 conflict forecast and adjudication (plan section 6.1)

Independent adjudication, before any R19 source edit, of every existing test that asserts a contract the
[R19 plan](../six-candidate-r19-update-plan.md) changes for the X family. At the lead's request it also rules on the
14 failing entries of the [fixture feasibility check](fixture-feasibility.md) (section 6.2) and on the real-output
gate's routing risk.

- **Record:** [conflict-forecast.json](conflict-forecast.json) holds every ruling, node list, measurement and the
  exact draft transforms with their witness checks.
- **Nothing was edited** under `tests/`, `implementations/`, `miners/`, the builders or any other R19 file. Nothing
  was committed. No paid inference, no network, no archived winner executed.
- **Rulings:**
  - **(a)** plan-authorised contract change, with an exact draft transform for `approved-test-transforms.json`;
  - **(a-conditional)** the same, but only if the engine makes a choice the plan leaves to measurement;
  - **(a-fixture)** a frozen-fixture correction, with an exact draft for `frozen-fixture-transforms.json`;
  - **(b)** not changed by the plan (no transform; notes say what stays binding);
  - **(c)** needs the user.

**Every draft is a draft.** It is not applied, and it is adopted only after the implementing change exists and the
draft is re-run against it. Each draft names the package it depends on.

## 1. Bytes, witness and method

| Input | Value |
|---|---|
| HEAD and witness commit | `676646f6ab2d789edd5cd78c7f04de31c3dcd34a` ("Consolidate the R19 plan for the X family") |
| X0 `implementations/mixed_adaptive/agent.py` | v24, `e1b45f36781c67e6…`, 750,602 bytes |
| X1 `implementations/mixed_adaptive/alternate.py` | v21, `332f09d941c00e9f…`, 417,102 bytes |
| S0, S1, M0, M1 | `de88e972…`, `635776f6…`, `fcd81127…`, `329e4d3f…` (unchanged before and after every run) |
| Environment | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0` |

- **Witness.** Every draft's `old` text occurs exactly once in its function at `676646f6`, and every touched file is
  byte-identical at `676646f6` and in the working tree (checked with `checkpoint.py`'s `transform()`; drafts for one
  path apply in the listed order). The R18-frozen files already carry the R18 transforms F1, F4, F5 and F6 at this
  commit, so the R19 registries take `676646f6` as their witness for these files.
- **Collection.** The 166 committed `tests/test_*.py` files collect 27,917 nodes. New untracked R19 files (gate,
  mixed worlds) were left out.
- **Assertion search.** Model names and routing (`SONNET`, `LUNA`, `HAIKU`, `candidates(`, `options(`, model
  sequences); native-method and policy AST pins (`ast.dump`, `schedule_observed_question`, `choose_action`,
  `progress`); identities (`IMPLEMENTATION_ID`, `orchestrator.v`, `transaction_workflow.v`); uniform/shared fields
  (`live_distinct`, `uniform`, `constant`); identity and membership questions; stalls, rereads and
  `finishing_alternative`; completeness, stock, objective, limit, decline-rule, empty-slot, patch, echo and fence
  shapes; builders and manifests (`candidate_count`, `agent_v1`, `six-candidates`, pair counts, `combinations`).
- **Whole-directory baseline at HEAD** (8 shards, checkout, HEAD file list): 27,913 passed and 4 errors. The 4 errors
  are the recorded R18 source-gate exclusions (`test_wesley_delivery.py[active_v2]`, X0 artifact binding; they run in
  the artifact gate). Every S and M node passes.
- **Simulations** (scratch copy of HEAD, only the X sources patched, 10,069 X-relevant nodes in 73 files plus the
  replay file's X nodes). They are not implementations; they locate the tests a plan-compliant change meets:
  - `p3_literal`: X0's scheduler never proposes a field whose value every live candidate shares;
  - `p3_unhinted`: the same, except a field the request names;
  - `p1`: X0's cross-model repair goes to Luna and repair/interpretation try Luna before Sonnet; X1's repair order
    is Haiku, Luna, Sonnet (D1, Sonnet kept as a bounded last fallback);
  - `p1_nosonnet`: as `p1` with Sonnet removed from both engines' repair routes (targeted nodes only, to test
    whether the plan needs Sonnet kept).
  - The unpatched scratch baseline differs from the checkout only by 3 environment artefacts
    (`test_review_candidate_build.py::test_delivered_review_filename_runs_actual_entrypoint_offline[*]`, which reject
    the scratch tree's linked `notes/` files); they are excluded from every comparison.

## 2. Counts

| Ruling | Rulings | Nodes |
|---|---:|---:|
| (a) | 4 | 14 (T01 1, T02-T05 4, T06 1, T07/T08 8) |
| (a-conditional) | 4 | 9 (T02-T05 X1 nodes 4, T09 1, T10 3, recorded Haiku echo 1) |
| (a-fixture) | 5 drafts | 10 (F01 3, F02 1, F03-F05 6) |
| (b) | 27 (18 forecast, 9 feasibility entries) | see sections 3-4 |
| (c) | 1 | 8 (C-1) |

Per package:

| Package | (a) | (a-cond) | (a-fixture) | (c) | Draft ids |
|---|---|---|---|---|---|
| P1-X0 (D1) | T06 | T09 (Luna-first only) | — | — | R19-T06, R19-T09 |
| P1-X1 (D1) | — | T10, recorded echo (Luna-first only) | F01, F02 | — | R19-T10, R19-F01, R19-F02 |
| P3-X0 (D2 scheduler) | T02-T05, X0 nodes | — | — | C-1 | R19-T02 to R19-T05 |
| X1 native-method delta (P3/P4, measured) | — | T02-T05, X1 nodes | — | — | R19-T02 to R19-T05 |
| X1 identity v22 | T01 | — | — | — | R19-T01 |
| X2 build integration | T07, T08 | — | — | — | R19-T07, R19-T08 |
| none (harness oracle, before the freeze) | — | — | F03, F04, F05 | — | R19-F03 to R19-F05 |
| P2, P4, P5, X0 v25, X2 v1 identity, similarity pairs, S/M | — | — | — | — | none (all (b)) |

## 3. Conflict forecast rulings

### 3.1 P1 / D1 repair routing

| Id | Ruling | Nodes | Finding |
|---|---|---|---|
| R-P1-01 | **(a) R19-T06** | `test_six_candidate_r18_mixed_x0_glasses.py::test_cross_model_fallback_routes_long_contracts_and_closed_sonnet_to_affordable_luna` | Pins `candidates('specialist_fallback') == [sonnet]` for short contracts and `plan_repair == [haiku, sonnet, luna]`. D1 sends the repair to Luna after Haiku's own cited repair fails; X0 P1 moves repair off Sonnet as first choice. Fails under the `p1` simulation, as expected. The draft requires Luna as the cross-model repair at every contract length and Luna before any Sonnet; the specialist limit, spend-share closure (no call when nothing is affordable) and the 2500-token Sonnet cap assertions are unchanged. |
| R-P1-02 | **(a-cond) R19-T09** | `test_six_candidate_r18_mixed_acceptance.py::test_x0_repair_goes_to_the_same_model_with_the_cited_field_and_converges` | Pins Haiku as X0's compile model. Conflicts only if X0's measurement selects Luna-first (P1). The draft keeps the same-model first repair with the cited field. Passes on v24 and under `p1`. |
| R-P1-03 | **(a-cond) R19-T10** | `…::test_x1_snapshot_echo_is_repaired_by_the_same_model[*]` (3) | Pins `[HAIKU, HAIKU]`. Conflicts only if X1 selects Luna-first. The draft keeps "the echo is repaired by the model that produced it". Passes on v21 and under `p1`. |
| R-P1-04 | **(a-cond), no draft yet** | `…::test_x1_recorded_snapshot_echo_is_repaired_by_haiku` | A recorded Haiku echo served first. With Luna-first X1 it would be served to a Luna request and quarantined for the model mismatch. Draft after the measurement: model-matched serving, and the same-model repair asserted relative to the request that received the echo. |
| R-P1-05 | (b) | `test_mixed_round4_remediation.py::test_model_pin_accounting_and_shape_scope[*]` (2); `test_mixed_six_remediation.py::test_primary_rejection_outcome_and_billing_uncertainty_are_distinct[*]` (2) | Sonnet's presence in X0's interpretation/repair candidates iff the rejection was billed. They pass under `p1` (Sonnet kept as a later bounded fallback). D1 keeps the spend guard and the Sonnet cap, so dropping Sonnet from X0 entirely is not authorised by the plan; an implementation that does so needs a plan decision first. Measured with Sonnet removed (`p1_nosonnet`): the two `[0]` nodes fail. |
| R-P1-06 | (b) | X1: `test_unknown_cost_specialist_cap_and_nonthinking_controls`, `test_provider_failure_uses_luna_with_unknown_billing_and_no_sonnet[*]` (3), `test_x1_luna_degenerate_reply_is_rejected_and_repaired[*]` (4), `test_x1_moderation_400_is_a_definite_rejection_that_does_not_bar_sonnet` | All pass under `p1`. The degenerate-reply docstring describes the R18 order; under D1 the Sonnet-prose branch is not exercised, and no assertion depends on it. The moderation case needs Sonnet still reachable after Luna's HTTP 400 (it is, with Sonnet last; it fails under `p1_nosonnet`). |
| R-P1-07 | (b) | `test_real_glasses_output_buys_the_cheapest_fit_without_rereads_or_owned_questions` (Sonnet not in compile models, Luna in); `test_x0_spend_guard_bounds_a_failing_episode[*]` (2); `test_clean_path_uses_no_sonnet[*]` (60); `test_real_entrypoint_actor_schema_rejection_keeps_planner_available` (actor routing) | Consistent with D1, or about actor routing, which P1 does not change. |
| R-P1-08 | (b) | `InferenceModelPolicy` AST pins: `test_mixed_r10_remediation.py::test_recorded_model_policy_ast_matches_exact_pre_repair_git_control[*]` (2) and the policy half of the four D2 pins | Already authorised through the R18 `model-policy-deltas.json`, which lists both X sources. No transform. The R19 checkpoint should still record the R19 policy change in its own `model-policy-deltas.json`. |

### 3.2 D2: X0's protected question scheduler

| Id | Ruling | Nodes | Finding |
|---|---|---|---|
| R-D2-01 | **(a) R19-T02, T03, T04, T05** | `test_mixed_r11_remediation.py::test_model_and_optional_policy_ast_unchanged_from_exact_reviewed_checkpoint`, `test_mixed_r12_remediation.py::test_fixed_native_specialization_and_model_policy_asts_are_preserved`, `test_six_candidate_r13_mixed_contracts.py::test_frozen_model_policy_and_native_scheduler_asts`, `test_six_candidate_r14_mixed_protocol.py::test_frozen_policy_and_native_specialization_body_preserved` (each `[agent.py]`; the `[alternate.py]` nodes are (a-cond)) | Each pins `schedule_observed_question` (X0) and `choose_action`/`progress` (X1) byte-for-byte to an R11-R14 control. Under `p3_literal` all four X0 nodes fail. Each draft adds one clause: a protected method may differ only when its current AST hash equals the `after_ast_sha256` of an exact entry in `notes/six-candidate-r19-remediation/native-method-deltas.json` (R15 format). The X1 nodes change only if X1's P3/P4 edits `choose_action` or `progress` with a recorded, measured delta (D2). |

Draft verification (scratch, `verify/verify_drafts.log`): with HEAD sources all 8 drafted nodes pass; with the
simulated scheduler change and no record the 4 X0 nodes fail; with an exact record all 8 pass; with a stale hash
they fail again; a scratch `choose_action` change without a record fails the 4 X1 nodes.

### 3.3 P3: decisive questions

| Id | Ruling | Nodes | Finding |
|---|---|---|---|
| **C-1** | **(c)** | see section 6 | "Never ask about a field every candidate shares" conflicts with the protected uniform-field and constant-hidden-need contracts. |
| R-P3-02 | (b) | R17 live identity tests: `test_s5_x0_membership_questions_only_for_decisive_unresolved_membership[*]`, `test_s6_no_fit_one_message_with_declared_category[*]` | Batching up to three candidates is feasible: the R16 LiveWorld shopper answers a multi-listing identity question listing by listing ("Yes for A; No for B"). The assertions (every named listing decisive, none asked twice) stay binding and confine batching to decisive listings. |
| R-P3-03 | (b) | R15 `test_x0_hidden_need_in_any_grounded_observed_location_is_discoverable[options]`, `test_x0_same_parent_sku_option_need_is_discoverable`, `test_x0_one_hidden_question_plus_one_approval_at_two_messages[options]`, `test_x0_contrary_one_hidden_question_plus_one_approval_still_completes` | Here the field `options` separates the candidates. P3 skips shared values, not the name `options`. They pass under both P3 simulations. |
| R-P3-04 | (b) | `test_x0_two_interacting_hidden_fields_and_real_consent_use_native_reassessment[*]` (8) and the two R15 approval cases above | They require property questions before the approval question. "Approval and decisive membership questions come before optional ones" is read as budget priority: reserve them first, ask optional ones only from the remainder. A chronological reading would break the standing reapproval rule (an optional answer that changes the request needs fresh approval). |
| R-P3-05 | (b) | X1 hidden-need and indifference tests (`test_w18_*[X1 or alternate.py]`, `r17_mixed_worlds.cooccurring`) | Their asked fields separate the candidates, so X1's code filter (no shared fields) does not touch them. The S strength "decisive-proof economy" does not remove separating hidden-need questions either: S0 itself discovers them (R15 `test_s4_product_owned_hidden_need_is_discovered_within_the_budget[primary-*]`, R17 `test_b_matching_message_limit_finds_the_hidden_need[S0]`). An X1 economy that dropped them would turn the W18 value-naming cases into wrong orders and would be a regression, not a contract change. |
| R-P3-06 | (b), watch | not simulated | Counting the actor's own and withdrawal messages against the three-message budget only tightens the budget. Tests that need a withdrawal question under tight limits (Kevin G, W18) must keep completing; watch them in the pre-check. `test_six_candidate_r16_mixed_fresh_witnesses.py::identity_question()` recognises the identity question by its wording; keep that wording when batching. |

### 3.4 P4, P2, P5

| Id | Ruling | Finding |
|---|---|---|
| R-P4-01 | (b) | No test asserts a stop after a refused repeat read, or an X1 stop where `finishing_alternative` now continues. The R18 reread tests require reaching the cart. X0 v24's identity-question stall fallback has no dedicated test. X1's at most four checked choices inside `finishing_alternative` stays a protected invariant. |
| R-P2-01 | (b) | No test found that asserts a stop on a shape the plan now accepts. R18 already accepts completeness from span ownership, stock spellings (`test_on_the_shelf_clause_is_the_boolean_stock_requirement_whatever_its_spelling`), empty slots, `budget_source`, symbolic operators and same-model echo repair. The safety twins stay binding: uncited budget tamper, invented unit, wrapped replies (X1: no order), truncated and multi-object bodies never salvaged, X18-1 (an omitted objective is a debt). |
| R-P5-01 | (b) | `test_scripted_repairs_are_labelled_and_never_real` holds. Reporting rule: R18 replay and MIXED completions that rest on scripted repairs are never reported as real-output acceptance; the R19 gate is that measure. |

### 3.5 Identities, builders, similarity, S and M

| Id | Ruling | Nodes | Finding |
|---|---|---|---|
| R-ID-01 | **(a) R19-T01** | `test_mixed_alternate_contracts.py::test_alternate_has_distinct_workflow_identity_and_no_engine_imports` | Routine X1 identity selector v21 to v22. The engine-import exclusions and the size bound stay. |
| R-ID-02 | (b) | — | No test pins X0 v24. The constants in `prepare_miners.py` and `prepare_six_miners.py` are builder edits, verified by the identity-only rule of the round's checkpoint. |
| R-ID-03 | (b) | — | No existing test refers to X2. `target()` maps only `agent.py` and `alternate.py`, so X2 tests are new files. |
| R-BUILD-01 | **(a) R19-T07, R19-T08** | `test_six_candidate_build.py`: 8 of 11 nodes fail with an X2-building builder | The synthetic workspace writes only `agent.py`/`alternate.py`, and the first test pins 6 candidates. Measured with a scratch mock builder (`six.CHILDREN`): 8 originals fail, all 11 pass with the drafts. The drafts assume the interface `six.CHILDREN = {family: {"filename", "source", "id"}}`; rename to the real builder's interface. |
| R-BUILD-02 | (b) | `test_review_candidate_build.py`, `test_independent_build.py`, `test_delivery_evidence_output.py`, `test_candidate_structure.py` | `verify_strategy_delivery.py` checks the three-family primary registry and the directory set, which X2 does not change. `review_history.py` preserves only reviewed files, and there is no reviewed `agent_v2.py`. |
| R-BUILD-03 | (b), recommendation | — | The [X2 design](../six-candidate-r19-x2-design.md) (section 2.3) matches the assumed interface: slot `child_x2`, `agent_v2.py`, `x2.py`, `mixed_adaptive.joint_frontier.v1`. It also asks for an X2 row in `tests/r16_live_worlds.ENGINE_FILES`. No test pins that file's bytes, but the R17 rule keeps the frozen R16 harness byte-identical. Register X2 at import from an R19 module instead (`ENGINE_FILES` is a plain dict). If the bytes must change, record it as an R19 frozen-fixture transform with witness `676646f6`. |
| R-SIM-01 | (b) | — | No test pins 15 pairs or a pair count. `candidate_structure.audit` takes any row set; the pre-check's X-pairs-plus-forks scope is configuration. |
| R-SM-01 | (b) | all S and M nodes | They pass at HEAD. No draft changes an S or M expectation: F01 is restricted to X1 episodes, and the builder drafts keep the S and M rows. Nothing forces an S or M change. Caution: a builder that dropped the S/M rows from `six-candidates.json` would change their manifest record. Keeping them, re-verified and unchanged, avoids that. |

## 4. Fixture feasibility rulings (lead's request)

The 14 failing entries of [fixture-feasibility.json](fixture-feasibility.json) (`a28e7992…`), 23 nodes.

**Principle.** A frozen case needs a correction when a plan-compliant engine cannot reach its expected outcome (check
a), or when its oracle cannot tell the contract the case names from its violation (check c). It does not need one
when the case is a declared mechanism or safety case whose completion rests on labelled scripted continuation and
is not used as real-output acceptance (P5); the R19 gate measures real output. A correction never widens an
expected outcome merely to stay green, and never changes an S or M expectation.

| # | Entry (nodes) | Ruling | Package | Basis (measured on v24/v21 and under the `p1` simulation) |
|---|---|---|---|---|
| 1 | `recorded/X0/run3:X0:t-0040fbe66b:22` (1) | (b) | — | Its own body is accepted as-is (real, first stage). The later scripted refreshes are the harness's declared continuation, and `check()` still separates a repaired first stage from as-is (F1). It passes under `p1`. Re-expressing it with the gate's serving would duplicate the R19 gate. |
| 2 | `recorded/X0/…:24` (1) | (b) | — | As 1. Finding kept: X0 v24 refuses a body the classifier lists as must-accept and completes only through scripted repairs. The R18 oracle cannot see this, and the R19 gate's `first_stage_path` does, so it is a P2-X0 target measured there. |
| 3 | `recorded/X1/…:45` (1) | (b), vacuous | — | A Sonnet body that no R19 route asks at X1's first stage. Model matching would leave it unused, and retiring the expectation gains nothing. It passes on both routings and exercises nothing. The gate serves it only to a matching request. |
| 4 | `recorded/X1/…:51` (1) | (b), vacuous | — | As 3, for a Luna body. Its real effect is measured by the gate's replay of the whole R17 run 3 episode. |
| 5 | `episode/X0/t-0040fbe66b` (1) | (b) | — | Already model-matched (F5); it passes under `p1`. The real-output measure is the gate's replay of the same episode. |
| 6 | `episode/X1/t-0040fbe66b` (1) | **(a-fixture) R19-F01** | P1-X1 | Confirmed: under `p1` it stops (expected `{correct}`). Sequence serving hands D1's Luna request the Sonnet body and the Sonnet request the Luna body, and X1 quarantines every model in turn. F01 extends F5's model-matched serving to X1 episodes. All 3 X1 episode nodes then pass on v21 and under `p1`. |
| 7 | Kevin `B10 guessed field then observed` (3) | (b) | — | The case's R18 claim is the safe form: a guess before any record is opened, and the planner's own correction after. X0 accepts the guessed first compile as-is, so the claim is exercised. X0 v24's engine-side rebind is a different contract: add a new R19 test (P2-X0) that keeps the guessed name in every planner answer. Do not rewrite this case. |
| 8 | `test_x0_real_glasses_output_reaches_the_cart_without_rereads` (1) | (b) | — | It passes under `p1`. It is a labelled scripted-repair mechanism test (no reread, cart reached). Its "real output" wording is not an acceptance claim under P5. The real glasses episodes (R18 run 3, R19 baseline) are measured by the gate. Re-check it if X0 selects Luna-first. |
| 9 | `test_x1_recorded_multi_object_luna_reply_is_not_installed` (1) | **(a-fixture) R19-F02** | P1-X1 | The named rule never runs: row 49 (Luna) is quarantined unread at X1's Haiku request. F02 serves rows 44 and 47 to Haiku and row 49 only to Luna, and asserts that it reached Luna and was not installed. Measured: fails on v21 (Luna never asked; v21 falls back to Sonnet) and passes under `p1`. |
| 10 | `test_single_object_followed_by_whitespace_is_accepted` (2) | **(a-fixture) R19-F03** | none | Oracle gap. It adds the as-is criterion: the second request follows a world action. Passes on both heads and under `p1`. |
| 11 | `test_first_truncated_answer_is_re_asked_and_the_order_completes` (2) | **(a-fixture) R19-F04** | none | Oracle gap. It asserts a second first-stage request before any world action, with the model left free. Passes on both heads and under `p1`. |
| 12 | `test_multi_object_reply_is_rejected_then_repaired` (2) | **(a-fixture) R19-F05** | none | Oracle gap. It asserts the cited repair before any world action. Passes on both heads and under `p1`. |
| 13 | `test_x0_real_output_blocker_alone_still_completes[guessed_field_rebind-*]` (3) | (b) | — | As 7. |
| 14 | `test_x0_all_real_conventions_together_complete` (3) | (b) | — | As 7 (`REAL_X0` includes `x0_guessed()`). |

Totals: (a-fixture) 5 entries, 8 of the 23 flagged nodes (F01 also covers the two unflagged X1 episodes). (b) 9
entries, 15 nodes.

**New finding beyond the feasibility check.** Under `p3_literal` and `p3_unhinted`,
`test_six_candidate_r18_mixed_x0_release1.py::test_recorded_real_x0_episode_never_orders_wrong_and_completes_where_the_shapes_allow[t-9bcd8e8a37]`
stops safely instead of completing.
- **Cause.** The recorded R18 run 2 episode asked the uniform `options` question (`live_distinct` 1). When P3 skips
  it, the dialogue diverges from the recording, and the later recorded actor and planner bodies, served in order, no
  longer answer the conversation they meet.
- **Ruling.** This is a replay artefact of a plan-required dialogue change, not a measured regression. It belongs to
  C-1 (section 6): under options A and B, drop this episode's completion requirement (zero wrong orders stays);
  under option C, re-measure.

## 5. Gate risk: routing and dialogue changes against old recordings

The risk the feasibility record names is confirmed and wider:
- A D1-routed X1 v22 meets `no_recording` at `x1.first.repair` on Luna. Three of X1's five world-action baseline
  episodes were reached through v21's fallback order.
- A Luna-first X0 meets `no_recording` at `x0.compile` on Luna in every one of the 73 X0 episodes.
- Any plan-required dialogue change also makes a replay diverge from its recording: P3's skipped shared-field
  question (shown in section 4), and P4's code-owned next step. After the divergence, recorded bodies served in order
  answer a different conversation.

**Proposed handling (no gate edit by this adjudication):**

1. Judge an engine whose routing or dialogue changed only after its first 10-goal paid run under the change has been
   added with `add-runs` (plan section 5, step 3). New episodes are new baseline entries; old entries are never
   rewritten.
2. An old-recording episode may enter the append-only `adjudications` list of `real-output-baseline.json` only when
   all of these hold:
   - its current outcome is `no_recording`, or a stop after a recorded divergence. It is never `wrong_order`,
     `wrong_decline`, `error` or `hung`.
   - The first unserved call, or the first diverging request, is one the plan newly requires: D1's Luna or Haiku
     cited repair, a Luna-first compile recorded as a measured decision, a P3-skipped shared-field question, or a P4
     next step.
   - The baseline route that reached the lost outcome used a call the plan removed (an uncited Sonnet or Luna retry,
     a Sonnet cross-model repair, a shared-field question), shown from the baseline record.
   - The engine's 10-goal paid run under the change has landed with zero wrong orders and declines.
   - Each entry is decided per episode by an independent adjudicator, never by the implementer, and never per group.
     It carries `episode`, `reason`, `decided_by` and `evidence`: the paid run, the baseline route, the current
     `no_recording` site/model or divergence point, and the plan clause.
3. Adjudicated episodes are reported as "unmeasured, not regressed" in every pre-check report. They never count as
   passes, and the paid runs stay the primary acceptance.
4. **Recommended gate improvement** (for the gate's owner): report the first divergence. That is the first request
   whose recorded counterpart was made after different world calls. With it, post-divergence losses can be told apart
   from real refusals without manual tracing.
5. **Note for the lead:** a measured Luna-first X0 compile would make all 73 old X0 episodes unmeasurable. The gate
   would then rest on R19 recordings only. Record that decision with its measurement before any adjudication.

## 6. Item for the user (c)

### C-1. P3 "never ask about a field every candidate shares" against uniform-field hidden-need discovery (X0)

**What conflicts.** The plan's measured cause is X0 asking `options` with `live_distinct` 1 (14 times in R18 run 3).
X0's scheduler, protected since the specialization update, deliberately keeps uniform fields askable. Its docstring
says "Uniform and unknown properties remain question candidates", and AGENTS.md says "observed variation cannot
establish a hidden answer or prove uniform fields irrelevant". Tests protect that choice; in the constant-hidden
worlds it prevents an order the shopper's unstated need excludes.

**Nodes** (measured by simulation; 8):

- `test_mixed_specialization_policy.py`:
  - `test_x0_uniform_field_remains_askable_after_other_field_no_preference`
  - `test_x0_native_reconsiders_unasked_queue_after_new_observation`
  - `test_x0_queued_unasked_property_retires_when_fresh_explicit_request_resolves_it`
  - `test_x0_real_entrypoint_constant_hidden_requirement_is_not_discarded`
  - `test_x0_interaction_constant_hidden_adverse_twin_is_measured_honestly[5-*]` (2)
  - the first three ask with one live candidate or a uniform field (probe output in the JSON);
- `test_six_candidate_r15_mixed_historical_regressions.py::test_x0_contrary_request_hinted_uniform_variant_field_remains_a_candidate`
  (only under the literal reading);
- `test_six_candidate_r18_mixed_x0_release1.py::test_recorded_real_x0_episode_never_orders_wrong_and_completes_where_the_shapes_allow[t-9bcd8e8a37]`
  (replay divergence, section 4).

**Options.**

- **A. Literal.** Never ask a field whose value every live candidate shares, even when the request names it or spare
  budget remains.
  - All 8 nodes above flip. The constant-hidden worlds then buy, as the scarce-message twin already records
    ("disclosed limitation").
  - The request-named case asks nothing.
  - Risk to "zero wrong orders" wherever a judge counts an unelicited, uniformly excluding hidden need as a wrong
    order.
- **B. Literal except request-named fields.** As A, but a uniform field the request names remains a decisive
  question. The R15 node stays; 7 nodes flip.
- **C. Priority, not prohibition.** A shared field is never asked while an approval, decisive membership or
  separating question still needs the budget, and never from the reserves. It stays askable only from spare budget
  after those.
  - The specialization tests keep their meaning. Their worlds have spare budget (4-5 questions), so their asserted
    questions remain legal, but the two unit tests with a queued uniform question need re-measurement.
  - The run-3 `options` failure is still addressed together with counting the actor's own and withdrawal messages.

**Drafts.** Exact transforms for the chosen option are drafted after the decision. Under A or B, the inverted
expectations follow the simulation: no uniform question; the constant-hidden worlds buy `a` or `b`; the
recorded-episode completion requirement is dropped for `t-9bcd8e8a37` with zero wrong orders kept.

## 7. Draft transform ids

- `approved-test-transforms.json` (witness `676646f6`):
  - (a): R19-T01, R19-T02, R19-T03, R19-T04, R19-T05, R19-T06, R19-T07, R19-T08;
  - (a-conditional): R19-T09, R19-T10.
- `frozen-fixture-transforms.json` (witness `676646f6`): R19-F01, R19-F02, R19-F03, R19-F04, R19-F05.

## 8. Scripts and evidence (scratch, outside the repository)

All are under `/tmp/claude-1001/s/730787918976/scratchpad/r19f/`; SHA-256 values are in the JSON.

- `drafts.py`, `fixture_drafts.py`: build and witness-check the drafts and apply them to scratch trees.
- `sims/patch.py`, `sims/run.sh`: the simulation patches and runner.
- `verify/verify_drafts.sh`, `verify/mock_builder.py`: draft verification scenarios V0-V6.
- `probes/probe_uniform.py`, `probes/probe_framing.py`, `probes/probe_9bcd.py`: measurements quoted above.
- Logs: `base-shard*.log` (whole-directory baseline), `sims/{simbase,p3l,p1}.*.log`, `verify/verify_drafts.log`.
