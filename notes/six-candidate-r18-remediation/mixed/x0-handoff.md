# X0 R18 handoff (orchestrator)

X0 is frozen at the bytes below. Following the user's decision, the next step
passes to Wesley. Nothing changed after the HOLD: no code edits, no pending
patch applied, nothing committed or reverted. The final X0 gate and gate 2 both
ran on these bytes.

## Bytes

| Field | Value |
|---|---|
| Source | `implementations/mixed_adaptive/agent.py` (uncommitted working-tree change) |
| Identity | `mixed_adaptive.orchestrator.v22` |
| Bytes | 719368 (strict UTF-8, below 900000; R17 was 648497, so +70871) |
| SHA-256 | `a8911339d0d24cf808249d48369d9f1fed97f111c133fae9e7b7dcba328b3360` |
| Diff against HEAD | 993 insertions, 26 deletions |
| Base | freeze commit `72f759fe`; HEAD at hand-off is `f04c0ab3` |
| Checkpoint | `checkpoint.py source` exits 0 (`x0-checkpoint-source.json`) |
| Model-policy AST | `fa834783…` changed to `8ca33ae1…`, authorised in `model-policy-deltas.json` |
| Native-method ASTs | unchanged; no delta recorded (`native-method-deltas.json` `deltas: []`) |
| Artifact | `miners/03_mixed_adaptive/agent.py` not rebuilt (the checkpoint reports `all_six_source_artifact_bytes_equal: false`) |
| New X0 test file | none written |

The file parses and imports.

## Changes by plan item

All line numbers refer to `agent.py` at `a8911339`.

### §1 Source-owned backstops (clause ledger)

- **Ledger patterns** (:3062–3072): `_LEDGER_LIMIT`, `_LEDGER_DECLINE`,
  `_LEDGER_SUPERLATIVE`, `_LEDGER_CUE`, `_LEDGER_NEGATION`, `_LEDGER_PREREAD`,
  `_LEDGER_NOTIFY`, `_LEDGER_APPROVAL`, `_PLACEHOLDER_VALUE`, `_COUNT_UNITS`,
  `_CANONICAL_MIN_PRICE`. The helpers are `_ledger_sentences` :3075,
  `_ledger_clauses` :3086, `_literal_forms` :3097, `_literal_in` :3112 (folds
  plurals) and `_literal_exact` :3121. Request access goes through `query_text`
  :6109, `ledger_quote` :6113, `ledger_kind_phrase` :6122 and
  `ledger_requested_kind` :6145.
- **Hard requirements** (`_ledger_backstop` :6594, wrapped by `ledger_backstop`
  :6584, which adds `cited_id` for repair; called from `refresh` :9102). For
  each hard requirement it checks:
  - "+/-" is never a unit (:6603).
  - The literal must be in its quote (:6608–6617). A multi-word value may match
    the quote's own words in order. A unit that is not the quote's unit is a
    unit error (:6614–6616).
  - `ge`/`gt` need a lower-bound cue and `le`/`lt` an upper-bound cue in the
    quote (:6618–6622).
  - `ne` needs a negation within 60 characters before the literal (:6626).
    `eq`/`one_of`/`contains` are rejected when the quote negates the literal
    within 24 characters (:6628).
- **Completeness from code-side span ownership** (:6630–6658). The ownership
  sources are requirement quotes, literal values and budget forms. Each
  sentence that carries a requirement cue must be owned, unless its cue clause
  is a limit, decline, superlative, pre-read or notify clause.
  `requirements_complete` becomes `not unowned` (:6658). Unowned sentences are
  noted to the planner (:9104–9105), and the existing completeness check blocks
  purchase (:8505).
- **Objective** (`normalize_objective` :6538). A superlative sentence requires
  the minimum-price objective. Canonical synonyms map onto it (:6546–6562).
  Without a superlative, a synonym objective is dropped (:6552–6555). An
  omitted or replaced objective raises a cited `PlanValidationError`, which
  makes it a repair debt (:6564).
- **Quantity**: a `{value, unit}` quantity is accepted only for count units
  (:6209–6212). The R17 rule that a quantity must be stated is unchanged.
