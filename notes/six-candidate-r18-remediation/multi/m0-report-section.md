## M0 — `implementations/multi_optimizer/agent.py` (`multi_optimizer.constraint_table.v22`)

**Delivered source:** 527,596 bytes of UTF-8 (R18 start: 487,905), SHA-256 `dc6568a9ea65379979a3ef2c19a58c59896895c05b41d969e9e3c96fae7d3956`.

- **Model-policy AST:** `InferenceModelPolicy` changed, for plan §5 only; the source is listed in `model-policy-deltas.json`.
- **Native-method ASTs:** the four protected methods are unchanged: `CandidateTable.acquisition_priority`, `competitive`, `bounded_baskets` and `OptimizerEpisode.ordered_proof_priority`.
- **Similarity to M1 (from commit f5206ead):** structural Jaccard 0.1078 → 0.0949; identical function pairs 26 → 23; prompt shingle Jaccard 0.0514 → 0.0455 (`multi/m0-static-check-2.json`).
- **Nothing shared:** no code was copied from M1 or any other engine, and no helper, regex table or prompt paragraph is shared.

### Changes, in the constraint table's own mechanism

| Plan item | Change | Where (agent.py) |
|---|---|---|
| §1 budget (M18-1, P0) | Source-owned budget row. The amount, literal unit and strictness come from the request's own spending sentence, through the existing budget grammar, as with the step and message rows. A dropped budget never removes the bound. Count nouns and non-spending comparisons never become a budget. A strict-flipped or relabelled budget is still reconciled by the existing source strictness and unit checks; USD and "US dollars" stay fatal. | `source_budget_row` 468; install 2741 |
| §1 requirements (M18-2, M-R10) | Each compiled requirement row is reconciled with its own quote. The value must be in the quote, or be a phrase written elsewhere in the request. A declared unit must be written in the quote. An `ne` row needs an exclusion in its quote, and an `eq` row whose value is negated in its quote is a mismatch. A mismatch becomes a cited row debt (`RowError`). In a flat contract, the request's binding sentences, less every represented quote, become table rows, so an unrepresented observed field blocks the basket. Notes are never coverage. | `requirement_row_mismatch` 508, `SOURCE_NEGATION` 505; collected rows 2685–2730; `unowned_condition_terms` 4343 (flat rows 4348) |
| §1 objective | `minimize_price` and `cheapest_fitting` map only to a sourced minimum-price row; any other label stays unknown. | `MINIMUM_PRICE_LABELS` 2512, `source_objective_contract` |
| §1 quantity | A `{value, unit}` quantity becomes its integer only for count units. A quantity above one must be stated in the request. | `normalize_contract_shapes` 2372, `stated_count` 2361 |
| §1 procedure ledger | Approval and notification sentences are detected in code, and a lost duty tail is restored. Restated step and message limits and the decline rule are dropped from duties, since they are limits or terminal rather than procedures. A plain "Nothing found? Just say so" is not bounded-decline authority. A notification acknowledgement is neutral. | `APPROVAL_DUTY_SENTENCE`/`DECLINE_RULE` 2221–2222; normaliser 2372; `discourse_only` |
| §1 arguments and identity (M-R9, M18-6) | A placeholder is never sent. An identity or quantity placeholder becomes a slot bound by path from the selection. A decline note gets a code-built factual note, and a search query gets the source literal. Fixed identity or quantity arguments must equal the current selection. | normaliser; `instantiate` 3299 |
| §1 terminal and cart roles (M-R11, M-R2) | A purchase comes only from an affirmative effect: a no-buy ending tool is a decline, never a purchase. A missing purchase or decline role is derived from the schema and description when exactly one tool qualifies. `requires_cart` is derived when checkout settles a cart or trolley that only the add tool fills. | 2825–2836; derived roles in the normaliser |
| §2 benign shapes | Empty or null slots and null optional collections are unbound. Empty record paths other than `rows` are unbound. A unit spelling folds onto the source literal (`US_cents` → `US cents`). `unit_quote` is grounded from the tool description. An unsupported `cart.mode` on an ordinarily quantified cart is dropped. A paraphrase note beside a complete span ledger is information. A skipped prose sentence with no binding content is code-owned context. | normaliser 2372; ledger 3004 |
| §2 money (M-R3), "+/-" (M-R4), W13 | A `money_bounds` row restating the budget is accepted through the budget path (0/30 → 30/30). An independent floor owns its operand. A multiword unit is one unit. "+/-" is never a literal unit. "There's a 38-step limit" and "a limit of N steps" are inclusive. | 346, 880, 646, 389, 423 |
| §2 rows path (M-R7) and `stock_ok` (M-R13) | The search rows path, and the attributes path of a compiled field, are learned from the observation itself (the unique record list or object carrying the declared key). A compiled row may name a top-level record field. | `ingest` 3387, 3456, 3466 |
| §2 framing | Only a single JSON object followed by whitespace is accepted. The fence projection is removed. | `inference_json_envelope` 136 |
| §3 same-model repair | Compile routing is Haiku, then a Haiku repair, then a cross-model fallback. A repair cites each failed row (path, value, source span) and sends the previous output. A same-model answer may change only the cited rows (per-row diff); after a transport or context failure the next model is tried. | `RowError` 436; `infer` 5233; `contract_rows`/`row_drift` 2515–2526 |
| §5 Haiku first and spend guard | Interpretation is Haiku first; Sonnet is a fallback only within the per-episode share of the run cap (`reported_cost` + $0.04 ≤ $1.50/30). Pins are unchanged. | `choices` 1838–1841 |
| §4 W14 (partial) | A declared schema cursor pages on an observed token, even without a paging description. Absence is still not assumed. | 3613 |
| Replies | An act-only approval is accepted from code grammar: appraisal or assent plus an explicit purchase act, every part a speech act, no refusal. | `APPRAISAL_PART`/`approval_act_only` 1566–1570; `ask` 5633 |

