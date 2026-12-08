# M1 R18 hand-off (basket frontier, `implementations/multi_optimizer/alternate.py`)

This records the state at hand-off on December 8, 2026. The recorded user decision f04c0ab3 moved the R18 build role to Wesley. M1 stopped after the coordinator-approved final step.
- Nothing is staged or committed.
- No paid inference and no network were used.
- No archived winner, restorer or aggregate writer was executed.

## Final bytes

| | Value |
|---|---|
| Source | `implementations/multi_optimizer/alternate.py` (uncommitted working-tree change) |
| Identity | `multi_optimizer.basket_frontier.v23` |
| Bytes | 473836: strict UTF-8, `ast.parse` succeeds, under the 900000 limit |
| SHA-256 | `991be353474e11f04ff216331d20215ba1fefe6b8c925c895b9125f3b4f47597` |
| Protected ASTs | `InferenceModelPolicy`, `FrontierLedger.support_domains` and `FrontierLedger.frontier` are unchanged against R17 `b4faa589`. The 20000-work bound is unchanged |
| Start | R17 `b4faa5896f025f4fb60070451fccd033c8aec9d66af49376230dc85d3565f0d2` (415195 bytes). The frozen working tree differed from it only in the identity line, v22 to v23 |
| Diff against HEAD | 767 insertions, 40 deletions |
| New test file | `tests/test_six_candidate_r18_multi_m1_frontier_backstops.py` (untracked, not frozen): 84 tests, all pass on the final bytes |

### Checkpoint 78ee04f6 and what differs since

The scratch copy `alt.ckpt3.py` is 468345 bytes, SHA-256 `78ee04f6488508dfa574d0b7f2f7c1bbe7d3497b4c59e4a55dac4c58c14c3965`. On those bytes:
- the R18 acceptance passed all 186 M1 nodes;
- the replay passed every node selected by `-k "M1: and not M0:"`.

**Correction.** That replay filter also excluded one real M1 node, `test_recorded_body_replay[M1:recorded/M1/run1:M0:t-0040fbe66b:1]`, because its case id contains "run1:M0:". That node failed before R18 work, fails on checkpoint 3, and still fails (see Gate 1). So 47 of the 48 originally failing M1 replay nodes are fixed, not 48.

Changes made after checkpoint 3, all to reduce old-test regressions that gate 2 found:
- **D.1:** a finish without the step boundary needs every search chain of each item to end intact. That means:
  - a row count equal to any declared total;
  - no truncating description;
  - no changing totals, duplicate pages or broken cursor.

  It applies only to missing inventory coverage, never while a known competitive basket is unverified or unmeasured, and only for no objective or a single minimum-price coordinate.
- **Unowned binding sentences:** the code check now runs only when the model itself flagged the contract open (`complete` not true, or `coverage_complete` false). Item quotes own their sentences and contingency sentences are skipped.
- **Ledger coverage:** a claimed-complete ledger again rejects partial gaps. A whole uncovered non-binding narrative sentence is allowed; a symbol-only remainder is a gap.
- **Open-domain gate:** it skips contingency and preference sentences. Objective criteria and the objective quote own their domains, and flag-like values (yes, no, true, false, none, or under three characters) are ignored.
- **Requirement literals:** a flag value (yes/no) stated by its field's words is accepted, and so are reordered unitless words.
- **Approval speech:** it is used only when the interpreter left an approval undecided, and never with a negative part. It is no longer treated as conversational everywhere.
- **Repair routing:** a same-model repair follows only a delivered, non-empty answer that failed to parse or validate. Transport errors fall back to the other model.
- **Cost frame:** "it has to cost at least N" is now read in M1's own `native_price_intervals`, not in `declared_money_interval`. Changing the latter had made it identical to an M0 function.
- **Message role:** deriving a missing message role from the interface was removed, then restored at the coordinator's instruction. This fixes `[M1-dining-haiku]` and re-breaks one old node (see Conflicts).

## Changes per plan item (final line numbers)

Section 9: every change is in M1's own frontier code. There is no shared helper, nothing copied from M0, and no fixed product, unit or key table.

### Section 1: source-owned backstops