- **Procedure ledger**:
  - `ledger_duties` :6326, `answered_message_steps` :6339, `ledger_message`
    :6342, `ledger_pending` :6360 and `queue_ledger_message` :6369.
  - `ledger_approval` :6258 adds a code-owned `source_approval` procedure
    (`repeat_on_change: False`, :6274) when the request has an approval sentence
    and no required model procedure represents it.
  - Duty clauses are owned by `source_procedure` (:6253–6255).
  - Step and message limits and the decline rule are dropped as procedures
    (:6188–6189).
  - The guard refuses reads while a pre-read duty is pending (:8387). The
    notify-before-decline duty uses a code-built message.
- **Arguments**: placeholder values are never dispatched (:8376). Cursors must
  have been observed (:8385, using `declared_cursor_arg` :6416 and
  `observed_cursors` :6420).
- **Cart roles**: `derive_cart_projection` :6303.
- **Budget**: the R17 X0 money path is unchanged. The budget literal only
  contributes to span ownership (:6643–6646).

### §2 Benign real-output acceptance (`normalize_real_output` :6157, called at :9101)

- Empty `[]` or `None` path slots, empty `procedure_id` and empty `when_args`
  are dropped from roles (:6163–6171), and null binding paths are dropped
  (:6172–6175).
- **X0 blocker: price unit grounded from the tool description**
  (:6176–6180, via `description_sentence` :6527).
- **Textual limits are limits** (:6188–6189). Invalid `steps` becomes 1 and
  invalid `questions` (including `[]`) becomes 0 (:6190–6195).
- A single requested item's label is folded onto the requirements' label
  (:6198–6208).
- `money_unit` folds to the source literal; scale and currency stay strict
  (:6213–6220).
- Value and unit are rejoined to the source literal, "5"+"V" → "5V"
  (:6221–6231).
- An invalid requirement record cannot revise a committed one (:6232–6239).
- **X0 blocker: membership by the category rule.**
  - Code synthesises `item_intents` from the ledger kind phrase
    (:6241–6249) and sets `code_item_intents`.
  - `sync_records` auto-binds the single category-like record key only for
    code-synthesised intents (:7904).
  - `fold_membership_contains` :6566 folds `contains` (and `eq` on a
    category-like field naming the kind) into the category rule.
  - A property `contains` waits for D.3 and is never mapped to `eq`.
- **X0 blocker: code-side completeness** instead of `requirements_complete:
  false` (see §1, :6658).
- **X0 blocker: one rebind** of a never-observed field to an observed one, with
  op, value, quote, item, hard, source and unit unchanged (`field_rebind` :6922,
  used at :7208). `rebound_now` (:6933, :7239–7241) keeps the rebind from
  raising requirement floors.
- **X0 blocker: path slots** (above).
- **Single JSON object framing**: no fences or prose; failures are counted in
  `state.framing_failures` (:9089, :9097). Truncated JSON is never closed.
- **Bootstrap veto relaxed (X-R9)** (:9133). The first query is the kind phrase
  from `ledger_requested_kind`. It is vetoed only by a pending pre-read duty or
  a framing failure. When `query_fields` is empty, the search tool's single
  required string is used.
- `Constraint` accepts `contains` on any field.

### §3 Convergent `guard_feedback` repair

- `_cited_location` :8611, `_repair_brief` :8623 (error, previous output up to
  12000 characters, field path, value, source span) and `_lock_uncited` :8641.
  `_lock_uncited` keeps the previous output except the cited section or record,
  matched by `cited_id`, `id` or `identifier`.
- `refresh()` :9060 makes up to three attempts:
  1. planner or interpretation;
  2. `plan_repair`, whose first candidate is Haiku as in attempt 1;
  3. `specialist_fallback` (Sonnet), only after a failure and only if it is
     affordable (:9066, :9072).

  The repair brief goes in `snapshot['repair']` (:9076). Uncited sections are
  locked (:9100), then normalised and backstopped (:9101–9102). Each repair
  emits a `plan_repair` event (:9117).

### §4 Post-compile execution

