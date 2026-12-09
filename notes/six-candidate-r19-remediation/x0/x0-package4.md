# X0 R19 package 4: the causes of the twelve run-6 failures and the six review follow-ups (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, within decision D8 (class A and class B, X0 only) of the
[over-restriction analysis](../../r19-overrestriction-analysis/README.md), section 5, with the same "must stay" list as
[package 3](x0-package3.md). Input: X0 v27 (`8d92b15a…`, 799,386 bytes), the bytes of paid run 6 (18/30, 0 wrong
orders and declines, $0.94).

Work was done in the isolated scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0` (synced at
`0f853eef9`). Only `agent.py` changed, and there is one new test file. Nothing was committed, no paid call or network
was used, no archived winner and no engine other than X0 was run, and no registry, baseline or `prepare_miners.py` was
edited. The checkout's `precheck.py` was not run. This record and [`x0-package4.json`](x0-package4.json) are the only
files written in the checkout.

| | |
|---|---|
| Start | v27 `8d92b15ace520af292894b9981b9e2ee7267e1ecb626e910c12ce28b98eb67f1`, 799,386 bytes |
| **Final** | **`78ccbdb0d20310ee7b0120e6302330fe8ef3c29f7f3774c0eabb88ce5e2dccb1`, 807,727 bytes** (+8,341; 2,875 under the 810,602 allocation; strict UTF-8) |
| Identity | `mixed_adaptive.orchestrator.v28` (line 4). `prepare_miners.py` and `identities.json` still name v27: the coordinator binds v28 |
| Protected ASTs | unchanged: `schedule_observed_question` `82c7effb…`, `InferenceModelPolicy` `ddf55ea1…` |
| New test file | `tests/test_six_candidate_r19_x0_package4.py`, 74 tests, all pass |
| Diff against v27 | scratch `x0p4/p4.diff`; engine snapshots `x0p4/eng/X0-v27.py` and `X0-p4j.py` (= final) |

## 1. The twelve run-6 failures

Each was replayed from the real recording with the exact v27 bytes and the R19 serving (all 30 reproduce run 6), with
the guard instrumentation (`orx.py`, the `r19_guard_precision.py` wrappers). "First block" is the first refusal or
state that kept the correct listing from being bought. "Rec" is recording-only on the final bytes; "hybrid" continues
with the honest scripted responder once a recording runs out (a diagnostic).

| Goal | First block on v27 (root) | Fix (section 2) | Rec | Hybrid |
|---|---|---|---|---|
| `t-108fbf1075` cola, halal, cheapest | The model's `dietary contains halal` names a field no listing shows; its restatement `dietary_needs eq halal` was only added beside it (package 3 conjunct), so the guessed row stayed unknown and refused every cart insertion of the cheapest eligible listing | 2.1 restated-field rebind | no_recording (x0.plan 13) | correct |
| `t-19e695ad40` multipack, plastic bottles, cheapest | The first two compiles sent `expected_quantities: {}`; that empty map became the protected quantity rule, so the later `{"multipack": 1}` was refused as a silent rewrite, and the kind "multipack" was refused because its quote says "multipacks". No item ever existed | 2.2 empty map, plural kind phrase | no_recording (x0.plan 13) | correct (identity question proves membership) |
| `t-3254025544` cola, single pack | `pack_type one_of [can, bottle]` from "one can or one bottle"; the store's value is "single", which the request states as "the single pack type": every listing failed | 2.3 value beside the field name | no_recording (x0.actor 12), correct listing carted | correct |
| `t-43bc201724` lollipops jar | A guessed `category eq "lollipops & hard candy"` stayed unknown, and the kind "lollipops" never proved membership in the aisle "Lollipops & Hard Candy" | 2.4 whole aisle label, request-named range | **correct** | correct |
| `t-4c419a2ae3` shirt, square neck | A model-invented required approval procedure quoting "Shirts for me, please" was asked twice after the runtime's options question; the message reserve then refused the purchase and the terminal act (review 5) | 2.5 no duty, no procedure | no_recording (x0.plan 30) | correct |
| `t-a38af7fbd2` cardigan, regular fit | `@category contains sweater` was unknown against "Women's Sweaters and Cardigans" (plural) | 2.4 plural in the category relation | **correct** | correct |
| `t-a9bf915ffc` hoodie, large, cheapest | The first intent was dropped (kind not a phrase of its quote); the code then derived the kind "something" from "I want something from sweatshirts and hoodies". No search chain matches "something", so the cheapest proof ("an optimum needs scoped observed inventory coverage") refused the carted cheapest listing | 2.4 the named range is the kind | **correct** | correct |
| `t-e0ee1dc390` shirt, basic | Later compiles set the cart projection's `sku_path` to its `id_path`; the carted line's key became (id, id), never the listing (id, ""), so the terminal act took the "extra" line out and re-carted it in a loop | 2.6 SKU slot equal to the id slot | no_recording (x0.actor 27), correct listing carted | stop: the replayed actor bodies are v27's own loop and remove the line again (recording artefact) |
| `t-fa3dff6e42` footwear, slip-on | A guessed `fall/winter footwear eq fall/winter footwear` stayed unknown; the intent (kind "footwear", `generic: true`) was refused ("a named product kind cannot become generic"), so no item kind existed | 2.4 whole aisle label, request-named range; 2.7 generic flag | no_recording (x0.plan 15), correct listing carted | correct |
| `t-fc0b16b797` prescription glasses, +/- 6.00, cheapest | `power_max_abs le 6.0` (invented field) stayed unknown beside its restatement `power lenses eq "+/- 6.00"` | 2.1 restated-field rebind | no_recording (x0.actor 22), cheapest listing carted | correct |
| `t-2f74bb051d` men's sneakers, round toe | Initial plan refused three times: `@stock gt 0` ("compared literal 0 is not stated") and a model-soft `durability contains "all-day wear"` that source strength hardened and the backstop then refused; an unstated minimum-price criterion would also have locked the criteria rule | 2.8 stock, soft unstated literal, unstated criterion | no_recording (x0.compile 2) | correct |
| `t-e622afe641` cardigan, polyester, before the 15th | Initial plan refused three times on `@delivery_by le "before the 15th"` ("before" is no upper-bound cue; review 6); the repair brief cited r3 instead of r5 (review 4) | 2.9 date bound, time literal; 2.10 repair brief | no_recording (x0.compile 2) | correct |

Every first block above is addressed; 11 of 12 complete in hybrid, 3 complete on the recording itself. The other 9 leave
their recording (`no_recording`) because the engine now accepts a body or takes a step that v27 refused; in 4 of them
(`3254`, `e0ee`, `fa3d`, `fc0b`) the correct listing is already in the trolley at that point. `t-e0ee` is the one
failure still stopping in hybrid, for the recording reason given in the table.

## 2. What changed (line numbers in the final bytes)

Every item is in X0's own mechanism (no monkeypatch, no wrapper), within D8, and keeps the "must stay" list.

### 2.1 A guessed field restated on the observed field (t-108f, t-fc0b, and t-6d94 on R18 run 3)

- `field_rebind` 7729-7732: a later compile that restates a request record under the same id, same quote, item,
  strength and source, on an observed field that shares a name word with the guessed one ("dietary"/"dietary_needs",
  "power_max_abs"/"power lenses") or that the quote itself names ("a solid table base"), with literals the quote
  states and that field holds (`eq`, `one_of`, `contains`), replaces the never-observed record. The guessed field must
  be shown by no opened listing and the new one must be observed (the R18 one-rebind conditions, unchanged).
- The value-holder rebind (a guessed field whose stated value exactly one observed field holds) moved from
  `normalize_real_output` into `fold_observed_shape` 6687-6694, so an installed record that later compact patches omit
  is rebound too ("colour" for "color"; t-b47d on R18 run 3); `field_rebind` accepts a fold onto `@category`
  (7721), which `field_is_observed` never reports.
- The wrong attribute still fails: "not halal", "not +/- 6.00" stay `False` (the negation check is unchanged).

### 2.2 No item from an empty map, and a plural kind phrase (t-19e6)

- `normalize_real_output` 6573-6574: an empty `expected_quantities` map states no rule and is dropped, so it can no
  longer become the protected quantity rule that refuses the first real map. A quantity above one must still be
  stated, and a changed non-empty map is still a protected rule.
- `DecisionEvidence.compile` 2164: the item kind must occur in its quote up to plural ("multipack" in "multipacks";
  `_literal_in`), not only as an exact phrase.

### 2.3 A value the request states beside the field's name (t-3254)

- `fold_observed_shape` 6740-6747: when no value of an `eq`/`one_of` record is observed in its field, and the request
  sentence holding the quote names exactly one observed, unnegated value immediately before the field's name ("the
  single pack type"), that value is the record's (`eq single`). The C2 rival check (2.11) skips the row's own id.

### 2.4 Aisle labels and ranges (t-43bc, t-a38a, t-a9bf, t-fa3d, and t-b47d on R19 run 1)

- `_category_relation` 212-215: a one-word containment folds the aisle's plural ("sweater" in "Women's Sweaters and
  Cardigans"); a `one_of` row proves when one value's words are all words of the aisle. Still prove-only: absence
  never refutes.
- `fold_category_value` 6662-6675: a guessed category field (`_CATEGORY_KEYS`) whose `one_of` values are words of the
  quote and of an opened aisle becomes `@category one_of`; a guessed field whose value is a whole opened aisle label
  ("lollipops & hard candy", "fall/winter footwear") becomes `@category eq` that label.
- `fold_membership_contains` 7244: a fold of an installed guessed field (`gender eq women` to `@category contains
  women`) is no longer dropped as the category rule when the kind contains the word; a model's own kind row still is.
- `ledger_requested_kind` 6464: "something/anything from (the) X (range)" names X, never "something" (the code-derived
  kind of t-a9bf, which no search chain could match).
- `member` 2679-2682 with `_request_ranges` 234-237: a listing whose aisle label the request itself names as the
  range it wants ("I want something from the lollipops & hard candy range", "Fall/winter footwear is the category") is
  a member of an item whose kind words are inside that label, when each qualifier is the listing's observed value or
  words of the label. An aisle containing "accessor" never proves membership; a request without such a phrase, a kind
  outside the label, or a qualifier the listing does not hold stays unresolved.

### 2.5 A request quote that states no duty is no procedure (t-4c41, review follow-up 5)

- `normalize_real_output` 6556-6557, `_DUTY_CUE` 3226: a model procedure quoting the request is not installed when its
  quote carries no duty word (ask, tell, confirm, check, approval, before, after, which, picked, …). Over every
  recorded procedure body the new drops are quotes stating the wanted item or the ranking ("Shirts for me, please",
  "I want a cola", "Dining room sets for me", "Among those that fit, the cheapest one gets the lead role") and "the
  books have to balance"; limits, the decline rule and stated conditions were already never procedures. The code
  ledger still installs a required approval for any approval sentence the request states (R18 procedure backstop),
  and the message reserve is unchanged.

### 2.6 A cart SKU slot that is the id slot (t-e0ee)

- `normalize_real_output` 6516-6517: a cart projection or cost quote whose `sku_path` equals its `id_path` names no
  variant; the slot is unbound like an empty one, so the carted line is the listing itself.

### 2.7 A named kind is never generic (t-fa3d)

- `DecisionEvidence.compile` 2166-2167: `generic: true` on a named kind folds to `false` instead of refusing the
  intent section. Membership still needs a proof (a generic kind would have proved any listing; the fold only
  narrows).

### 2.8 Stock, a model-soft unstated literal and an unstated minimum-price criterion (t-2f74)

- `normalize_real_output` 6488: `@stock gt 0` with a stock quote is the boolean stock requirement.
- `_ledger_backstop` 7272, 7298-7300, 7309-7310, 7325: a record the model sent `hard: false` whose compared literal
  the request never states is dropped instead of being hardened and then refused. A hard record of an unstated literal
  is still refused; a soft record of a stated literal is still installed hard (package 3 source strength). The
  code-side clause ledger still flags a requirement-bearing sentence that loses its only owner.
- `normalize_objective` 7204: a minimum-price criterion that no request word states is never installed (before:
  only never re-installed over an established empty rule). This is the R18 objective backstop's "no goal without an
  objective acquires one".

### 2.9 "before" as a date bound and an ordering of an observed time literal (t-e622, review follow-up 6)

- `_ledger_backstop` 7314-7315: for a field whose name says date, delivery, arrival, shipping, dispatch or due,
  "before"/"by" in the stated text is the upper bound (`le`/`lt`). Any other field keeps the old cue list ("before"
  against a screen size is still refused).
- `fold_observed_shape` 6708-6715: an `le`/`lt` record whose literal is no measure but exactly one field's observed
  value ("@delivery_by le before the 15th" against "arrives by") becomes that field's equality; "not before the 15th"
  fails. The record is marked runtime-hardened, so its failure never alone proves a decline.

### 2.10 The repair brief cites the failed row by id (review follow-up 4)

- `_repair_brief` 9617-9623: the cited record is found by `error.cited_id` in the previous output (normalisation may
  have dropped rows before the index was counted), and the brief's field path carries that row's index.

### 2.11 C2: a cross-clause swap is refused (review follow-up 1)

- `_ledger_backstop` 7303-7307: a value outside its quote (the D8 C2 path) is refused when the quote itself states a
  competing literal: another number, or another value compared for that field by another record or observed on an
  opened listing ("size 10 item" for 8; "red item" for green when red is compared or observed). Unit, polarity and
  direction checks are unchanged.

### 2.12 C3: an uncovered exclusion sentence stays a debt (review follow-up 2)

- `compile_semantics` 4196-4198 and 4209-4212, `_ledger_backstop` 7346, `_EXCLUDE_CUE` 3225: when the advisory model
  clause ledger leaves part of a sentence uncovered and that sentence excludes a choice ("Do not choose striped.",
  "never pick", "avoid", "except", "cross off"), the sentence is requirement-bearing for the code-side ledger: the
  plan is incomplete until a requirement's quote or literal owns it. Stock sentences are not counted (the stock
  backstop owns them). The model ledger itself stays advisory (no refusal, no latch).

### 2.13 Kind fold: a kind's own "and" is a set (review follow-up 3)

- `_kind_fold` 223-231 (callers 2678, 3647): "and" in a kind folds only when the kind copies the aisle's wording
  ("sweatshirts and hoodies" for "Sweatshirts and Hoodies"); "table and chairs" no longer proves "Tables & Chairs".
  "or" and an aisle's own "&"/"and" fold as before.

### 2.14 Room (code D8 made dead)

- `compile_semantics` (v27 4186-4190): the separate check of a restated model clause ledger is removed. Under D8 C3 an
  invalid ledger is noted and not adopted by the general path below it, with the same effect.
- `_rank_values` (v27 1636-1639): never called.

## 3. Real-output corpora against v27 (same harness, same corpus)

Recording-only is the R19 gate's serving with no scripted repair (pessimistic: an engine that accepts what the recording
engine refused leaves its recording). Hybrid is a diagnostic: the recording, then the honest scripted responder
(optimistic). Run 6 recording-only is v27's own paid run replayed (v27 reproduces it 30/30).

| Corpus | v27 | Final | Gained / lost | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|---:|
| **Run 6 on its own recording (recording only)** | **18/30** | **19/30** | +3 (`43bc`, `a38a`, `a9bf`) / -2 (`6fd2`, `9dd8`, both `no_recording` with a correct listing carted) | 0 | 0 |
| Recorded, all 150 X0 episodes (recording only) | 57/150 | **65/150** | +10 / -2 (the two run-6 losses above) | 0 | 0 |
| Hybrid, 150 | 93/150 | **130/150** | +37 / -0 | 0 | 0 |
| of which run 6 hybrid | 18/30 | 29/30 | +11 / -0 (only `e0ee` stops) | 0 | 0 |
| Honest 30 public goals | 30/30 | 30/30 | 0 / 0 | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 83 correct, 339 safe stops | 83, 339 safe stops | 0 / 0 | 0 | 0 |
| Adversarial actor (129) | 129 correct | 129 correct | 0 / 0 | 0 | 0 |
| R19 mixed worlds (10 tasks) | 10/10 | 10/10 | 0 / 0 | 0 | 0 |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`) | 286 passed | **286 passed**: no regression group, no wrong act | | 0 | 0 |
| F2 near-twins (review sweeps): ghost id in every model cart or buy, 8 worlds | 0 bad | 0 bad (150 orders and 29 declines, all correct) | | 0 | 0 |
| F2 near-twins: every hard requirement dropped, 90 | 6 correct, 84 stops | 6 correct, 84 stops | | 0 | 0 |