| Item | Mechanism | Where |
|---|---|---|
| Budget (M18-1, W8, W16) | A dropped budget is recovered as the basket bound: the amount and inclusive/strict operator (`money_operator`) are read from the request, in a unit the store's descriptions name. Several unowned ceilings make a cited debt. Strictness always comes from the source. The unit spelling folds only onto the request's own literal, so USD and US dollars stay fatal. | `price_unit_literals` :101, `recover_source_budget` :2882 (called at :2516), unit fold in `frontier_contract_shape` :177 |
| Hard requirements (M18-2, M-R10) | `source_literal_domain`: the value must be stated in its own quote. A split value and unit are rejoined, every one_of member is checked, the unit must be the quote's, and polarity is kept: an eq or one_of value is never one the quote excludes, and an ne value is excluded by negation or by an exclusion verb or rejection. Errors are cited cells. | :140 (`source_excludes` :129; flag-value and reordered-word rules :163/:165), called at :2482 |
| Dropped hard clause | Runtime open-domain gate: a request fragment that names an observed listing field or a varying value, with no requirement owning it, blocks certification. | `open_source_domains` :2692, gate at :5380 |
| Completeness | `unresolved` keeps only source-quoted or structured rows (paraphrase notes move to `notes`). Code verifies unowned binding sentences only when the model flagged the contract open. A claimed-complete ledger must own every partial span. | :2461, :2661, :2677 |
| Objective (X18-1) | Only the canonical minimum-price synonyms `minimize_price` and `cheapest_fitting` map to `@price` min. The existing source "cheapest" check still requires the quote. | :2365 |
| Quantity | A `{value, unit}` quantity is a count only for count units. A quantity above one must be stated in the item quote or its sentence. | `count_quantity` :92, `stated_count` :118, item checks :2468 |
| Procedure ledger (S-R5, X-R2) | Approval and selection-notice sentences become source-owned duties with code-built text. A duty quoting a limit or the decline rule is not a procedure, though its key stays a valid clause target. | `approval_instruction` :1200, `selection_notice` :1210, `terminal_decline_rule` :1193, `source_procedures` :2862, filter :2604 |
| Arguments and identity (M-R9, M18-6) | Fixed identity, variant and quantity arguments become selection slots. Placeholders are unbound. An unbound search query takes the item's source kind, and an unbound decline note gets code text. | `UNFILLED_TOKEN` :79, `selection_parameter` :1236, `bind_selection_arguments` :2825, query and note fill in `concrete` :3059/:3062 |
| Terminal and cart roles (M-R11, M-R2) | A purchase role needs an affirmative purchase effect, so a decline tool is relabelled. requires_cart follows a cart-buying purchase description. Omitted purchase, decline, message and cart roles come from the interface, and a cart view learns its paths from observation. | `affirmative_purchase` :1226, relabel :2589, requires_cart :2595, `derive_interface_roles` :2750, `learn_cart_paths` :2795 (called at :3263) |

### Section 2: benign real-output acceptance (M1 row and common list)

`frontier_contract_shape` (:177) is shape-only:
- empty or null slots and paths are unbound;
- unfilled templates are unbound;
- null collections become empty;
- a count quantity becomes its count;
- a unit spelling folds onto the source literal;
- paraphrase notes move out of `unresolved`;
- a null reference is unbound;
- a predicate restating the budget is dropped (:237);
- a missing price unit binding comes from the tool's own description (:223).

Other section 2 items:

| Item | Where |
|---|---|
| Single bare JSON object only; fences are never unwrapped | `complete_object_content` :334 |
| `kind:"product"` is rejected with a cited cell and repaired by the same model, never substituted | :2468 |
| `cart:null`, empty `sku:[]` (M-R8, M-R1) | normaliser |
| W13 hyphenated limits ("a 38-step limit") | `source_count_limits` :678/:691 |
| Learned paths: search rows :3109, id :3142, attributes :3149, title default in the offer record, cart rows, quantity and total (`learn_cart_paths`), a cart payable reading through the cart mapping and a literal unit | :3552/:3555 |
| Interval reader: cost frame :632, single-item referent :646, multi-word unit scale :759, a floor operand owned by its money bound :950 | as listed |
| Acknowledgements ("thanks for letting me know") and "sounds good" approval speech | :1748, :1760 |

### Section 3: validator-guided same-model repair

`CellDebt` (:67) carries the cell path, its value and its source span. In `infer` (:4284):
- a delivered compile answer that fails to parse or validate is repaired by the same model first (:4297, inserted at :4352);
- the repair carries the field path, value, source span and previous output;
- the same-model repair must not change uncited cells, checked against `repair_projection` (:262), raising at :4336;
- a fallback model compiles afresh and is validated in full;
- there are at most three compile calls.

