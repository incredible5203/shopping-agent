# X1 R18 hand-off (transaction workflow, `implementations/mixed_adaptive/alternate.py`)

Hand-off from Anthony's X1 work to Wesley's R18 build role (user decision f04c0ab3). The current step is
finished: the three X1 work packages (groups A, B and C) that existed as scratch diffs are merged and
verified. Nothing new was developed after the hold. Nothing is staged or committed.

## Identity

| | |
|---|---|
| File | `implementations/mixed_adaptive/alternate.py` |
| Identity | `mixed_adaptive.transaction_workflow.v21` (unchanged; approved transform already applied) |
| Bytes | 398407 (strict UTF-8, below 900000) |
| SHA-256 | `8fcf1154d659e9fea13b1d9b560ec41f51f85a7925d2ebae2e70a54e449aa6d4` |
| R18 start | `f5ad7ce57c2173c7f42dd8ed23f437690741fb15791466cd1c3ee65268037425`, 358890 bytes |

- The ASTs of `InferenceModelPolicy`, `TransactionWorkflow.progress` and `TransactionWorkflow.choose_action`
  are identical to the R18 start. The §5 routing lives in `run_episode`, so there is no model-policy AST
  delta and no native-method delta.
- Model list, non-thinking controls, pins, `SPECIALIST_LIMIT` and the four checked choices are unchanged.
- No new test file was added in R18 (none was started).
- Full source diff: [x1-handoff-evidence/x1-alternate-r18.diff](x1-handoff-evidence/x1-alternate-r18.diff).
  The three package diffs against the R18 start are kept beside it (`groupA.diff`, `groupB.diff`,
  `groupC.diff`); all three are merged. Group C's search-check hunk needed one trivial merge fix (its
  `checked_search` call now follows group B's `checklist_recovery` in `response_recovery`).

## Changes per plan item (line numbers in the final file)

### §1 source-owned backstops (group B: X1's per-step debt checklist)
- `step_checklist` :885, called once in `_install` :845 before `validate_goals`. Shape only:
  - a count-unit quantity `{value:1, unit:"unit"}` becomes 1; other units stay rejected;
  - a currency spelling (`US_cents`, `US cent`) and a split value/unit (`5` + `V`) fold onto the quoted
    source literal; scale and currency stay strict;
  - step/message limits and the no-substitute decline rule are dropped as duties (a message limit becomes
    `questions_limit` when the model gave none); limits never block the finish;
  - a code-detected approval sentence ("Ask me for approval before you buy.") adds the `source_approval` duty;
  - before-search and before-decline "message me first" sentences become checklist debts.
- `source_caps` :960: when the contract dropped the budget, insert and purchase are checked against the
  shopper's own money limits recovered from the request.
- `checklist_gate` :982, the last check in `safety` :2200: refuses template placeholders, reads or a decline
  while a message debt is unpaid, a cursor not seen in any store result, and an over-cap insert or purchase
  under a dropped budget.
- `checklist_recovery` :996, first in `response_recovery` :3915: swaps an unobserved cursor for the observed
  token, fills a placeholder decline note or query from source text, sends the owed message, and asks for
  the approval of the actual basket before the refresh.
- `checklist_reply` :975, in `reconcile_sources` :2486: an acknowledgement reply to a debt-paying message clears.
- `identity_answer` :85: an explicit command to buy the asked item votes yes; appraisal counts only beside it
  (Wesley APPROVE/APPRAISAL); never purchase consent.

### §2–3 local acceptance and same-model repair; X1 objective safety (group A)
- `inference_json_envelope` :712: only one JSON object followed by whitespace is accepted; fences, lead-in text,
  multi-object (Luna loops) and trailing text mark the choice invalid. The old fence normalisation is removed.
- `normalise_goal_shape` :1049, called in `install` :812:
  - symbolic operators map 1:1 (`==`, `in`, `<=`, `lte`, …);
  - `budget_source` role labels become `query` only when `budget_quote` is in the request; amount and
    currency are never changed;
  - `complete:false` is overridden only when code finds no unresolved money relation in the request;
  - objective (X18-1, V5): a code-detected "cheapest" sentence needs a minimum objective. Only canonical
    minimum-price synonyms (`minimize_price`, `cheapest_fitting`, `kind:minimize` on price, bare strings)
    map to `payable_total`. A missing, empty, `none` or unknown objective there is a cited objective debt,
    never `none`. Without a cheapest sentence, a non-ordering shape (`null`, `{}`, omitted, `satisfice`…)
    becomes `{kind:none}`.
- `run_episode` :4690 (repair and routing block about :4716–4776):
  - the first model of a decision repairs its own reply once (same model, Haiku first), citing the path,
    value, source span and previous output; a diff check refuses changes outside the cited field;
  - uncited defects go to the existing cross-model order;
  - Sonnet only while reported episode cost is below the run share ($2/30);
  - a moderation HTTP 400 is a definite rejection that never sets unknown cost and does not bar Sonnet; with
    no receipt yet in the episode, X1 stops.

### §6 search and final decision; W18 (group C)
- `word_containment` :1417 in `atomic_test` :1414 (D.3): ordered words, value ⊂ quote, letters only, at most
  four words, no units, privative guard except for a privative required value.
- `finish_optimal` :1838 in the purchase gate :2185 (D.1): a boundary finish only in direct-purchase worlds,
  only for a price objective, only when no steps remain beyond the reserve; a cheaper verified listing still blocks.
- `finishing_alternative` :3709: finishes when the model proposes nothing and a verified basket exists, from
  opened listings, cheapest first; direct-purchase worlds get a buy (and approval when a duty needs one).