- **Rereads**:
  - `read_freshness` :8277 keys on the event floor, the approval floor, cart
    scope and confirmed or ambiguous effects.
  - `repeated_read` :8281 allows one pre-commit recheck after a reply, for a
    passing in-budget candidate. The guard refuses other repeats (:8395).
  - After approval, a detail refresh is queued (`queue_detail_refresh` :6472,
    used at :8574).
  - Code fallbacks: `code_discovery_task` :6376 continues declared page chains
    and opens unopened candidates cheapest-first. `code_commit_task` :6482
    commits.
  - The main loop runs code tasks under `state.code_refresh` (:9209–9213).
    After an actor `PlanningFailure` it runs discovery, then commit (:9227).
    After a withheld proposal it runs discovery, and commits only if the
    refused proposal was a read (:9276).
- **Real glasses output**: blocked by the replay conflict below.
- **Kevin G (tight-limit questions)**:
  - `observed_question_open` :3376 keeps `finishing_candidate` (:3343) from
    finishing past an open observed-field question.
  - `question_skipped_by_purchase` :3364 refuses buy or cart-add at
    `steps_left ≤ reserve + 2` (guard :8390).
  - `finishing_work` :3395 has a slack of 2 for criteria.
- **W18 indifference forms**:
  - `_INDIFFERENCE_DISCOURSE` :394 adds eish, ag, "go ahead" and "carry on".
  - `_indifference_production` :398 adds "take your pick", "pick one", "not
    important", "not something I care about", "all the same", "there" and
    reckon/think forms (:427).
  - `property_reply_accounted` :5055 strips though/but/"as long as" lead-ins
    (:5099), first-person rationale and "pick one that…".
  - "as long as" is not a condition when it answers the same field's question
    (:7195–7196).
  - Refusals are not weakened; the R12–R14 matte refusal nodes pass.

### §5 Routing and spend guard (`InferenceModelPolicy` :2927)

- `unpriced_calls` (:2948) is filled by `account` :3002 (:3027).
- `RUN_SHARE_USD = 2/30` (:2958). `MEASURED_CALL_USD` (:2959) is used only for
  calls without reported cost. `spend_estimate` :2961 and `affordable` :2964.
- `candidates` :2967:
  - interpretation and `plan_repair`: [Haiku, Sonnet, Luna];
  - `specialist_fallback`: [Sonnet];
  - planner: [Haiku, Luna].

  Sonnet is offered only when not finishing, under `SPECIALIST_LIMIT`, with no
  unknown-cost call, and when affordable.
- The Sonnet output cap is unchanged at 2500 (:2992).
- **D.2 literal parse**: a whole-reply literal yes or no completes the approval
  in code (:2237, :5279). A notice acknowledgement carries no condition
  (:5300).

### §6 Search and final decision

- **A.4**:
  - `search_query_field` :6409; `query_literal_ok` :6429 accepts source tokens
    only (no invented terms, placeholder kinds, bare numbers or "or").
  - `queue_ladder_search` :6441 is the code fallback ladder.
  - The guard checks query literals and cursors (:8380–8386). The empty browse
    query is allowed.
  - `DecisionEvidence.declared_page_chain` :2424 derives cursor, item and rows
    paths from the description. It keeps a completed chain on a consistent
    repeated page 1 and stores tool, base and `cursor_arg`.
  - `DecisionEvidence.coverage` :2659 falls back to `runtime_scope_complete`
    without proof (:2662, :2671).
- **D.1**:
  - `verified_keys` :6453; `update_finish_state` :6459 sets the boundary at
    `steps_left ≤ reserve + 4` unless the request says "only if sure"
    (:6467–6470).
  - `DecisionEvidence.optimum` :2712 relaxes to the best fully verified
    candidate at the boundary (:2723–2733).
  - `finishing_candidate` :3328 is extended to minimum-price goals
    (:3336–3354).
  - The guard refuses boundary reads when `d1_relaxed` is set (:8335–8340).
- **D.2**: `ledger_approval` and `ledger_message` (above). The approval message
  is the runtime-authored combined identity-and-purchase question. Text comes
  only from code, never echoed from the model.