Per recorded run (recording only, then hybrid; correct out of episodes, v27 → final):

| Run | Episodes | Recording only | Hybrid | `no_recording` |
|---|---:|---:|---:|---:|
| R18 run2-five | 10 | 2 → 2 | 7 → 8 | 8 → 8 |
| R18 run3-x0 | 30 | 10 → 14 | 19 → 25 | 17 → 16 |
| R19 run1-baseline | 30 | 12 → 13 | 20 → 27 | 16 → 16 |
| R19 run2-x0-p1 | 10 | 5 → 5 | 9 → 10 | 4 → 5 |
| R19 run3-x0-v25-30 | 30 | 5 → 7 | 13 → 21 | 16 → 16 |
| R19 run5-x0v26-x1v22-10 | 10 | 5 → 5 | 7 → 10 | 3 → 5 |
| **R19 run6-x0v27-x2v2-30** | 30 | **18 → 19** | 18 → 29 | 0 → 11 |

- Gained, recording only: R18 run3 `4818`, `6d94`, `9dd8`, `fc0b`; run1 `b47d`; run3 `2f74`, `e0ee`; run6 `43bc`,
  `a38a`, `a9bf`.
- Lost, recording only: run6 `t-6fd2a792df` and `t-9dd842ad5e`, both v27-correct on their own recording. Both end
  `no_recording` with a correct listing in the trolley, and both are correct in hybrid. `6fd2`: with the SKU slot
  unbound (2.6) the carted line keys as the listing, so the work order differs from v27's at step 17 (message before
  cart view) and the next recorded body answers a different state. `9dd8` ("something from the fall/winter footwear
  range"): the request-named range (2.4) proves membership at once, so the two recorded identity questions are never
  asked and the engine carts the correct boots four steps earlier than the recording.
- No wrong order and no wrong decline on any corpus or sweep.

## 4. Tests

Whole `tests/` directory of the scratch tree in source mode (`PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`), **every test file in its own pytest process** (180
files; `x0p4/t/run.py`). Package 3's shards let a file that puts the checkout's `tests/` on `sys.path`
(`test_six_candidate_r17_reserve_requests.py`) or an earlier import decide which engine later files loaded; one process
per file removes that, and it is how the 8 `test_mixed_v2_remediation.py` failures the last record missed are counted
here. The same runner on v27 (a copy of the tree with the v27 bytes, `x0p4/tree27`) is the reference.

| | v27 (same runner) | Final |
|---|---:|---:|
| Collected | 28,795 | 28,869 |
| Passed | 28,738 | 28,811 |
| Failed | 11 | 12 |
| Errors | 46 | 46 |

Every failing node on the final bytes:

- **Scratch-tree build/delivery artefacts, 49, the identical node set on v27** (package 2's list):
  `test_independent_build` 19 errors, `test_six_candidate_build` 11 errors, `test_review_candidate_build` 8 errors
  and 3 failures (`test_delivered_review_filename_runs_actual_entrypoint_offline[single_precision|multi_optimizer|mixed_adaptive]`),
  `test_wesley_delivery` 8 errors.
- **D8 C3, also failing on v27 (8):** `test_mixed_v2_remediation.py::test_omitted_tail_and_unsupported_target_explain_real_evidence`
  and `::test_request_coverage_cannot_omit_meaningful_operator[<]`, `[>]`, `[=]`, `[|]`, `[&]`, `[+]`, `[-]`. They
  expect `apply()` to raise on an uncovered or invalid model clause ledger. They cannot pass together with the
  approved R19-T11 (`test_mixed_semantic_update.py::test_whole_request_ledger_rejects_unread_tail_and_unresolved_blocks`),
  which requires that the same shape ("Buy one red item. Do not choose striped." with a ledger covering only the first
  sentence) is *not* refused. Transform 1 below.
- **Identity (1):** `test_six_candidate_r19_x0_package3.py::test_identity_is_v27` (v28). Transform 2 below.

Passing groups of note on the final bytes: the real-output gate 286, the adversarial actor 132, the R19 mixed worlds
34, X0 packages 1-3 and the package-3 review companions (56, 21, 61 + the identity node, 3), `test_mixed_semantic_update.py`
33 (with R19-T11 and R19-T12), the R18 real-output replay corpus 2,756.

**New file** `tests/test_six_candidate_r19_x0_package4.py`, 74 tests, all pass: a positive case and a conservative
twin for each item of section 2 (the twins keep the refusal, the unknown or the unresolved membership: an unobserved
or unrelated field, a literal the quote does not state, a hard unstated literal, a non-date field, a numeric ordering,
a request naming no range, an Accessories aisle, a kind outside the label, a qualifier the listing lacks, a non-
category field, two holders of a value, a real SKU slot, `gt 1` stock, a ranked request's criterion, a duty quote,
an owned exclusion and a stock sentence, a copied "and"), the recorded run-6 completions (`43bc`, `a38a`, `a9bf`) and
six recorded divergences that never order wrong.

## 5. Proposed test transforms (existing tests not edited; old and new text exact, the new text run on the final bytes)

1. `tests/test_mixed_v2_remediation.py`, 8 nodes (D8 class B, C3: the model clause ledger is advisory, no refusal and
   no latch; package 4 keeps an uncovered exclusion as a code-side debt, which the new text pins). Same ruling as
   R19-T11.
   - Old (lines 26-30):
     ```python
         with pytest.raises(ValueError,match='uncovered'):
             value.apply({'clauses':[{'quote':'Buy one red item.','kind':'hard','targets':['requested-color']}]},1)
         with pytest.raises(ValueError,match='valid|targets|source quote'):
             value.apply({'clauses':[{'quote':query,'kind':'hard','targets':['fabricated-rule']}]},1)
         assert not value.clauses
     ```
   - New:
     ```python
         value.apply({'clauses':[{'quote':'Buy one red item.','kind':'hard','targets':['requested-color']}]},1)
         assert not value.clauses and value.ledger_unowned==['Do not select stripes.'] and value.plan['requirements_complete'] is False
         value.apply({'clauses':[{'quote':query,'kind':'hard','targets':['fabricated-rule']}]},1)
         assert not value.clauses and any('model clause ledger not adopted' in note and 'invalid quoted span or target' in note for note in value.advisory_diagnostics)
     ```
   - Old (lines 231-232):
     ```python
         with pytest.raises(ValueError,match='uncovered'):
             value.apply({'clauses':[{'quote':query[:-2],'kind':'hard','targets':['requested-color']}]},1)
     ```
   - New:
     ```python
         value.apply({'clauses':[{'quote':query[:-2],'kind':'hard','targets':['requested-color']}]},1)
         assert not value.clauses and any('model clause ledger not adopted' in note and 'uncovered' in note for note in value.advisory_diagnostics)
     ```
   (the omitted operator is still detected and the ledger still not adopted; only the refusal is gone, which D8 removed.)
2. `tests/test_six_candidate_r19_x0_package3.py::test_identity_is_v27` (identity bump; the package-4 file pins v28).
   - Old (line 58): `    assert x0.IMPLEMENTATION_ID == 'mixed_adaptive.orchestrator.v27'`
   - New: `    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 27`

## 6. Not done, and why

- **`t-e0ee` still stops in hybrid.** The root (the SKU slot) is fixed, but the replay serves v27's recorded actor
  replies from its own put/take loop, and they remove the code-carted line again. Nothing offline measures it
  further; it needs real output.
- **The C2 colour swap with nothing to compare.** "Buy one red item for me, my old one was green" with `color eq green`
  quoting "red item" is still accepted when no other record compares a colour and no opened listing shows one: without
  a vocabulary, "red" is not known to be a value of that field. Once a listing shows a colour, or another record
  compares one, the swap is refused (test twin). The number swap is refused outright.
- **C3 is sentence-granular.** A clause-granular first version also counted "I don't want anything that's still
  waiting in the wings" (owned by the stock record quoting the rest of its sentence) and lost R18 run2 `t-9bcd` and
  `t-4c41` in hybrid, so the debt follows the code-side ledger's sentences. "…, and it has to be cotton" inside an
  otherwise owned sentence is still invisible to code (as on v26 and v27).
- **Empty quantity map throughout.** On R19 run1 and two other recordings of `t-19e6` every compile sends
  `expected_quantities: {}`; with no item the engine cannot buy. A code default of one item would cross the R18
  quantity backstop's "a quantity above one must be stated" only by inference from absent text, and a missed count
  ("two multipacks") would become a wrong order, so it is not added.
- **Hybrid stops left (20 of 150):** mostly the honest responder's own put/take work after a code commit
  (`t-52bd`), shopper-reply conditions that stay latched (`t-cfa0`), and runs whose first compile never names an item.
  None is a refusal of a correct listing that a D8 relaxation would remove safely.
- **The runtime's "options" question.** `schedule_observed_question` (protected AST) still spends one message on an
  advisory "options" question in several goals (`3254`, `4c41`, `a38a`, `a9bf`, `e0ee`). With the invented procedure
  gone it no longer exhausts the reserve in any recorded episode; the protected function is unchanged.

## 7. Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p4/`)

- `eng/X0-v27.py` (base) and `eng/X0-p4a.py` … `X0-p4j.py` (variants; `X0-p4j.py` = final), `p4.diff` (SHA-256
  `e901d2f6…`).
- `h/` (the package-3 harness pointed at this tree: `orx.py`, `ablate.py`, `advactor.py`, `mixed.py`, `gate.sh`);
  results in `res/` (`X0-v27.*`, `X0-p4j.*`, `mixed-*`, `advall-*`, `similarity-p4j.json`, `c2_probe.txt`).
- `probe/d27/` (instrumented v27 replays of the 12 run-6 failures), `probe/d4a/`, `probe/d4b/` (the same on the
  variants), `probe/f2_drop_sweep.py`, `probe/f2_ghost_sweep.py`, `probe/c2_probe.py` (the review's probes pointed at
  these bytes), `tools/` (`diag.py`, `summ.py`, `calls.py`, `cmp.py`, `table.py`, `similar.py`, `procq.py`).
- Tests: `t/run.py`, `t/agg.py`; per-file junit and logs in `t/p4j/` (final) and `t/base27/` (v27, tree copy
  `tree27/`); totals `t/p4j.agg`, `t/base27.agg`.
- Similarity (`res/similarity-p4j.json`): 18 new or changed functions, none identical after normalisation to a function
  of `alternate.py`, `x2.py` or `forks/venus/dist/agent.py` (checked at every size, not only 25+ nodes); 6 new string
  constants of 60 characters or more, none shared with them.
- Structured summary: [`x0-package4.json`](x0-package4.json).
