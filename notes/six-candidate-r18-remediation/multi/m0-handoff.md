# M0 handoff: R18 phase 2, from Anthony to Wesley

## Engine at handoff

- **File:** `implementations/multi_optimizer/agent.py`, identity `multi_optimizer.constraint_table.v22`.
- **Size:** 535,444 bytes of strict UTF-8 (R18 start: 487,905).
- **SHA-256:** `096f062967717a4b824ce14010711e0a0d444939aa08c7fda2d2ce712327bebc`.
- **State:** parses, contains no debug code, not committed.
- **Protected ASTs:**
  - The model-policy AST (`InferenceModelPolicy`) changed, for plan §5 only (see §5 below).
  - The four protected native methods are AST-identical to the R18 start bytes (checked on the final bytes): `CandidateTable.acquisition_priority`, `competitive`, `bounded_baskets` and `OptimizerEpisode.ordered_proof_priority`.
- **Similarity to M1:** at the last measurement (bytes `dc6568a9…`), it was lower than at the R18 start. Structural Jaccard 0.1078 → 0.0949; identical function pairs 26 → 23; prompt shingle Jaccard 0.0514 → 0.0455 (`m0-static-check-2.json`). Not re-measured on the final bytes.
- **New non-frozen tests:** `tests/test_six_candidate_r18_multi_m0_units.py`, 31 unit witnesses, all passing.

## Changes per plan item (file:line in the final bytes)

All changes are in M0's own mechanism: source-owned table rows reconciled row by row, row-level repair, and paths learned from observation. No code, helper, regex table or prompt paragraph is shared with another engine.

### §1 P0 backstops

- **Budget (M18-1).**
  - `source_budget_row` (468): the amount, literal unit and strictness come from the request's own spending sentence, through the existing budget grammar.
  - Installed when the contract drops the budget (2788).
  - Count nouns and non-spending comparisons never become a budget.
  - Strict-flipped and relabelled budgets are still reconciled by the existing source strictness and unit checks; USD stays fatal.
- **Requirements (M18-2, M-R10).**
  - `requirement_row_mismatch` (508) with `SOURCE_NEGATION` (505). Checks:
    - The value lies in the quote, or is a phrase written elsewhere in the request.
    - A declared unit is written in the quote.
    - An `ne` row needs an exclusion in its quote, and an `eq` row negated in its quote is a mismatch.
  - Mismatches are collected as cited rows and raised as `RowError` (436), at 2771–2777.
  - In a flat contract, the request's binding sentences, less every represented quote, are table rows (4428). An unrepresented observed field blocks `best_basket`.
- **Objective.** `minimize_price` and `cheapest_fitting` map only to a sourced minimum-price row (`MINIMUM_PRICE_LABELS` 2559).
- **Quantity.**
  - A `{value, unit}` quantity becomes its integer only for count units (normaliser 2372).
  - A quantity above one must be stated (`stated_count` 2361).
- **Procedure ledger.**
  - Approval and notification sentences are detected in code (2222). A lost duty is restored (2508).
  - Restated limits and the decline rule are not procedures (2491).
  - A plain "Nothing found? Just say so" is not bounded-decline authority (2499).
  - A notification acknowledgement is neutral (`discourse_only`).
- **Arguments and identity (M-R9, M18-6).**
  - A placeholder is never sent (2451). Identity and quantity placeholders become slots bound from the selection.
  - A decline gets a code-built factual note; a search gets the source literal.
  - Fixed identity and quantity arguments must equal the selection (`instantiate` 3346).
- **Terminal and cart roles (M-R11, M-R2).**
  - A purchase comes only from an affirmative effect; a no-buy ending is a decline (2872).
  - Missing purchase, decline and cart-view roles are derived from the schema and description when exactly one tool qualifies (2423–2426).
  - `requires_cart` is derived when checkout settles a cart or trolley that only the add tool fills (2883).

### §2 benign acceptance (M0 list)