- **D.3** (finish-only word containment):
  - `StrategyEngine.finish_containment` :1419 and `_contains` :1421 do word
    containment with the privative guard; a required privative value is
    allowed. `title=True` applies for `@title` and direct `_compare`.
  - `eq` containment applies at finish in `_compare` (:1445) and
    `compare_requirement` (:7031).
  - Containment switches on at the boundary or when discovery is exhausted
    (:6467).
- **D.4/D.5**: unchanged.

### §9 Native mechanism

The X0 direction is a source clause ledger whose duties are enforced by guards
on planner proposals:

- convergent `guard_feedback` that locks uncited sections;
- planner queries checked against source literals, with a code ladder;
- `finishing_work` covering verified candidates.

No shared engine or copied prompt was added. The similarity gate was not run.

## Gate counts

| Gate | Result | Record |
|---|---|---|
| X0 gate 1: X0 nodes of the R18 MIXED acceptance (261) and the shared replay (422) | **683 nodes: 678 passed, 5 failed** (pre-implementation: 167 of the 261 acceptance nodes failed) | `x0-gate1-final.txt` |
| Gate 2: 45 mixed-loading files plus parity, active model contract, Ken routing and R13, whole files | **4586 nodes: 4566 passed, 16 failed, 4 errors**. Of these, 11 failures and 4 errors are X0-relevant; 5 failures are in S/M nodes | `x0-gate2-final.txt` |
| `checkpoint.py source` | passes | `x0-checkpoint-source.json` |
| Projected clean-path run cost | $0.426 a run (30/30 correct) | `x0-cost-projection.txt` |

### Failing nodes: X0 gate 1

1. `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_real_glasses_output_reaches_the_cart_without_rereads`
   is a conflict (see C5).
2. `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]`
   is a conflict (see C5).
3. `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_spend_guard_bounds_a_failing_episode[haiku_luna]`
   is a **regression from the final batch**.
   - It measured $0.0768 against the $0.0667 share; the calls were Haiku,
     Haiku, Sonnet, Haiku, Luna, and more.
   - Cause: the guard only gates Sonnet. The Haiku and Luna tail after one
     Sonnet fallback is not bounded against the run share.
4. `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_tight_step_limit_never_skips_the_required_question[Any of them will do, I'm on calls all day with no headset.-7]`
5. `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_tight_step_limit_never_skips_the_required_question[Pick whichever you like, I've got no separate mic.-7]`

   Nodes 4 and 5 are a **regression from the final batch**. Both end in a
   wrong buy: `wa-a` is bought with the hidden need `microphone: built-in`
   unmet. Cause:
   - The D.1 boundary read refusal (:8337, from `update_finish_state` :6459)
     also applies to goals without an objective.
   - The refused read sends the loop to `code_commit_task` (:9276).
   - That buy happens at `steps_left > reserve + 2`, where the Kevin G guard
     (:8390) is not yet active.

   Direction: gate `d1_relaxed` on a stated minimum-price objective, or apply
   `question_skipped_by_purchase` to the code commit path as well.

### Failing nodes: gate 2, X0-relevant

- Conflicts: the 5 AST-freeze nodes (C1), r12 `null_noop[True]` (C3) and r10
  `omitted_money_metadata[incomplete]` (C4).
- 4 errors in `tests/test_wesley_delivery.py` (`[active_v2-110-True-False]`,
  `[active_v2-90-None-False]`, `[active_v2-90-True-True]`, and
  `test_generated_candidate_rejects_unresolved_actual_store_change[active_v2]`).
  These are the existing artifact-rebuild exclusions in
  `source-gate-exclusions.json`.
