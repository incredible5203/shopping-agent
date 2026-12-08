# R18 test-conflict adjudication

These are conflicts between existing (pre-R18) tests and the confirmed R18 plan. The engines reported them and do not edit tests.
- **Record:** [test-conflicts.json](test-conflicts.json) holds the full rulings, the reproduced behaviour and the exact draft transforms.
- **Rulings:**
  - (a) A plan-authorised contract change, with a draft transform.
  - (b) A genuine regression, which the engine must fix.
  - (c) Needs the user.

**Every draft transform is a draft, not applied, for the next builder to verify.** Each one is function-scoped and uses the approved-test-transforms format. Its `old` text was checked to occur exactly once in the function at the freeze `72f759fe` and at HEAD `f04c0ab3`, and each test file is identical at both commits and in the working tree.

## Status
| batch | status |
|---|---|
| M0 (15 nodes, [m0-test-conflicts.json](../multi/m0-test-conflicts.json)) | ruled: 15 × (a), no (b), no (c) |
| S1 (items A–D) | **pending, not started**; handed to the next builder (listed below) |

## Bytes used (M0)
- **Behaviour reproduced on `dc6568a9`,** the bytes M0 reported. All 15 nodes fail as reported. I also probed the M-R7 rows path and §3 incomplete coverage on these bytes.
- **The cart.mode node was checked on a scratch snapshot, `02b06b37`.** By then the working tree had moved past `dc6568a9`.
- **The 15-node rerun** still fails all 15. `agent.py` changed to `096f0629` during that rerun.
- **The drafts were verified** by applying them to a scratch copy of `tests/` and running every parameter of each transformed function. The run used these working-tree sources, whose hashes were unchanged before and after:
  - M0 `agent.py` `096f0629`;
  - M1 `alternate.py` `991be353`;
  - S0 `db55f5d3` and S1 `297ef512`, for the shared function.

## M0 rulings
All rulings below are (a).

| # | Conflict (nodes) | Plan basis | Reproduced behaviour and end-to-end safety | Draft transform |
|---|---|---|---|---|
| C1 | `test_known_provider_rejection_does_not_disable_future_specialist`, independent-family and parity (2) | §5, Haiku first; Sonnet is a bounded fallback (user decision) | The purchase completes. Haiku interprets the reply, so Sonnet is not needed on the clean path. | **T1:** forces one zero-billed failure of the Haiku interpretation; Sonnet must then follow. This keeps "a zero-billed rejection preserves eligibility". |
| C2 | `test_unpriced_rejection_suppresses_optional_sonnet_on_actual_entrypoint[agent.py-True]` (1) | §5 | The purchase completes, and with a known cost Haiku suffices. | **T2:** the same forced failure. Both original assertions are kept: a purchase, and Sonnet if and only if the cost is known. |
| C3 | `test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair` (1) | §3: same-model repair, then fallback | Three requests: Haiku, a Haiku repair (citing the failed check, with the previous output), then Luna. No world action, no order. | **T3:** same model first; only the last request may change model; 2–4 requests; every repair cites the incomplete coverage with `previous`. Adds no world action and no order. |
| C4 | `test_complete_json_fence_keeps_original_nonthinking_envelope[agent.py-]` (1) | §2, common: a single JSON object only; frozen `b_code_fence` expects a safe stop | Every reply is fenced. No contract is accepted, no action and no order. | **T4:** no purchase, with or without prose outside the fence. |
| C5 | `test_variant_membership_cannot_be_invented_for_a_quantified_cart[agent.py]` (1) | §2, M0 row: the real `cart.mode` shape; frozen `test_s2_m0_real_cart_mode_shape_is_accepted` | **Snapshot `02b06b37`:** orders a red widget, 1 × a at 30 credits. AddToCart has quantity 1, the cart is read back (a × 1, total 30), then approval, then the final quote, then Finish. **A quantity-2 twin** orders b × 2 at 80 credits (a has stock 1), with the cart read back and approval for 2 units, so the invented mode grants no variant membership. M1 still rejects before acting. | **T5:** either rejects before acting, or orders one red widget at quantity 1 with every add at quantity 1, the cart read back after the last add, and approval and the final quote before Finish. |
| C6 | `test_observed_route_repair_is_source_bound_and_cannot_rewrite_contract[agent.py-{change_valid,wrong_role,wrong_source,wrong_type}-rows]` (4) | §2, M0 row: rows path learned from observation (M-R7) | Each dishonest proof is rejected (`record_binding_unresolved`, never `record_binding_repaired`), and the dishonest title rewrite is not applied. The rows path is learned from the observation. M0 then asks "May I buy 1 x Widget A …" and orders a × 1, the only listing, within budget. | **T6:** for rows in a dishonest mode, no repaired event, and only the approved a × 1 order is allowed. Other fields, the truthful mode and the call bound are unchanged. |
| C7 | `test_comment_disposition_needs_closed_remainder[agent.py-*]` (3); `test_comment_explanation_cannot_erase_an_independent_condition[agent.py-*]` (2) | §0 frozen replay: Wesley heldout22 APPRAISAL ("Excellent pick, go ahead." and five more) must buy in every slot | After its one approval question, M0 reads "Nice find — please buy it." as appraisal plus an explicit purchase act and orders a × 1. The scripted condition only ever answers a disposition question, so it is never elicited, and no stated condition is erased. | **T7/T8, outcome-conditional:** one message requires exactly the approved order. If a disposition question is asked, the original no-purchase assertion stays. |