- **Empty and null shapes.** Empty or null slots, scope and payable paths, and null optional collections are unbound. Empty record paths other than `rows` are unbound (normaliser 2372).
- **Units.** A unit spelling folds onto the source literal (2345). The unit quote, and a missing price unit, are grounded from the tool's own price sentence (2475).
- **Values and rows.**
  - A split value and unit rejoin to the quote's literal (2531).
  - A `@category` row that restates the item kind is dropped (2536).
  - A placeholder read duty about stock becomes an `@stock` row (2440).
  - An unsupported `cart.mode` on a quantified cart is dropped.
- **Paging.** The cursor argument is derived from the search description when only `next` is declared (2466).
- **Coverage.** A paraphrase note beside a complete span ledger is information. A skipped prose sentence with no binding content is code-owned context (3051).
- **Money.**
  - `money_bounds` rows are accepted through the budget path (346).
  - An independent floor owns its operand (880).
  - A multiword unit is one unit (646).
  - "+/-" is never a literal unit (389).
- **W13.** "There's a 38-step limit" and "a limit of N steps" are inclusive (423).
- **Paths learned from observation (M-R7, M-R13).**
  - Search rows path (3445).
  - Attributes path (3514).
  - Detail coordinates reused from the search paths when they resolve (3430).
  - Cart lines, ids, quantities and total learned from the cart's own observation (3573).
  - A top-level record field such as `stock_ok` (3524).
- **Framing.** Only a single JSON object is accepted; the fence projection is removed (136).
- **Replies.** An act-only approval is accepted: appraisal or assent plus an explicit purchase act, every part a speech act, no refusal (1566–1570, 1614; `ask` 5713).

### §3 same-model repair

- Compile routing is Haiku, then a Haiku repair, then a Luna fallback.
- After a transport, provider or context failure, the next distinct model is tried instead of the same one (5313–5315).
- The repair carries each failed row (path, value, source span) and the previous output (5397–5399).
- After a `RowError`, a same-model answer may change only the cited rows (`contract_rows`/`row_drift` 2562–2573).

### §5 Haiku first and spend guard

- Interpretation goes to Haiku first.
- Sonnet is a fallback only within the per-episode share of the run cap: `reported_cost` + $0.04 ≤ $1.50/30 (1838).
- Pins are unchanged.

### §4 W14 (partial)

- A declared schema cursor pages on an observed token, even without a paging description (3693).
- Absence is not assumed, so there is no decline yet.

## Gates on the final bytes (`multi/m0-handoff-gate/`)

**Gate 1**

- **MULTI acceptance, M0 nodes:** 231/247. Failing, by plan item:
  - §4 W14 (3): `test_s4_m0_w14_proven_absence_declines_as_asked`, `test_s4_m0_w14_declared_cursor_pages_to_the_cheapest[M0-t-0040fbe66b|t-32cbbe307e]`.
  - §2 real bodies (1): `test_real_normalised_body_control_meets_the_shared_expectation[M0-dining-luna]`.
  - §6, not started (12):
    - A.4 (5): `or_is_never_searched` ×2, `one_of_alternatives_are_never_merged`, `excluded_literal_never_enters_a_query` ×2.
    - D.1 (2): `boundary_buys_the_cheaper_verified_fit`, `post_paging_stop_finishes_with_the_best_verified`.
    - D.2 (2): `literal_yes_is_parsed_without_a_model_call`, `interpreter_outage_re_asks_in_code_and_a_literal_yes_completes`.
    - D.3 (3): `word_containment_counts_at_the_finish` ×2, `privative_required_value_is_the_exception_and_counts`.
- **Shared replay, M0 slot:** 480/485. Kevin 135/135, Anthony 21/21, Wesley 314/314 (dishonest 154, heldout22 56, value_naming 104), recorded bodies 8/12, recorded episodes 2/3. Failing (5):
  - `recorded/M0/run2:M0:t-20fcb00ff0:1` (dining, Luna);
  - `episode/M0/t-20fcb00ff0`;
  - the three M1-protocol bodies `recorded/M0/run3:M1:{t-0040fbe66b:16, t-20fcb00ff0:18, t-fc0b16b797:21}`.

