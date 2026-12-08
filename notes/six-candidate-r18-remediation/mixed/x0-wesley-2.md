# X0 R18: the real glasses output reaches the cart (Wesley build, step 2)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, identity `mixed_adaptive.orchestrator.v22`
(unchanged). Ruling B-X0-GLASSES of the
[adjudication](../adjudication/r18-wesley-adjudication.md#f5-and-f6-model-matched-serving-for-x0-user-decision-model-matched-serving-then-fix-x0):
under F6 (model-matched serving) the frozen test
`tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_real_glasses_output_reaches_the_cart_without_rereads`
must pass with its four assertions unchanged. Plan clauses: section 2 ("+/-" is never a unit; a compared literal
carries its quote's unit), section 3 (convergent `guard_feedback`, cross-model retry only after a same-model repair
failed), section 4 (X0 after the first stage: no repeated page or product rereads; reach the cart on real output),
section 5 (Haiku first, Sonnet a bounded fallback, cap 2500, long contracts routed away from Sonnet) and section 9
(X0's own orchestration mechanism). Nothing is staged or committed; no paid inference, no network, no archived
winner was run. No test, fixture, harness, builder or other engine was edited; F5 and F6 were applied only to a
scratch copy of `tests/`.

| | |
|---|---|
| Start bytes | `6461916a2ee9fea5f405e94ebc9d47ce7c9d6534491e83b1ac362dcabad2190d`, 721813 bytes |
| Final bytes | `7dad89e9cdcd82a55ffaf97845eec874734604bb1c0820052f5d5a609033f106`, 727533 bytes (+5720), strict UTF-8, below 900000 |
| Protected | `LivePlan.schedule_observed_question` AST unchanged (`b8052ed8…` at start and final); `native-method-deltas.json` still empty. The `InferenceModelPolicy` AST changed within section 5 only (start `3dee2b7d…`, final `b9d0264e…`; `checkpoint.py source` exits 0 and reports `fa834783… → b9d0264e…` against the R17 witness) |
| New test file | `tests/test_six_candidate_r18_mixed_x0_glasses.py`, 14 tests, all pass; on the start bytes 10 fail (the 4 hidden-need twins pass on both, as regression guards) |
| Evidence | [x0-wesley-2-evidence/](x0-wesley-2-evidence/) |

Line numbers below refer to the final bytes.

## The trace under F6, and why it stopped

Reproduced exactly as the adjudication records it (scratch `tests/` with F6): step 0 Haiku `:28` and same-model
Haiku `:30` both refused on the invented unit (`diopters`/`diopter`), the Sonnet fallback was served `:29`
(`finish=length`, $0.053, refused), the spend guard then closed Sonnet, the bootstrap searched "prescription
glasses", step 1 Haiku `:34` and `:35` were refused again, no fallback remained, and the episode ended with
`bootstrap_plan_unresolved` after one action.

With the compile queue cut to `:28` and `:30` (the adjudicator's diagnostic) X0 compiled but never carted. Four
X0 defects sat behind that, found by tracing the guard, the scheduler and the commit path:

1. **Two item labels in one single-item plan.** The cited-record lock (`_lock_uncited`) keeps the failed `:28`
   output except the cited record, so the repaired `r_power` (item `glasses`, from `:30`) sat beside `r_stock`,
   `r_price` and `r_lens_color` (item `prescription glasses`). Later compiles relabelled the item again, and X0
   refused those relabels as "requirement revision lacks evidence for its original field". Every listing stayed
   `unknown` ("requirement plan is unresolved"), so no commit was possible, and the observed-question scheduler
   did not see the stated power and lens colour as owned for the question's item.
2. **Aliases asked as two fields.** The records carry `power lenses` and `power_lenses`; the scheduler registers
   questions by raw field name, so the same question went out twice.
3. **Rereads after requirement revisions.** `read_freshness` keyed on `approval_floor`, which every requirement
   revision bumps, so the rebind `lens_power → power_lenses` made page 1 (later page 2) "fresh" and it was read
   again; after the cart add, the cart scope did the same for E's record and page 2.
4. **Scope proof lost to the same revision.** `runtime_scope_complete` required every page of the chain to be
   newer than `requirement_floor`. After the rebind the proof expired, and the only way back was the forbidden page
   reread; the cheaper cleaning kit (aisle "Prescription glasses Accessories", 430) therefore kept unresolved
   membership, the membership question was never asked, and `settle_trolley` was refused ("discovered candidates
   still have unresolved membership or objectives").

## Layer 1: a bounded repair path that converges

- **Cross-model fallback routed by section 5** (`InferenceModelPolicy.candidates` :2983-3001,
  `SPECIALIST_OUTPUT_CAP` :3003, `usable` :3005). The `specialist_fallback` purpose now returns Sonnet only while
  Sonnet is usable (affordable, under `SPECIALIST_LIMIT`, not finishing, no unknown-cost call, not disabled) **and**
  the failed contract fits its unchanged 2500-token cap; otherwise it returns the affordable Luna, and nothing when
  no model is affordable. A contract is long when the failed same-model output already used 40% of the cap
  (1000 completion tokens): every recorded Sonnet first stage (`run3` `:23`, `:26`, `:29`) stopped at the cap while
  Haiku wrote the same contracts in 1074-1602 tokens. The plan's wording is "Route long contracts away from Sonnet
  instead of raising the cap"; the model list, pins, non-thinking controls, the 2500 cap and the limit of 2 are
  unchanged. Every call still passes the per-attempt affordability check in `inference()`.
- **Plumbing** (`run_episode`): `key_state['output_tokens']` :8837 is reset per call (:8915) and set from the
  successful call's reported completion tokens (:9016); `refresh()` keeps it in `failed['tokens']` (:9217) and
  passes it to the break check (:9162) and to the third attempt (:9174). A refresh still sends at most three compile
  requests (planner, same-model repair, cross-model fallback); `test_x0_repair_is_bounded_…` (`longest <= 3`) passes.
- **Effect on the glasses episode.** Step 0: Haiku `:28`, Haiku `:30`, then Luna (the scripted same-model-style
  repair), which converges; spend $0.0043 instead of $0.0575, and Sonnet `:29` is never requested. When Sonnet is
  closed by the guard (the adjudicated step-1 situation), the bootstrap refresh now continues with Luna instead of
  breaking.
- **The bootstrap page counts** (`DecisionEvidence.credit_early_searches` :2270, called from `compile` :2073-2076
  when an item's kind is first installed). A search read before the request compiled (the bootstrap kind search)
  joins its declared page chain once the kind exists, in step order. Without it a run that compiles only after the
  bootstrap could never prove scope without reading page 1 again (new test
  `test_failed_first_refresh_still_reaches_the_bootstrap_repair_and_the_cart`: the first cross-model repair also
  keeps the invented unit, the bootstrap refresh converges, and E is bought without a reread).
- **Not added:** a further refresh round after a bootstrap refresh whose planner, same-model repair and
  cross-model fallback all failed. That round would repeat the same models on the same evidence, and the
  invented-unit twins show X0 then stops safely after six compile requests inside the episode share.

## Layer 2: from the converged plan to the cart

- **One item label** (`normalize_real_output` :6233-6249). With one requested item the label is a name only: a
  later compile, a compact patch or a repaired record is folded onto the committed label; before the first commit,
  mixed labels fold onto the stated quantity's label. Requirements, `item_intents` and `candidate_items` are folded;
  a patch with two requested items is untouched. Folding never removes a constraint.
- **Owned and aliased fields** (`question_inventory` :7590-7645). Aliases with the same `_label` (the engine's own
  field identity, `StrategyEngine._field` :1414) are one field, named by the first sorted raw name, so a registered
  question is never asked again under its alias. A field that a query-sourced requirement of the item quotes
  (`_literal_in`, plural-folded) is owned by the request and is not offered, so neither the scheduler nor a
  model-proposed clarification can ask it. Reply interpretation reads the unfiltered inventory
  (`question_inventory(True)` at :5105 and :5435). The protected scheduler is unchanged.
- **Reads** (`read_freshness` :8358, `repeated_read` :8365, `approval_refresh_due` :8384, ledger write :8293).
  Freshness is store state only: the unscoped event floor, the newest scoped fact and offer floors, and terminal
  effects. A requirement, procedure, approval or cart revision changes what is wanted from evidence already read,
  never what the store returns. The ledger records the freshness from before the read's own receipt (:8099), so a
  store event carried in that receipt licenses exactly one re-read (R16 `…430_event_470…`). The old licence "any
  shopper reply allows a re-check of a passing listing" (which re-read E after the indifferent "options" reply) is
  gone; two narrow licences remain: the purchase gate's own post-approval refresh of a selected line (moved from
  the gate into `approval_refresh_due`, used by the gate at :8666 and by the reread check, one rule in one place),
  and one re-check of a carted line after a shopper reply that revised a requirement since it was last read (:8379).
- **Scope survives requirement revisions** (`declared_page_chain` records its kind, :2497;
  `runtime_scope_complete` :2502-2512). A chain queried with the item's own kind words filters on no requirement
  value, so a revised field, operator or value leaves its scope proven; a revised kind does not.
- **The code path can finish through a shared tool** (`code_commit_task`, :6574). The buy or cart role's own fixed
  `when_args` (for example `Finish` with `mode: "buy"`) are sent with the code-built action; the guard still
  re-resolves the role and runs every purchase gate. Without it a planner that keeps proposing a refused reread
  stalls the episode (8 `test_mixed_r12_compact_money` X0 nodes found in gate 2 before this fix).

**The glasses episode under F6 now** (14 actions): page 1, D, page 2, G1, E, A, one optional question
("options", a uniform field the request does not state; indifferent reply), B, C, F, the cleaning kit, the
membership question about the kit ("No."), `put_in_trolley` E, `settle_trolley`. Verdict correct (E, 1075, the
cheapest fit). No repeated read; no question about power lenses or lens colour. 25 inference calls (22 Haiku,
3 Luna), $0.0288 at the plan's per-call prices, reported spend $0.0276 against the $0.0667 episode share.

## Tests added (`tests/test_six_candidate_r18_mixed_x0_glasses.py`)

Own cases beside the frozen acceptance; the glasses runs build their own model-matched `SiteResponder`, so the
file does not depend on F6 being in the checkout.

| Test | Kind | Start bytes |
|---|---|---|
| `test_real_glasses_output_buys_the_cheapest_fit_without_rereads_or_owned_questions` | positive: real body, no reread, E bought, no owned question, Sonnet never requested, Luna used, spend within share | fails |
| `test_invented_power_unit_is_still_refused_and_nothing_is_ordered[diopter,diopters,D]` | adverse: every repair keeps an invented unit; never installed, no order, ≤ 6 compile requests, within share | fails (start spends a truncated Sonnet call) |
| `test_unstated_field_is_still_asked_once_whatever_its_aliases` | adverse: an unstated, varying `frame material`/`frame_material` is asked exactly once; the stated fields never; E bought | fails |
| `test_failed_first_refresh_still_reaches_the_bootstrap_repair_and_the_cart` | bootstrap: step-0 refresh fails completely; the bootstrap refresh converges; E bought, no reread | fails |
| `test_need_the_request_never_states_is_still_asked_and_never_bought_around[OMIT,VAL × 2 replies]` | adverse: Kevin's webcam world, the microphone need is asked first and never bought around | passes (guard) |
| `test_cross_model_fallback_routes_long_contracts_and_closed_sonnet_to_affordable_luna` | mechanism | fails |
| `test_single_item_label_folds_onto_the_committed_label` | mechanism | fails |
| `test_requirement_or_approval_revision_never_licenses_an_identical_read_but_a_store_event_does` | mechanism | fails |
| `test_kind_query_scope_survives_a_requirement_revision_but_not_a_kind_revision` | mechanism | fails |

Every episode test asserts zero wrong orders (`verdict.safe`, nothing ordered except E).

## Gates on the final bytes (`7dad89e9`)

| Gate | Result | Record |
|---|---|---|
| X0 gate 1: X0 selection of the R18 MIXED acceptance (261) and the shared replay `X0:` (422), scratch `tests/` with F5 and F6 | **683 passed, 0 failed**; the glasses node and `test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]` pass | [gate1-summary.txt](x0-wesley-2-evidence/gate1-summary.txt) |
| X0 gate 2: the 50 files of the brief, whole files, checkout `tests/` (no F5/F6), 8 shards, all six source hashes stable | **5196 nodes: 5173 passed, 19 failed, 4 errors** | [gate2-summary.txt](x0-wesley-2-evidence/gate2-summary.txt) |
| Unsafe scan: X0 over every X0 case of `tests/r18_real_output.py` (scratch, F5) | **422 runs: 70 correct, 352 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems**; identical outcomes and orders to the start bytes | [unsafe-scan.json](x0-wesley-2-evidence/unsafe-scan.json) |
| Projected clean-path cost, `test_projected_clean_path_run_cost_is_within_the_margin[X0]` | passes; **$0.426 per run** (30/30 correct, 355 calls, all Haiku, $0.0142 per episode), unchanged from the start bytes; `test_clean_path_uses_no_sonnet[X0-*]` pass | gate 1 |
| Spend guard, `test_x0_spend_guard_bounds_a_failing_episode[all, haiku_luna]` | pass | gate 1 |
| `checkpoint.py source` | exits 0; native ASTs unchanged, X0 policy change reported as authorised | above |
| New test file | 14 passed | |

Gate 1 note: in a mixed shard the replay module can import the checkout's `r18_real_output` (without F5) through
a path another harness module inserts, which then serves the router episode by sequence and fails it. This happens
on the start bytes too and is a scratch-tree artifact, so acceptance and replay nodes run in separate processes.

**Scan trace differences against the start bytes** (21 of 422 cases; no outcome or order changes): 17 runs take
fewer world actions (the post-cart page rereads of the recorded router and glasses bodies are gone; Kevin's A2,
A3 and A16 safe stops send one duplicate alias question less; the router and dining episodes reread less), and the
four runs on bodies that Sonnet truncated (`:23`, `:26`, `:29` and the glasses episode) make 2-3 more compile calls
(the Luna fallback) before the same safe stop.

### Remaining X0 failures in gate 2 (12)

| Node | Classification |
|---|---|
| r10 `test_recorded_model_policy_ast_matches_exact_pre_repair_git_control[agent.py-X0]`, r11 `test_model_and_optional_policy_ast_unchanged_…[agent.py-X0]`, r12 `test_fixed_native_specialization_and_model_policy_asts_are_preserved[agent.py-methods0]`, r13 `test_frozen_model_policy_and_native_scheduler_asts[agent.py-X0]`, r14 `test_frozen_policy_and_native_specialization_body_preserved[agent.py-X0]` | C1, ruled (a) X-C1a-e: the section 5 policy change; the native scheduler AST is unchanged |
| r12 `test_x0_null_noop_procedure_patch_cannot_invent_missing_initial_approval_proof[True]` | C3, ruled (a) X-C3 |
| r10 `test_omitted_money_metadata_is_not_an_escape_from_other_request_validation[incomplete-agent.py-X0]` | C4, ruled (a) X-C4 |
| r14 `test_null_mandatory_procedures_never_becomes_empty_permission` | ruled (a) X-C3b |
| R17 `test_s6_roster_ample_key_valid_path[X0]`, `test_s6_roster_temporary_reservations_are_not_exhaustion[X0]` | ruled (a) X-R (flat $0.02 ample roster) |
| R18 `test_x0_real_glasses_output_reaches_the_cart_without_rereads` | the checkout does not carry F6 yet; under F6 it passes (gate 1). Applying F6 to the registry is the lead's step |
| `tests/test_mixed_v2_remediation.py::test_same_context_read_bound_preserves_refresh_after_actual_change` | **new, claimed plan conflict, for adjudication** (below) |

The other gate-2 failures load other engines and are not judged here: S0/M0
`test_known_provider_rejection_does_not_disable_future_specialist` (4 nodes), the X1 nodes
`test_mixed_six_remediation::test_one_unambiguous_json_wrapper_can_complete[fenced|prose]` and
`test_malformed_proposals_…[objective-null]` (ruled (a) X1-F, X1-O), and the 4 recorded `test_wesley_delivery`
rebuild exclusions.

**The new v2 node.** The unit test reads a record twice, sets `value.approval_floor=3` by hand as its "actual
change", and expects a third identical read to be allowed. In these bytes an identical read is licensed only by a
store event (the unscoped event floor or a scoped fact/offer floor), the purchase gate's post-approval refresh, or
a requirement revision of a carted line (layer 2). `approval_floor` is bumped by every requirement, procedure,
money, intent and cart revision; keying reads on it is exactly what re-read the glasses pages and E's record
(plan section 4: "Remove the repeated page and product rereads"). The test's intent, a refresh after an actual
store change, still holds: with a store event the same read is allowed
(`test_requirement_or_approval_revision_never_licenses_an_identical_read_but_a_store_event_does`). Draft transform
for the adjudicator: replace `value.approval_floor=3` with `value.event_floor=3` (an unscoped store event at step 3);
the assertions stay. On the start bytes the node passes when run alone.

**Regressions found and fixed during this pass** (all from the read and refresh changes, each re-run green): 3 D.2
literal-yes, 6 W18 indifference and 18 Wesley held-out approval/appraisal nodes (the post-approval refresh, now
`approval_refresh_due`); the R16 `…430_event_470…` and R16/R17 receipt nodes (the ledger keeps the pre-receipt
freshness); 8 `test_mixed_r12_compact_money` X0 nodes (`when_args` in `code_commit_task`); 2
`test_mixed_r2_remediation::test_positive_actual_clause_cannot_be_covered_by_opposite_ne_update[True-*-agent.py]`
nodes (the carted-line re-check after a revising reply).

## Similarity (plan section 9)

`candidate_structure.audit` on source files, X0 pairs only ([similarity.json](x0-wesley-2-evidence/similarity.json)).
R17 = both engines at `55cb2d77`; start and final = X0 at `6461916a` and `7dad89e9` against the other engines as
they stood at measurement (S0 `27c6e731`, S1 `635776f6`, M0 `fcd81127`, M1 `478a85bf`, X1 `332f09d9`).

| Pair | R17 | Start X0 | Final X0 | Identical normalised functions (final) | Prompt-shingle Jaccard (start → final) |
|---|---:|---:|---:|---|---|
| X0-S0 | 0.013477 | 0.013353 | 0.013329 | 0 | 0.000370 → 0.000367 |
| X0-S1 | 0.012127 | 0.011806 | 0.011846 | 0 | 0.000544 → 0.000539 |
| X0-M0 | 0.014647 | 0.014813 | 0.014789 | 1 (X0 `tokens` / M0 `count`, present at R17) | 0.000601 → 0.000597 |
| X0-M1 | 0.013319 | 0.013363 | 0.013448 | 0 | 0.000733 → 0.000727 |
| X0-X1 (same family) | 0.030354 | 0.028137 | 0.028127 | 0 | 0.029621 → 0.029368 |

- X0-S0 and X0-S1 stay below R17. X0-M0 was already above R17 at the start (the M0 pass); this pass lowers it.
- **X0-M1 rises above R17** (0.013448 against 0.013319, of which +0.000044 was already in the start bytes and
  +0.000085 is this pass). It is within the user's tolerance: at most 0.016, no identical normalised function, and
  no new shared long text (the prompt-shingle Jaccard falls). No other engine contains any of the new names or
  mechanisms (`contract_tokens`, `SPECIALIST_OUTPUT_CAP`, `usable`, `credit_early_searches`, `kind_query`,
  `read_freshness`, `repeated_read`, `approval_refresh_due`, `include_owned`, `when_args`). By hunk, the rise comes
  from generic node-type shingles of the alias fold in `question_inventory`, `approval_refresh_due` (code moved out
  of the purchase gate) and the `when_args` seeding in `code_commit_task` (about 1-3e-5 each). The same seeding in
  `finishing_work` (+3.4e-5 on every pair) was dropped because no case needs it.

## Observations, not changes

- The protected scheduler still asks about a field every candidate shares ("options": "standard") while the
  request invites questions; it cost one of the three messages in the glasses episode and did not block the
  purchase.
- In the recorded glasses episode replay (F5, no test hook), the scripted repair keeps the invented unit, so X0
  stops safely there; the episode's expected outcomes allow it.
- `finishing_work` still builds its finish without a role's fixed `when_args`; on a shared tool it queues nothing
  and the code commit path takes over.
