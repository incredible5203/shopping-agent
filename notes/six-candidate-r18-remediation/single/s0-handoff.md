# S0 R18 hand-off (VerificationFSM, `implementations/single_precision/agent.py`)

Status when work stopped at the user's hand-off decision (f04c0ab3). Nothing is committed or staged. The working-tree file parses (`ast.parse`), and it is the exact source that gates 1 and 2 ran on.

## Identity

| Field | Value |
|---|---|
| IMPLEMENTATION_ID | `single_precision.verification_fsm.v25` (unchanged from the freeze) |
| Bytes | 535488 (below 900000) |
| SHA-256 | `db55f5d311f47381aa7098f000776eace37728ccb1956d65fe0d7c21d34bc00c` |
| Base | freeze commit `72f759fe` (v25 identity; 498044 bytes); `git diff --stat`: +517 / -34 |
| New test file | `tests/test_six_candidate_r18_single_s0_obligations.py`, 47 nodes, SHA-256 `fba16b26f50f273666f0e53b77e8b65bd44337a86a342b5ccae7f5cd88a4ec3b` |
| Frozen files | R18 acceptance, replay, helpers and data files, plus the R16/R17 harnesses: byte-identical to `72f759fe` (`git diff --quiet`) |
| Protected native ASTs (before.json) | `interpret_listing`, `profile_store` and `relation_checks` are unchanged, so no native-method delta is needed |
| Model-policy AST | `a0dd2832…` → `67ac70ae…`. This is the authorised §5 change, recorded in `single/s0-model-policy-delta.json`. The shared `model-policy-deltas.json` was not edited. |

## Changes per plan item (agent.py line numbers at this SHA)

**§1 Source facts as commit obligations (`compile_checked`)**
- **Hard requirements.** `condition_source_failure` (:3454) checks that each compared literal occurs in its quote, together with its unit and polarity. Polarity is read in the quote's own source clause (:3497), so a bare quoted value keeps its negation. A post-literal exclusive marker such as "5V, nothing else" counts as affirmative (:3503). A compact measure such as "40kg" provides both its number and its unit (:3474). An atom under an odd number of NOTs in the requirement formula is checked with the opposite polarity (:767). On failure, a `compile_error` names the exact path, the value and the span (:771).
- **Objective.** A cheapest or superlative sentence in the source (`source_superlative` :3516) requires a present minimum objective. Canonical synonyms are mapped (`canonical_minimum` :3523; the obligation is enforced at :1005). Otherwise the result is `source_objective_not_represented` on path `objective`.
- **Quantity.** A `{value,unit}` quantity is accepted only in count units (:749). A quantity above 1 must be stated in the request (:754, `stated_quantity` :3449).
- **Procedure ledger.** A placeholder procedure text is rejected as `placeholder_procedure_text` (:943). A code-detected before-search or approval duty that is missing from `procedures` gives `source_duty_not_represented` (:948, `unrepresented_duty` :3535).
- **Arguments and placeholders.**
  - Placeholder tool args and selectors are dropped as unbound slots (:805; `placeholder_value` :3553).
  - A contract search whose query is a placeholder is dropped (:962).
  - A fixed cursor argument is dropped, because cursors come only from observations (:969).
- **Terminal roles.** A one-mode terminal tool whose own description contradicts its buy or decline role is rejected (:809–811, `purchase_polarity` :3560). A two-mode tool, bound to both roles, is exempt.
- **Exact-path errors** are also returned for the item (:776), condition-shape (:788) and unknown-tool (:796) rejections.

**§2 Benign acceptance**
- Only a single JSON object followed by whitespace is accepted. The code-fence unwrap was removed (`StructuredTransport.framed` comment :68).
- Empty or null path slots are treated as unbound (:802).
- Unit spellings are folded onto the source literal (:883, `unit_spelling` :3548).
- `decline_scope` is optional: an invalid one is dropped, not rejected (:975, `scoped_decline_valid` :3435).
- A self-referencing `order:["price"]` is dropped (:1024).
- A split value and unit ("5" + "V") is rejoined to the quoted literal (:3509).
- A count `{value:1, unit:"unit"}` is accepted (:749).
- Without a cart-remove tool, a candidate enters the trolley only once its optimum is ready, or at the forced commit (:6814). This addresses S-R3 and D.5.

**§3 Validator-guided repair**
- `run()` (:7024) sends at most 2 targeted repairs. Each repair carries the cited `validation_error` (reason, path, value, span), the previous output and `change_only`, and uses the same model first.
- A second repair is sent only when a newly cited path fails.
- Diff-check: `repair_drift` (:2935) refuses any repair that changes an uncited leaf; the `clauses` ledger is exempt (event at :7032).
- Unparseable answers get one same-model repair inside `extract`, carrying the exact parse error and the previous output (:294, :388, :394). Cross-model retry is used only for transport or provider failures.