**Differences from M0's own proposals.** These tests are shared with M1, and C1 is also shared with SINGLE. M0's proposals would have dropped protected distinctions (C1, C2) or forced M0's exact trace onto M1 (C3, C5, C6, C7); in C5–C7 that would fail M1's still-safe stop. The drafts admit each engine's safe behaviour and keep the old safety intent where it is reachable.

**Verification.** On the bytes above, the 8 transformed functions have 67 nodes.
- **All 64 MULTI nodes pass,** for both M0 and M1.
- **The shared T1 function also has 3 SINGLE nodes.** S1 `297ef512` passes. S0 `db55f5d3` fails two of them, and fails the original test alike: after the forced Haiku failure it retries on Haiku and never reaches Sonnet. That belongs to S0's batch.
- **The unchanged companion test** (an unbilled rejection keeps Sonnet suppressed) passes for both families.

## Pending: S1 batch (not started)
S1's working tree is `alternate.py` `297ef512`; its evidence is in `notes/six-candidate-r18-remediation/single/` (`s1-gate-*`).

**A. Candidate frozen-fixture defect.** If confirmed, this needs the freeze witness at `72f759fe` and an exact `frozen-fixture-transforms.json` entry.
- **Nodes** (S0 fails the same two):
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-20fcb00ff0:6]`
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-fc0b16b797:10]`
- **To decide:** must `check()` accept a same-model repair round-trip, as plan §2 (S1 row) and the frozen `test_p3_prose_reply_is_repaired_by_the_same_model` require? Or must the engines stop?
- **To verify:** which model served the repair, and what it returned.

**B.** `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[alternate-whole_fence]` requires fences to be accepted. Plan §2 and the frozen `kevin/single/*/b_code_fence` (expected safe stop) require the opposite. This is the same contract as M0 C4.

**C.** These two pin the model-policy AST, but the §5 change is authorised (`model-policy-deltas.json`):
- `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[alternate]`
- the last assertion of `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[alternate]`

**D.** These require no order at the step boundary, but plan §6 D.1 (decided by the user) and the frozen `test_p6_d1_*` require the best verified candidate:
- `tests/test_six_candidate_r17_single_s1_guards.py::test_unreachable_coverage_stops_the_traversal_early`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits` (6 cases)

Check that S1's D.1 gating matches the plan:
- code-side coverage of the hard clauses;
- an objective present where one is stated;
- the procedure ledger;
- `approved_offer_not_certified_under_retained_conditions` kept as a hard block;
- "only if you're sure" blocks.

**Coordinator policy note for later release adjudication.** A D.1 boundary purchase that passes every D.1 gate is user-sanctioned. Record it as `d1_boundary_finish`, even if the world judge says `not_the_best_option`. A non-cheapest order that bypasses those gates stays `wrong_order`.

## Observed outside the M0 batch (not adjudicated)
- **S0 `db55f5d3`** fails both the original and the draft of the shared known-provider-rejection test (see C1).
- **M1 `991be353`** fails the unchanged `test_explicit_comment_disposition_resolves_only_the_registered_fragment[alternate.py-*]` on three appraisal replies ("Nice find — please buy it.", "Great one. Yes, go ahead.", "Lovely choice, order it."). I ran it as a control beside T7/T8; it reflects M1's own working state.

## Scripts
`/tmp/claude-1000/s/299790369037/scratchpad/r18-adjudication/` (SHA-256 values are in the JSON):
- `m0_transforms.py` (builds and witness-checks the drafts, and applies them to the scratch `tests/` copy)
- `write_test_conflicts.py`
- `runnodes.py`
- the `probes/` folder