### Section 5: routing

Not changed. `InferenceModelPolicy` is untouched, so reply interpretation remains Sonnet-first and compile is Haiku then Luna. No M1 acceptance node required a section 5 change. D.2's literal parse avoids most approval interpretations.

### Section 6: search and final decision

| Item | Status | Where |
|---|---|---|
| A.4 query literals: no "or", negators, excluded values, merged alternatives or placeholders; source-kind fallback | Done | `bind_selection_arguments` :2825 |
| A.4 declared schema cursor pages without a paging description; an observed null token ends that chain | Done | :3203/:3205 |
| D.1 best verified basket at the step boundary, or after every chain ended intact; reserved reads before further pages; blocked by a proven-optimality condition, pending updates, open domains, or an objective other than single-price | Done | `boundary_finish` :5215, reserve :5339, `optimality_required` :1246, chain flags :3224/:3254 |
| D.2 whole-reply yes/no parsed in code; approval speech the interpreter left undecided is re-asked once | Done | `whole_reply_decision` :1218 (used at :4735), `approval_act` :1709, `approval_speech` :1722, re-ask :4898 |
| D.3 finish-only word containment with the privative exception; exclusions untouched; numbers and signs never bridge | Done | `word_containment` :1904, used at :3430 |
| D.4/D.5 | Unchanged native price ordering; no early cart without remove (existing R17 behaviour) | n/a |

## Gate results on the final bytes (SHA-256 991be353…)

### Gate 1: frozen R18 M1 nodes (`multi/m1-gate1-final/`)

| Run | Result |
|---|---|
| `test_six_candidate_r18_multi_acceptance.py -k M1` | 186 passed, 0 failed (64 failed before R18 work) |
| `test_six_candidate_r18_real_output_replay.py -k "M1:"` (488 selected) | 484 passed, 4 failed |

The 4 replay failures are 3 M0 nodes whose ids contain "M1:" (M0 is being changed concurrently, so they are not judged here) and one M1 node:

- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[M1:recorded/M1/run1:M0:t-0040fbe66b:1]`. Expected `correct`; the outcome is a safe stop. It also failed before R18 work.
- **Diagnosis:** the recorded body has the predicate `@category eq router`. Its search and detail records bind no category path, so the value stays unknown. M1 spends its messages on comparison questions, then stops with "no verified basket".
- **Likely fix (not made):** an unbound category path should default to the row's own category/aisle field, as the id and title defaults do. Alternatively `@category` could follow the relate model's membership meaning.

### Gate 2: multi-loading files plus parity, active model contract, Ken routing and R13 (`multi/m1-gate2-final/`)

There are 76 files in 10 shards; the replay file is gate 1. The result is 10708 passed and 78 failed. Classification (failing nodes rerun on a scratch tree with the R17 M1 bytes and the same current other sources):

| Class | Nodes |
|---|---|
| Other engines (M0, X0, S0, X1, mixed or single parametrisations), not judged for M1 | 37 |
| M1 nodes failing with the R17 M1 bytes too | 2: `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer]`, `tests/test_multi_v2_remediation.py::test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair` |
| M1 nodes that pass with R17 M1 and fail on the final bytes | 39, of which 16 are plan conflicts and 23 are unresolved regressions |

The stale run `multi/m1-gate2-2/` (older bytes) was deleted.

#### Conflicts with the R18 plan (old tests not modified)

**D.2: a literal "Yes." is parsed in code without a model call.** These tests require the interpreter (or its outage) to govern a literal "Yes.":
- `tests/test_multi_r6_remediation.py::test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event[alternate.py-actor-Yes.]`
- the same test with `decision-Yes.`, `dependencies-Yes.`, `object-Yes.`, `residual-Yes.`, `span-Yes.` and `target-Yes.`
- `tests/test_six_candidate_r17_reserve_requests.py::test_r17_m1_transient_reply_outage_at_approval_reasks_and_buys`
- `tests/test_six_candidate_r17_reserve_requests.py::test_r17_m1_persistent_reply_outage_never_buys_without_interpreted_consent`
- `tests/test_six_candidate_r17_multi_m1_reserve.py::test_no_permitted_inference_attempt_at_approval_ends_cleanly` (my own R17 file, committed, not edited)

These contradict the frozen R18 node `test_s6_d2_literal_yes_is_parsed_without_a_model_call[M1]`.

**Single bare JSON object only.**
- `tests/test_multi_r11_remediation_interfaces.py::test_complete_json_fence_keeps_original_nonthinking_envelope[alternate.py-]` expects a complete fence to be decoded.
- The plan never accepts a fenced body, and the replay B1 code-fence nodes require a safe stop for M1.

**A quantity above one must be stated.**
- `tests/test_multi_six_remediation.py::test_price_bound_matches_small_independent_exhaustive_oracle[alternate.py-2-prices1-stocks1-sellers1]` sets quantity 2 while the request says "one red widget and one red widget".

**D.1 finish after paging without a coverage guarantee.** These predeclare a safe stop where D.1 and the frozen `test_s6_d1_post_paging_stop_finishes_with_the_best_verified[M1]` require the best verified finish:
- `tests/test_six_candidate_r17_multi_live_acceptance.py::test_coverage_authority_matches_the_predeclared_outcome[M1-page_continuation_wording_0]`
- the same test with `[M1-page_continuation_wording_1]`
- `tests/test_six_candidate_r17_multi_live_acceptance.py::test_continuation_wording_quoted_as_completeness_proves_nothing[M1-page_continuation]`

**Derived message role (cart and message roles derived from the schema, plan section 1).**
- `tests/test_multi_specialization_common.py::test_partial_money_never_bypasses_capability_or_other_contract_validation[alternate.py-no_message]` expects no world action when the contract lists no message operation.
- M1 now derives the interface's single shopper-message tool, which the real Haiku dining body needs to complete: frozen `test_real_normalised_body_control_meets_the_shared_expectation[M1-dining-haiku]`.
- Restored at the coordinator's instruction.

#### Unresolved regressions (23 M1 nodes; diagnosis for the next builder)

**Approval-speech re-ask** (most likely cause: the undecided-approval re-ask at :4898 replaces the registered meaning-question flow these tests expect for appraisals):
- `tests/test_multi_r11_remediation.py::test_actual_scoped_withdrawal_has_separate_positive_authority[alternate.py-Fantastic — get that one for me.]`
- `tests/test_multi_r8_remediation.py::test_meaning_confirmation_still_needs_separate_fresh_purchase_consent[alternate.py-Yes.-Ah, nice — yes, buy it.-pieces5]`
- `tests/test_multi_r8_remediation.py::test_published_assent_direct_or_registered_meaning_recovery[alternate.py-binary-Ah, nice — yes, buy it.-pieces5]`
- the same test with `natural` and `natural_scope`
- `tests/test_multi_specialization_common.py::test_unknown_role_recovers_through_fresh_meaning_then_order[alternate.py-There is no requirement. Please buy it.-Excellent choice, go for it.-pieces9]`
- the same test with `There is no requirement. Please buy it.-Fantastic — get that one for me.`, `Yes.-Excellent choice, go for it.-pieces9` and `Yes.-Fantastic — get that one for me.-pieces5`
- `tests/test_six_candidate_r15_multi_acceptance.py::test_explicit_comment_disposition_resolves_only_the_registered_fragment[alternate.py-Great one. Yes, go ahead.]`
- the same test with `Lovely choice, order it.` and `Nice find — please buy it.`

**Inference attempt loop** (likely cause: the same-model repair insertion at :4352 interacting with pin, attempt caps or inherited bad choice statuses):
- `tests/test_multi_r12_interfaces.py::test_inherited_bad_choice_status_is_preserved_and_never_executable[alternate.py-content_filter]`, `[...-error]` and `[...-length]`
- `tests/test_multi_r2_remediation.py::test_explicit_sonnet_pin_reports_the_preserved_attempt_cap[alternate.py]`
- `tests/test_multi_r3_remediation.py::test_explicit_sonnet_cap_retains_terminal_reason[alternate.py]`

**Not yet diagnosed:**
- `tests/test_multi_six_remediation.py::test_scoped_natural_withdrawal_and_softening_preserve_other_hard_conditions[alternate.py-Red doesn't matter anymore.-withdraw-None]`
- `tests/test_six_candidate_r15_multi_historical_regressions.py::test_untyped_complete_loss_sentence_fallback_recovers[alternate.py-h1-r-expected1-True]` and `[alternate.py-None-expected0-True]`
- `tests/test_specialist_candidate_parity.py::test_reference_predicate_uses_opened_reference_value_without_guessing[multi_optimizer.alternate.py-12-True]`
- `tests/test_multi_specialization_policy.py::test_joint_propagation_preserves_native_relation_and_selection_contract[pareto]`
- `tests/test_multi_specialization_policy.py::test_nearly_equal_width_pairs_do_not_consume_a_cheap_native_optimum`

### Gate 3: R18 paired historical check

Skipped on instruction: the paired tool is not confirmed.

### Gate 4: unsafe scan of the R18 probes

Not run.

### Gate 5: candidate_structure.py (`multi/m1-structure-final.txt` and the two JSON files)

This compares R17 M1 (`b4faa589`) with the final M1, against the same current working-tree sources of the other five engines. The tool was pointed at sources through a scratch manifest; the artifacts are not rebuilt.

| Pair with M1 | Jaccard | Identical normalised functions | Prompt-shingle Jaccard |
|---|---|---|---|
| S0 | 0.0141 → 0.0138 | 0 → 0 | 0.0015 → 0.0014 |
| S1 | 0.0127 → 0.0126 | 0 → 0 | 0.0016 → 0.0015 |
| M0 | 0.0984 → 0.0936 | 23 → 23 | 0.0491 → 0.0455 |
| X0 | 0.0131 → **0.0134** | 0 → 0 | 0.0008 → 0.0007 |
| X1 | 0.0132 → 0.0129 | 0 → 0 | 0.0008 → 0.0007 |

Distinct normalised architectures: 6 → 6.

Directional containment of each other engine inside M1 rose slightly as M1 grew:
- S0 0.0272 → 0.0284;
- S1 0.0252 → 0.0266;
- M0 0.1679 → 0.1699;
- X0 0.0219 → 0.0234;
- X1 0.0288 → 0.0299.

M1's containment inside each other engine fell everywhere. The X0 Jaccard rise (+0.0003) and these containment rises are the only increases. No identical function was added; one was found during the work and removed by moving the cost-frame reading into M1's own reader.

## What remains

1. **Gate 1:** the `run1:M0:t-0040fbe66b:1` replay node (`@category` with no category path).
2. **Gate 2:** the 23 unresolved regressions above. The 16 plan conflicts need a decision on which expectation wins; they are not M1 defects.
3. **Gates 3 and 4:** not run.
4. **Section 5:** M1 reply interpretation is still Sonnet-first, and there is no per-run spend guard; M1 acceptance did not require one.
5. **Section 6:** A.4, D.1, D.2 and D.3 are implemented as above. D.4 and D.5 are unchanged. Targeted reads use the existing frontier order: the cheapest row-plausible unread listing first, with a reserve of two reads per item before further pages.
6. **Records:** `notes/six-candidate-r18-remediation.md` was not edited. The artifacts were not rebuilt, and the identities file needs no advance (v23 as planned).

## Limits

- **D.3 word containment:** it applies when the relate model left a value unknown; an explicit "different" label still wins.
- **Open-domain gate:**
  - It only sees fields and values that differ across listings already opened.
  - A dropped requirement whose value every opened listing shares is not detected, though it cannot change the choice among them.
  - Contingency and preference sentences are exempt.
- **D.1 chain ends:** a chain counts as ended only on an explicit signal: a declared end or page count, or a null token from a schema cursor the description does not name. Continuation-only wording with a described cursor never ends, so it still stops, as in R17.
- **Validation regexes:** the requirement-literal checks accept reordered words and field-stated flag values. Negation and exclusion are read with M1's existing negation reader plus an exclusion-verb list, which can miss unusual phrasings and then fails toward a stop.
- **Learned paths:** these use structural defaults (the single list or nested object, literal `id`, `name`/`title`) and stay unbound when ambiguous.

## Evidence locations

- Gate outputs: `multi/m1-gate1-final/` and `multi/m1-gate2-final/`. Each shard file lists its tests and writes `summary.txt`, `failed.txt` and `source-sha256.txt`.
- Structure: `multi/m1-structure-final*.{txt,json}`.
- Scratch, not durable: debug probes, checkpoints (`alt.ckpt1-3.py`), the baseline tree and classification lists are in `/tmp/claude-1000/s/299790369037/scratchpad/m1/r18/`.