- `search_tokens` / `literal_problem` / `checked_search` :3843–3872 (A.4): fresh queries are checked
  (no template, at most four words, no "or", not numeric-only, not a placeholder kind, words from source or
  observations); a failing query is replaced by the item's own kind, one OR alternative at a time.
- `fresh_indifference` :2582 in `property_indifference` :2555 (W18): the new forms; a need-bearing reply stays refused.

## Gates

### Gate 1 (final bytes, this checkout)
| File | X1 selection | Result | Output |
|---|---|---|---|
| `tests/test_six_candidate_r18_mixed_acceptance.py` | `-k "X1 or x1 or alternate"` | **209 passed, 0 failed** (85 failed at start) | `x1-gate1-mixed-acceptance.stdout` |
| `tests/test_six_candidate_r18_real_output_replay.py` | `-k X1` | **433 passed, 3 failed** (33 failed at start) | `x1-gate1-real-output-replay.stdout` |

Remaining replay failures (plan §1 terminal/cart roles; §2 X1 row), all `outcome safe_stop not in ['correct']`:
- `test_recorded_body_replay[X1:recorded/X1/run3:X1:t-0040fbe66b:45]`: the recorded body has no `interfaces`;
  goals now install but there is no interface binding. Needs interface roles derived in code from the tool
  schemas and descriptions.
- `test_recorded_body_replay[X1:recorded/X1/run3:X1:t-0040fbe66b:51]`: Luna binds the search tool with a quote
  from the request rather than the tool description and omits the cart tools; same dependency.
- `test_recorded_episode_replay[X1:episode/X1/t-0040fbe66b]`: depends on :45/:51.

### Gate 2 (quick, scratch copies; classification of X1 failures)
Mixed-loading files (`tests/test_*` touching the MIXED engines, plus `test_specialist_candidate_parity.py`,
excluding the two R18 files), `-k "not X0 and not agent.py"`, start bytes vs merged bytes in scratch copies
([start](x1-handoff-evidence/x1-gate2-mixed-files-start.stdout),
[merged](x1-handoff-evidence/x1-gate2-mixed-files-merged.stdout)). Start: 73 failed, 83 errors (copy and load
artefacts). Merged: 25 failed, 83 errors (same errors). Failures new in the merged run:

| Node | Engine | Classification |
|---|---|---|
| `test_mixed_six_remediation.py::test_one_unambiguous_json_wrapper_can_complete[fenced]` | X1 | **Conflict:** the old test requires a fenced reply to complete; R18 §2 (single object only) and Kevin B1 require no as-is acceptance |
| `test_mixed_six_remediation.py::test_one_unambiguous_json_wrapper_can_complete[prose]` | X1 | **Conflict:** same, prose lead-in (Kevin B2a) |
| `test_mixed_six_remediation.py::test_malformed_proposals_are_bounded_and_do_not_escape_or_dispatch[objective-null]` | X1 | **Conflict:** the old test treats a null objective as malformed; R18 `test_x1_goal_without_objective_acquires_none_and_completes[null]` requires it to complete on a goal without a cheapest sentence |
| `test_independent_family_contracts.py::test_equivalent_positive_trace_preserves_public_behavior_and_records_cost_proxy[mixed_adaptive]` | X0 (`agent.py`) | Not X1: the two copies hold different X0 snapshots |
| `test_six_candidate_r14_mixed_acceptance.py::test_null_mandatory_procedures_never_becomes_empty_permission` | X0 (`agent.py`) | Not X1: same snapshot difference |
| `test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer]` | MULTI | Not X1: copy snapshot of MULTI |
| `test_specialist_candidate_parity.py::test_reference_predicate_uses_opened_reference_value_without_guessing[multi_optimizer.alternate.py-12-True]` | M1 | Not X1: copy snapshot of MULTI |

No X1 regression was found. The three conflicts need a recorded transform decision. The whole-directory
source gate, parity/active-model/Ken/R13 runs in the checkout, the paired historical check, the R18 probe
unsafe scan and `candidate_structure.py` were **not run** (stopped at the hand-off).

## What remains
1. The three replay nodes above: derive X1 interface roles (search, detail, cart insert/remove/view,
   checkout/purchase, decline) from the supplied schemas and descriptions when the model omits or mis-binds
   them (§1 terminal and cart roles, polarity-checked).
2. Rule on the three old-test conflicts (`test_mixed_six_remediation`).
3. Gates 2–5 in the checkout: the whole source directory with parity, active model contract, Ken routing and
   R13; the R18 paired historical check (X1 only); the R18 probe unsafe scan; `candidate_structure.py`
   (no similarity rise; the new X1 methods are native to the transaction workflow).
4. New X1 R18 tests (`tests/test_six_candidate_r18_mixed_x1_*.py`) were not written.
5. §5 spend guard beyond gating Sonnet by episode cost share; X1's Sonnet `max_tokens` stays 3500
   (X1 never used the 2500 cap). The projected run cost is unmeasured.

## Limits
- Recognition is grammar-based: limit, approval, before-search/before-decline and cheapest sentences,
  completeness, containment and indifference forms outside these grammars stay debts or stops.
- The moderation rule (stop only before any receipt in the episode) is a judgement that makes the recorded
  :62 row stop and the Luna-400 case continue.
- `complete:false` with a dropped hard clause is still stopped by the declared-versus-dispatched scope check,
  not by full code-side clause coverage.
- D.1 boundary finish applies only to direct-purchase worlds (cart worlds would contradict R17
  `test_s4_catalog_shapes[X1-cheapest-large-count]`).
- Searches offered only in `next_candidates` are not query-checked (the menu path is the protected
  `choose_action`).
- The money-limit backstop runs only when the contract has neither a budget nor a currency.
- Offline scripted evidence only; no paid inference.