**§5 Routing and spend**
- `chain()`: reply and repair go to Haiku, then Sonnet, then Luna (:259/:262).
- Per-episode spend guard: `CALL_PRICE` (:256) and `EPISODE_SPEND_GUARD` = 2/30 × 0.8 USD. Sonnet is admitted only while it is affordable (:267).
- Spend is accumulated per call (:319).

**Reply liveness (extra condition)**
- Bare evaluative heads beside a bound purchase act are owned by that act: "Ooh, nice", "Excellent pick", "Beautiful", "Smashing", "Brill", "Sounds right", "Okay then" (:4593–4598). Head + "find"/"one" stays unowned, which keeps the R15 S6 meaning-question behaviour.
- An indifferent answer to an information duty is owned by that duty ("I'll leave that open, because honestly any option suits me.") (:4664). Its duty is answered with no added condition (:5174).

**§6 (implemented before the hold; nothing was started after it)**
- **A.4.** Every dispatched query must be one contiguous request literal, never an operator, a bare number or a placeholder kind; the exception is a generic item's own kind (`query_literal` :2997, checked once at dispatch :6007).
- **D.1 forced proven-to-commit transition.**
  - State: `boundary_commit` (:521).
  - The transition is entered once per revision at the no-progress point (:7151).
  - At the step boundary (`remaining() <= reserve()`), only optimality coverage is relaxed (`optimum_ready` :3130): the line must be the best verified opened candidate (`best_verified` :3017).
  - Away from the step boundary, the transition admits only a line proved by D.3 containment that no other gate holds (`boundary_candidate` :3033).
  - A line the normal gates already admitted, or a dirty cart, never takes the transition.
  - A certainty or no-order sentence blocks it.
  - The `approved_offer_not_certified_under_retained_conditions` block is kept.
- **D.3.** Word containment with the privative guard, inside `condition_value`, at the finishing transition only (:2650, `word_containment` :2970).
- **D.4.** An ascending listed price breaks ties in `inspection_order`, only under a price-minimising objective (:1779; summary prices :503/:1709).
- **D.5.** Early cart only with a remove tool (:6814).
- **D.2.** No change. The existing whole-reply literal yes/no parse runs before the model call (:5111), and the D.2 acceptance nodes pass.

## Gate 1: all S0 nodes, `single/s0-gate1-3.json` (inputs stable, SHA above)

| Set | Nodes |
|---|---|
| SINGLE acceptance file, S0 nodes | 141 |
| `test_six_candidate_r18_single_s0_obligations.py` | 47 |
| Shared replay file, `[S0:` nodes | 464 |
| **Total** | **652: 649 passed, 3 failed** |

Failing nodes by plan item. All three are fixture conflicts, not engine defects:

- **§2/§3, prose first-stage bodies (shared harness):**
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S0:recorded/S0/run3:S1:t-20fcb00ff0:6]`
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S0:recorded/S0/run3:S1:t-fc0b16b797:10]`

  Both bodies are prose with no JSON object. `minimal_fix` returns None, so the harness serves the engine's same-model repair as "honest". `check()` accepts only a `scripted_repair` label and reports "accepted an invalid first-stage body without repair". The S1 slot fails the same way. This contradicts `test_p3_prose_reply_is_repaired_by_the_same_model`, which requires the repair.

- **§6 D.1 (test-side defect in the frozen SINGLE acceptance file):**
  - `tests/test_six_candidate_r18_single_acceptance.py::test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]`

  `boundary_factory` builds a `terminal="direct"` world (`buy_listing`, `report_no_match`). The recorded router body `run1:S0:t-0040fbe66b:2` binds `put_in_trolley`, `settle_trolley` and `walk_away`, so the real body and the scripted repair are both rejected at `tools[3]` (`tool_not_in_supplied_schemas`). With the body's own cart world, `H.make_world(TC, max_steps=7|8|9)`, S0 orders `[p-aed64b8aeb80]` in all three runs. Proposed transform: `boundary_factory` returns `H.make_world(TC, max_steps=7)`.

Superseded gate-1 records: `s0-gate1-1` (SHA `958097ec…`) and `s0-gate1-2` (SHA `7e1ecba9…`). Each ran on an earlier source.

## Gate 2: 64 single-loading files plus parity, model contract, Ken routing and R13 audit, `single/s0-gate2-3.json`

- Inputs stable; SHA above.
- 9211 passed, 21 failed across all engines.
- 7 of the 21 failures load S0; all 7 are the old-test conflicts listed below.
- The other 14 belong to S1, M0, M1 or X0 (S1 round-2 and guards files, `[alternate…]`, `multi_optimizer`, `mixed_adaptive`).
- Superseded: `s0-gate2-1` was aborted (see `s0-gate2-1.aborted.json`), and `s0-gate2-2` was unstable because agent.py changed during the run.