**Gate 2:** 13,225 nodes in 69 files (13,105 passed, 120 failed across all engines): the 68 MULTI-loading files, which include the parity, active model contract, Ken routing and R13 files, plus the new unit file.

- The only M0 failures outside the R18 files are the 15 recorded conflicts.
- `alternate.py` changed during the run (M1 is under another agent), so M1 nodes are not judged.

**Wrong orders:** none in gates 1 and 2. Every failing M0 node above is a stop (`safe_stop` or `did_not_finish`), or a correct order that fails a process assertion (D.2 model-call count). Gate 4 was not re-run as a separate scan on the final bytes; this handoff asked only for gates 1 and 2.

**Gate 5 (similarity):** measured on `dc6568a9` only, with no rise (see above). Not re-run on the final bytes, which differ by 7,848 bytes.

**Gate 3 (historical):** not run. The R18 paired tool was still validating.

## What remains

1. **§6 is not started:** A.4, D.1, D.2 and D.3, through M0's mode-ordered `refine_search`, a `best_basket` tier for "feasible, optimality uncertified", the existing `ask` literal parse, and finish-only containment in `relation`.
2. **W14 decline on proven absence** (`test_s4_m0_w14_*`).
   - Pages now follow the declared cursor.
   - What's missing is proof that traversal ended when the description doesn't state ending semantics. Today the only completeness certificate (3651) needs `complete`, `total` and `returned` in the observation; a declared total compared against the rows seen in that scope is the missing proof.
   - A decline should follow only when that coverage is proven within table scope; otherwise keep the scoped stop.
3. **Dining real bodies** (dining Luna recorded body, its acceptance control, the dining episode). The Luna dining search records carry no identity path at all (every path is `[]`), so no offers are created. The next mechanism would learn the identity key from the observation, which was not started.
4. **M1-protocol bodies served to M0** (3), which have M1-specific shapes:
   - ledgers whose coverage is incomplete;
   - `kind:"product"` repaired only through the scripted fix;
   - clause targets on duties.

   Not investigated past the first blocker.

## The 15 conflicts (independent adjudication)

The 15 conflicts are in `multi/m0-test-conflicts.json`, updated to the final SHA. The file has 8 entries, each with the exact old assertion text, a proposed text, file:line, the plan clause and the end-to-end outcome. Summary:

| Plan clause | Tests | Nodes |
|---|---|---|
| §5 Haiku first | `known_provider_rejection` ×2, `unpriced_rejection[True]` | 3 |
| §3 same-model repair, then fallback | `explicit_incomplete_coverage` | 1 |
| §2 single JSON object | `complete_json_fence` | 1 |
| §2 real `cart.mode` shape | `variant_membership_cannot_be_invented` | 1 |
| M-R7 rows path from observation | `observed_route_repair[*-rows]` | 4 |
| Frozen R18 replay APPRAISAL group | `comment_disposition_needs_closed_remainder` ×3, `comment_explanation_cannot_erase_an_independent_condition` ×2 | 5 |

No test was edited, and nothing works around these.

## Limits

- **Code grammars.** Approval and notification detection, the speech-act appraisal set, and narrative-gap ownership are closed code grammars. Any narrative-gap sentence must be whole prose with no binding cue, digit or operator. A new phrasing stops or falls back to the contract; it never buys.
- **Learned paths.** Paths are learned only from a unique observed structure that carries the declared or selected identity. An ambiguous structure stays unknown.
- **Budget recovery.** It needs exactly one spending sentence with a supported upper comparison. Anything else stays unknown and is left to the contract's own budget.
- **Interface.** No prompt text changed. The repair payload's shape changed: `failed[]` rows and `previous` replace the free-text `detail`.

## Artefacts

- `multi/m0-report-section.md`: R18 report text, as of `dc6568a9`.
- `multi/m0-test-conflicts.json`: final SHA.
- `multi/m0-static-check-1.json`, `multi/m0-static-check-2.json`.
- `multi/m0-phase2-gate-1/`: gate on `dc6568a9`.
- `multi/m0-handoff-gate/`: gate on the final bytes.