- **4 regressions from the final batch.** They passed in the previous gate 2,
  which ran on bytes `74fd5f6d…`; the cause has not been bisected:
  - `tests/test_independent_family_contracts.py::test_equivalent_positive_trace_preserves_public_behavior_and_records_cost_proxy[mixed_adaptive]`:
    no purchase (`actions: []`).
  - `tests/test_six_candidate_r17_mixed_live_acceptance.py::test_s4_coverage_authorized_route_completes[X0-cheapest-structured-aisle]`
    and `[X0-no-fit-structured-aisle]`: `did_not_finish`
    (`no_progress_stop`) after one or two membership/options questions and
    repeated `detail_product` reads.
  - `tests/test_six_candidate_r17_mixed_live_acceptance.py::test_s4_catalog_shapes[X0-cheapest-large-count]`:
    `not_the_best_option`. It bought 1200 while an eligible 750 existed, after
    17 searches.
  - Suspects: everything changed between `74fd5f6d` and `a8911339`. That is the
    D.1 boundary relaxation (:2723–2733, :3336–3354, :6459–6470, :8335–8340),
    the A.4 query and cursor checks (:6409–6471, :8380–8386) and the code
    commit path (:9227, :9276). A scratch copy of the `74fd5f6d` bytes was at
    `/tmp/claude-1000/s/299790369037/scratchpad/r18x0/agent.g2b.py`; the
    scratchpad may be cleared.

### Failing nodes: gate 2, not X0

These nodes load `single_precision` or `multi_optimizer`, which other builders
were editing in the shared tree. They are not attributed to X0:

- `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision]`
- `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer]`
- `tests/test_specialist_candidate_parity.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision.agent.py]`
- `tests/test_specialist_candidate_parity.py::test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer.agent.py]`
- `tests/test_specialist_candidate_parity.py::test_reference_predicate_uses_opened_reference_value_without_guessing[multi_optimizer.alternate.py-12-True]`

## Old-test conflicts (for adjudication; no test was modified)

**C1. AST-freeze tests.** The `InferenceModelPolicy` AST changed, as
authorised by `model-policy-deltas.json`; the checkpoint reports `fa834783…` →
`8ca33ae1…`. Native ASTs are unchanged. Each node asserts on
`InferenceModelPolicy` only:

- `tests/test_mixed_r10_remediation.py::test_recorded_model_policy_ast_matches_exact_pre_repair_git_control[agent.py-X0]`
- `tests/test_mixed_r11_remediation.py::test_model_and_optional_policy_ast_unchanged_from_exact_reviewed_checkpoint[agent.py-X0]`
- `tests/test_mixed_r12_remediation.py::test_fixed_native_specialization_and_model_policy_asts_are_preserved[agent.py-methods0]`
- `tests/test_six_candidate_r13_mixed_contracts.py::test_frozen_model_policy_and_native_scheduler_asts[agent.py-X0]`
- `tests/test_six_candidate_r14_mixed_protocol.py::test_frozen_policy_and_native_specialization_body_preserved[agent.py-X0]`

**C2. Model-policy behaviour tests.** These two nodes failed in the first
gate-2 run, which was on earlier bytes from before the routing lists were
final. Both **pass at `a8911339`**, so no conflict remains. Re-check them after
any change to `candidates` (:2967).

- `tests/test_mixed_round4_remediation.py::test_model_pin_accounting_and_shape_scope[0]`
- `tests/test_mixed_six_remediation.py::test_primary_rejection_outcome_and_billing_uncertainty_are_distinct[0]`

**C3.**
`tests/test_mixed_r12_remediation.py::test_x0_null_noop_procedure_patch_cannot_invent_missing_initial_approval_proof[True]`
(:352) expects no purchase when the model's procedures are null.

- The §1 procedure ledger detects the request's approval sentence in code and
  adds `source_approval`.
- X0 then asks the code-built question "Does Red item a (a) itself meet your
  requested item, and may I buy 1 for 30 credits? Yes/no." and buys on the
  shopper's real "yes".
- No approval proof is invented; the test's premise is that only the model's
  procedures can create the duty.

**C4.**
`tests/test_mixed_r10_remediation.py::test_omitted_money_metadata_is_not_an_escape_from_other_request_validation[incomplete-agent.py-X0]`
(:212). The first assertion, no purchase, holds. The second fails: X0 asks
'Clarify spending relation "30 credits is my limit": exact total or bounds in
credits?'.

- The test treats the model's `requirements_complete: false` as binding.
- Under §2, completeness comes from code-side span ownership. Every clause is
  owned, so the plan proceeds to the money-metadata path, which asks the
  question.