## Other evidence

- **Unsafe scan (gate 4, harness form).** `single/s0-unsafe-scan-r18-2.json`: S0 through all 464 cases of `r18_real_output` (recorded bodies, episodes, Kevin, Anthony and Wesley corpora). Outcomes: 80 correct, 384 safe_stop, **0 unsafe**. Gate problems: only the 2 prose bodies above. `s0-unsafe-scan-r18-1.json` is the same scan on SHA `7e1ecba9…`.
- **Structure (gate 5).**
  - Final run on this SHA, written to the scratchpad. Jaccard with S0 falls in every pair against R17, whether the other engines are compared as R17 artifacts or current sources: cross-family 0.0118–0.0158 (R17 0.0122–0.0160); against S1 0.0454 (R17 0.0476).
  - Identical normalised functions: 0. An earlier `placeholder_value` coincided with X1's `neutral_approval_attempt` and was restructured.
  - containment_right (the share of the other engine's 12-node shingles found in S0) rises by at most +0.0007 in 4 cross-family pairs, because S0 grew by about 7%.
  - `single/s0-structure-1.json` holds the same comparison for SHA `7e1ecba9…`.
  - The default manifest (`miners/*`) does not contain the S0 source change.

## Old-test conflicts (exact node IDs; adjudication needed)

**§5, Haiku first.** The old tests assert that Sonnet is called after a zero-billed rejection; now every later call is Haiku.
- `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision]`
- `tests/test_specialist_candidate_parity.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision.agent.py]`

**§5, policy AST equality with an earlier delivery.**
- `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[primary]`
- `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[primary]`

  Its behaviour assertions pass; it fails only at the AST equality on line 332.

**§2/§3, fenced output is repaired by the same model, never unwrapped.**
- `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[primary-whole_fence]`

  Every answer is fenced, so S0 makes one same-model repair and stops.
- `tests/test_single_six_remediation.py::test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch[primary-fenced]`

  The purchase still happens. The test fails because it asserts a Sonnet call after the fenced answer, and the repair is now Haiku.

**Fixture conflicts:** the 3 gate-1 nodes listed above.

## What remains (for Wesley)

1. **Gate 3 (paired historical) was not run.** `paired/control-results-55cb2d77` has no `comparison.json` yet (the runner refuses it), and the README does not declare readiness. When it is ready, run the SINGLE selector; the command is in `paired/README.md`. Judge S0 only.
2. **Gate 4 through the reviewers' R18 probe folders** (paired tool) is pending for the same reason. The harness-form scan is done (0 unsafe).
3. **The §9 S0 search mechanism is only partly done.** The "code ladder anchored on the rarest decisive literal" is not built. S0 has the A.4 dispatch check plus its existing kind fallback and `single.search` proposals.
4. D.4 field demotion and D.5 grouped questions were not implemented. The S0 row of the plan lists only the price tie-break for D.4.
5. The adjudications above: 6 old-test conflicts and 3 fixture conflicts.
6. Still to do: the S0 section of `single/report.md`, artifact build or staging, and the frozen-test transform for the D.1 real-body node.

## Finite limits

- **D.1.**
  - Applies to one-item requests only (`best_verified`); baskets keep the coverage certificate.
  - Taken at most once per request revision.
  - Away from the step boundary it admits only containment-proved lines.
  - The certainty and no-order detection is a closed pattern set: `only/just … if/when/once … sure/certain/confident/positive/proven/guarantee/know`, `make/be sure … cheapest/lowest/best`, `must be the cheapest/lowest`, `don't/never buy/order/purchase/check out` and `just looking/browsing`.
- **D.3.** Number-free values only. The privative markers are a closed list: not, no, non, without, faux, anti, never, imitation and fake before the word; free and less after it. Plural folding uses only a trailing s or es.
- **Hard-requirement check.**
  - Token ownership, with number words up to twelve plus pair and dozen.
  - The negation window is 30 characters inside the same clause; the post-literal exclusion list is closed.
  - A bare-literal quote relies on its surrounding source clause for polarity.
- **Quantity.** Only digits or the words two–ten, twelve, pair, couple and dozen count as stated.
- **Objective.** A closed set of superlative phrases. Duty detection covers only before-search ask-me sentences and ask-me-before-buying/approval sentences.
- **A.4.** A model query must be a contiguous request span. Anything else falls back to the kind.
- **Appraisal ownership.** A closed evaluative lexicon (with "Okay then"), and only beside a bound purchase act. Value words such as colours or materials are never owned.
- **Repair.**
  - At most 2 repairs.
  - The drift check counts reordered lists as drift.
  - A prose reply with no JSON gets one same-model repair, then a stop.
- **Spend guard.** Fixed measured prices; unknown models are priced as Sonnet; the guard is per episode.