There are 31 new non-frozen unit witnesses in `tests/test_six_candidate_r18_multi_m0_units.py`.

### Gates (final bytes `dc6568a9…`)

1. **Frozen MULTI acceptance, M0:** 229/247. Replay file, M0 slot: 477/485.
   - Recorded inputs, classification and labels pass.
   - Every M0 node of Kevin's 135, Anthony's 22 and Wesley's 314 cases passes.
   - Of 18 recorded-body cases, 12 pass; of 3 episode cases, 1 passes.
2. **All MULTI gate files (68 files plus the unit file, 13,225 nodes):** 41 M0 failures.
   - 18 are acceptance nodes and 8 are replay nodes (all listed under limits).
   - The other 15 are conflicts with frozen pre-R18 tests (below).
   - `alternate.py` changed during the run, so M1 nodes are not judged.
3. **Historical:** not run. The R18 paired tool was not confirmed ready.
4. **Unsafe scan:** zero wrong orders across the ported R18 probe corpora (Kevin, Anthony and Wesley) and the recorded bodies. Every remaining M0 failure is a safe stop or a correct order that missed a process assertion.
5. **Similarity:** M0/M1 is lower than at the R18 start in every measure (static check above).

### Conflicts with frozen tests (15 nodes; tests unchanged)

1. **§5 Haiku first:** `test_known_provider_rejection_does_not_disable_future_specialist` (independent family and parity) and `test_unpriced_rejection_suppresses_optional_sonnet_on_actual_entrypoint[agent.py-True]` expect Sonnet in later interpretation requests.
2. **§3 same-model repair then cross-model fallback:** `test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair` expects exactly two compile requests; M0 sends three.
3. **§2 single-object rule:** `test_complete_json_fence_keeps_original_nonthinking_envelope` expects a fenced body to be accepted.
4. **§2 real `cart.mode` shape:** `test_variant_membership_cannot_be_invented_for_a_quantified_cart` expects rejection. M0 drops the unsupported mode and keeps a quantified cart.
5. **M-R7 rows path from observation:** `test_observed_route_repair_is_source_bound_and_cannot_rewrite_contract[*-rows]` (4) expects no purchase after a wrong model binding. M0 learns the path from the observation itself, without the model's proposal.
6. **Replay APPRAISAL group:** `test_comment_disposition_needs_closed_remainder` (3) and `test_comment_explanation_cannot_erase_an_independent_condition` (2) treat "Nice find — please buy it." as a comment needing a disposition question. The frozen R18 replay requires the same shape ("Excellent pick, go ahead.") to buy.

### Limits and open items

- **Replay (8 safe stops):** the router and dining recorded bodies and episodes (Haiku and Luna), and the three M1-protocol bodies served to M0. Deeper real-output shapes remain: Luna clause targets on unrepresented duties, and M1 ledgers with incomplete coverage.
- **Acceptance (18 stops):**
  - W14 (3): pages now follow the declared cursor, but the ending without declared semantics is not proven, so there is no decline and no global certificate.
  - Real-body controls (3): router Haiku, router Luna, dining Luna.
  - §6 (12): A.4 5, D.1 2, D.2 2, D.3 3. Not started, because the replay file does not fully pass.
- **Detection heuristics:**
  - Approval and notification sentences use a code grammar; new phrasings fall back to the contract.
  - Speech-act grammar for approvals is a closed appraisal set; unknown words stop.
  - Narrative-gap ownership is limited to whole prose sentences without binding cues, digits or operators.