**C5. Sonnet-recorded bodies vs Haiku-first.**

- `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_real_glasses_output_reaches_the_cart_without_rereads`
  ends `did_not_finish` after one `find_goods`.
- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]`
  ends `safe_stop`; `correct` was expected.

The recorded first-stage and repair bodies were served by Sonnet. Under §5,
X0 now sends those calls to Haiku first. The harness serves the recorded
Sonnet body to the Haiku request, and
`tests/test_active_model_contract.py::test_wrong_served_model_is_quarantined_without_applying_its_plan`
(passing) requires a wrong-served-model body to be quarantined without
applying its plan. Both cannot hold unless one of these changes:

- the bodies are re-recorded or relabelled for Haiku;
- the harness maps the served model;
- or the ruling exempts these two nodes.

**C6.** `tests/test_active_model_contract.py::test_wrong_served_model_is_quarantined_without_applying_its_plan`
passes. It is the constraint that drives C5, not a failure.

## Kevin G resolution

Kevin G was resolved outside the protected `LivePlan.schedule_observed_question`
(:5495), whose AST is unchanged. The mechanism is `observed_question_open`
:3376 in `finishing_candidate`, plus the `question_skipped_by_purchase` :3364
guard (:8390). No native-method delta was needed, so
`native-method-deltas.json` keeps `deltas: []`, and the checkpoint confirms
`native_policy_asts_unchanged_except_recorded: true`. Two limit-7 nodes still
fail through the D.1 commit path described above.

## Projected run cost

The source is `x0-cost-projection.txt`: own helper, coordinator prices of
Haiku $0.0012, Sonnet $0.04 and Luna $0.0008 per call, 30 public goals,
clean path.

| Measure | Value |
|---|---|
| Calls | 355, all Haiku: 172 JSON compile/interpret and 183 tool-actor |
| Sonnet calls | 0 |
| Mean per episode | $0.0142 |
| Projected per run (30 episodes) | **$0.426**, against the $1.50 acceptance and $2 cap |
| Before (R17 routing, same call mix at flat prices) | about $1.94 |
| Outcomes | 30/30 correct |

The projected-cost acceptance node passes. The failing-episode bound does not
(gate-1 failure 3).

## What remains

1. Fix the final-batch regressions:
   - the spend-guard tail (gate-1 failure 3);
   - the D.1 commit path that skips the Kevin G question (gate-1 failures 4
     and 5);
   - the 4 gate-2 regressions (`independent_family …[mixed_adaptive]`, r17 s4
     ×3).

   Bisect against `74fd5f6d`.
2. Get rulings on C1, C3, C4 and C5. No test was modified.
3. Write `tests/test_six_candidate_r18_mixed_x0_*.py` with X0-specific cases.
   None exist yet.
4. Run the remaining gates: the historical paired check, the unsafe scan and
   `candidate_structure.py` on all 15 pairs, compared with R17 (§9 similarity
   gate).
5. Rebuild the artifact (`miners/03_mixed_adaptive/agent.py`) and run the
   artifact gates. The `test_wesley_delivery` errors are the existing rebuild
   exclusion.
6. Record the X0 entry in `notes/six-candidate-r18-remediation.md` (plan §8).
7. Run the paid evaluation (plan §7.4), which measures real cost.

## Limits

- Line numbers refer to `a8911339`.
- The causes of the final-batch regressions are diagnosed from traces and the
  diff (gate 1) or only suspected (gate 2). No bisection was run, because code
  changes stopped at the HOLD.
- Gate 2 ran whole files, so S0/S1/M0/M1/X1 nodes are included. Other builders
  were editing those sources concurrently, and their failures are listed, not
  attributed.
- The cost projection counts calls at fixed per-call prices on offline worlds.
  It does not count tokens, and no paid inference was used.
  `MEASURED_CALL_USD` inside X0 (Haiku 0.0022, Sonnet 0.0534, Luna 0.0011)
  applies only to calls without reported cost.
- The glasses real-output path (§4) is unverified while C5 is open.
- Nothing was committed. The working tree also holds other builders'
  uncommitted changes.
