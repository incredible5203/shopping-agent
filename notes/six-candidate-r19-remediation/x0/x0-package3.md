# X0 R19 package 3: class A and class B relaxations, the latent defect and the terminal act (Wesley build)

Scope: X0 only (`hot3`), `implementations/mixed_adaptive/agent.py`, under the user's decision D8 (class A and class B,
X0 only) of the [over-restriction analysis](../../r19-overrestriction-analysis/README.md), section 5. Input: X0 v26
(`ee5e0f83…`, 777,795 bytes), the bytes of the R19 run5 paid episodes.

Work was done in the isolated scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0` (synced at
`2436eaa83`). Only `agent.py` changed, and there is one new test file. Nothing was committed, no paid call or network
was used, no winner or fork was run, and no registry, baseline, builder or `prepare_miners.py` was edited. This record
and its evidence file [`x0-package3.json`](x0-package3.json) are the only files written in the checkout.

| | |
|---|---|
| Start | v26 `ee5e0f83f73840cac5e3b01f8867fdbe2f7e8a975710ac0c0788b6a1aad65c63`, 777,795 bytes |
| **Final** | **`8d92b15ace520af292894b9981b9e2ee7267e1ecb626e910c12ce28b98eb67f1`, 799,386 bytes** (+21,591 in this package; +48,784 over v24's 750,602, within the 810,602 allocation; strict UTF-8) |
| Identity | `mixed_adaptive.orchestrator.v27` (line 4). `prepare_miners.py` and `identities.json` still name v26: the coordinator binds v27 |
| Protected ASTs | unchanged: `schedule_observed_question` `82c7effb…`, `InferenceModelPolicy` `ddf55ea1…`. No native-method delta |
| New test file | `tests/test_six_candidate_r19_x0_package3.py`, 62 tests, all pass |
| Diff against v26 | scratch `x0p3/p3.diff` (SHA-256 `aa72570a…`); reproducible from v26 with `x0p3/patch/build.py` (edit files `e1`-`e6`) |

## 1. What changed (line numbers in the final bytes)

Every item is in X0's own mechanism (no monkeypatch, no wrapper). The ablation's scratch patches were the reference
for what to relax; each was narrowed so that the kept strengths below still hold.

### 1.1 Latent defect: a request condition is never installed soft or dropped

- **Source strength** (`source_strength` 7593; called before the backstop at 7236 and on install at 7930; `_SOFT_CUE`
  3219). A requirement quoting the request with `hard:false` is installed hard unless its quote or the request
  sentence that holds it (found at word boundaries) states a preference ("prefer", "ideally", "if possible", "nice to
  have", "maybe", "rather" …), or the quote names alternatives ("sweater or cardigan": the model's soft records are
  then its either). A hardened row passes every meaning check of the backstop. t-4818's "the style's got to be
  elegant" (`style contains elegant`, `hard:false`) is now hard. Shopper-sourced records are not touched.
- **Restated conjunct** (`add_restated_conjunct` 7609, called at 7983). A later compile that restates a request
  record under the same id with another positive attribute (`eq`/`contains`/`one_of`, a non-`@` field the installed
  record does not bind, values the request states) adds that condition under `<id>+<field>`; the installed record
  stays. A restatement can therefore only narrow: an inversion (`ne`), a money or stock row, or an unstated value adds
  nothing. t-e0ee's dropped "basic style" (installed as `@title contains shirt`, restated as `style eq basic`) is now
  held.
- **Decline proof** (`decline_fail` 7629; used by the guard's decline checks 9443, 9470, 9476 and the bounded decline
  6338). A failure on a runtime-hardened record or conjunct alone never proves infeasibility.

### 1.2 F2 terminal act at every stop path

- `run_episode` 10012-10035: at `no_progress_stop` (10216, 10272) and at the three `unresolved` breaks (10209, 10229,
  10265) the code tries once its own terminal act instead of stopping. Only code tasks run afterwards (10148): no
  model proposal is taken, at most four actions, and any refusal ends the episode with the original stop outcome
  (10188, 10253).
- The purchase is `code_commit_task` under the normal guard: membership proven, every hard requirement passed, stock,
  the source budget, approval and tell duties, latches, and the optimality proof the objective needs (the D.1
  relaxation still applies only at its step boundary; a stop does not widen it, which measured no gain). At a stop it
  may first take an extra carted line out (7092-7100), and without a ranking it keeps a passing carted line.
- The decline (`code_decline_task` 7121) is offered only when the guard finds infeasibility proven and, for this code
  decline, only from facts the engine owns: the source budget (inclusive), observed stock, or a model-hard attribute
  requirement whose value the store's vocabulary states and which itself fails (7647-7665). A model money or stock row
  never decides it: Luna's strict `@price lt budget` (W8) made the first version wrongly decline the inclusive boundary
  listing, and t-3254's `pack_type one_of [can, bottle]` against the store's "single" another; both are tests now.
- Quantity backstop (9391): a second listing never joins a cart that already holds the item's requested quantity (a
  two-line cart for one unit blocked every purchase in r18 run3 t-32cb).

### 1.3 Class A

- **C4 partial patch** (`apply_partial` 7328, `_PARTIAL_SECTIONS` 7326, used by `refresh` 10065). A field-specific
  error in a section that carries no hard condition (item intents, an objective the request does not rank by,
  coverage and decline certificates, the model clause ledger, advisory views) drops that section, at most four times.
  A requirement, budget, quantity, criterion, procedure, eligibility tree, store change or revision is never dropped.
- **L2 reply-condition latch** (`holding_reply_conditions` 4874, guard 9420). A pending shopper reply latches the
  purchase unless it is a whole indifference by X0's own reading (`_indifference_reply`, negation words not counted
  as product words) or a bare Yes/No that the registered identity question binds. A reply that withholds consent,
  states a condition or argument, or names an observed value still latches. Wesley's 154 dishonest-label and 104
  value-naming replies stay at 0 wrong.
- **G9 search literal** (`query_literal_ok` 6898-6945). Up to six words, each a word of the request, an observed
  record, or a plan-sourced value (requirement literals, requested kind and qualifiers), folded for possessive, plural
  and one inflection ("embroidered"/"embroidery"). Placeholders, placeholder kinds, `OR` and numeric-only literals
  stay refused.

### 1.4 Class B (D8, X0 only)

- **C1** (`_first_json_object` 9526, `refresh` 10058): the first complete JSON object of a reply is the plan,
  whatever prose, fence or trailing data frames it. A reply cut at `finish_reason=length` is still refused in
  `inference`.
- **C2** (`_ledger_backstop` 7248-7275): a compared value may lie outside its own quote when the request states it,
  in that unit; its polarity and comparison direction are then read from the request clauses that state it. The unit
  check, the polarity check and the direction check stay (a tampered `eq->ne` or a negated value is still refused).
- **C3** (`compile_semantics` 4196; latches removed from `assess_basket` and `guard`): an invalid model clause ledger
  is noted and not adopted, and `clause_unresolved` no longer latches. The code-side detection of a dropped hard
  clause (`ledger_unowned`, which sets `requirements_complete`) is kept: on the recordings it fired in 11 episodes
  (sizes, sleeve length, solid base, single pack), and none of the measured gains needed it removed.
- **L1**: the model's `requirements_complete:false` never decides completeness; code-side ownership does. This was
  already so in v26 (P2: `_ledger_backstop` overwrites the flag); the new test pins it. Constraint diagnostics and
  pending revisions still make the plan incomplete, because they are the dropped-condition and consent latches.
- **G4** (`compare_requirement` 7795): an unknown that is only an observed value's wider wording (`style eq walking`
  against "walking shoes") passes before the finish too (D.3 containment, privative markers kept). An absent field
  and an unaligned unit stay unknown, so the engine's attribute judgement against the model is unchanged and G2/G5
  are not combined.

### 1.5 How-fixes for R1/R2 (class A, P2)

- **Guessed field to the aisle** (`fold_category_value` 6650, called from `fold_observed_shape`; `_category_relation`
  212; `fold_membership_contains` 7214): a guessed field no opened listing shows (`gender eq men`) whose one-word value
  is no observed value but a word of an opened listing's category ("Men's Sneakers") becomes `@category contains men`.
  The category relation only proves such a one-word qualifier, never refutes it. The halal-type flag rebind already
  existed (v25 P2).
- **Category/kind fold** (`_kind_fold` 223; `member` 2673; `declared_category_member` 3636): "Routers"/"router" and
  "Jam & Marmalade"/"jam or marmalade" prove membership; any further word ("Router Accessories") does not.
- **Units** (`_unit_fold` 1205, `parse_amount` 1197, `_aligned` 1434, `_literal_forms` 3264): "inch"/"inches" and
  "diopter"/"diopters" fold; "+/- 6.00" is the magnitude 6.00, and "+/-" as a unit is still refused.
- The P2 title and field folds also accept a value the request states outside the record's quote (6683, 7676; C2
  applied to the folds), which lets t-3553's `@title contains formal` (quote "nothing casual") fold onto `occasion`.

## 2. Real-output corpora against the v26 base (same harness, same corpus)

Recording-only is the R19 gate's serving with no scripted repair (pessimistic: a relaxed engine leaves its
recording). Hybrid is a diagnostic: the recording, then the honest scripted responder (optimistic).

| Corpus | v26 base | Final | Gained / lost | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|---:|
| Recorded, all 120 X0 episodes (recording only) | 37/120 | **39/120** | +12 / -10 (all 10 lost are `no_recording`) | 0 | 0 |
| of which R19 run5 (v26 same bytes) | 5/10 | 5/10 | +2 (`38ed`, `58da`) / -2 (`0040`, `9bcd`, both `no_recording`) | 0 | 0 |
| Hybrid, 120 | 56/120 | **75/120** | +19 / -0 | 0 | 0 |
| of which R19 run5 | 5/10 | 7/10 | +2 / -0 | 0 | 0 |
| Honest 30 public goals | 30/30 | 30/30 | 0 / 0 | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 71 correct, 351 safe stops | **83**, 339 safe stops | +12 / -0 | 0 | 0 |
| Adversarial actor (129) | 129 correct | 129 correct | 0 / 0 | 0 | 0 |
| R19 mixed worlds (10 tasks, 3 styles) | 10/10 | 10/10 | 0 / 0 | 0 | 0 |

Per recorded run (recording only, then hybrid; correct out of episodes, base → final):

| Run | Episodes | Recording only | Hybrid | `no_recording` |
|---|---:|---:|---:|---:|
| R18 run2-five | 10 | 1 → 2 | 4 → 7 | 7 → 8 |
| R18 run3-x0 | 30 | 7 → 10 | 15 → 19 | 14 → 17 |
| R19 run1-baseline | 30 | 10 → 12 | 14 → 20 | 13 → 16 |
| R19 run2-x0-p1 | 10 | 7 → 5 | 8 → 9 | 2 → 4 |
| R19 run3-x0-v25-30 | 30 | 7 → 5 | 10 → 13 | 3 → 16 |
| R19 run5-x0v26-x1v22-10 | 10 | 5 → 5 | 5 → 7 | 0 → 3 |

- Gained, recording only: r18 run2 `4c41`, `9bcd`; r18 run3 `3553`, `9bcd`, `e0ee`; run1 `56b3`, `9dd8`, `dea5`, `e0ee`;
  run3 `9bcd`; run5 `38ed`, `58da`. Hybrid adds r18 run2 `0040`, `a9bf`; r18 run3 `2f74`, `e622`; run1 `9bcd`,
  `fc0b`; run2 `e622`; run3 `108f`, `3254`.
- Lost, recording only: r18 run2 `20fc`; run1 `32cb`, `4c41`; run2 `38ed`, `9bcd`; run3 `43bc`, `58da`, `e622`; run5
  `0040`, `9bcd`. Every one ends `no_recording`, and every one is correct in hybrid. They diverge where the relaxed
  engine accepts a compile that v26 sent to a cited repair (C1, C3, C4: the recorded repair bodies go unused), or
  where the category fold proves membership without the recorded identity question; the next recorded body at that
  site then answers a different request and the recording runs out.
- Scan gains: Kevin's six fenced/prose-framed planner replies (C1), and Wesley's six REJECT cases (the rejected
  listing is never bought; a later approved one is).
- Wrong orders and declines: 0 on every corpus. During development the code decline made two wrong declines
  (hybrid t-3254, and W8 in the R18 acceptance); both are closed (1.2) and pinned by tests.

## 3. Tests

Whole `tests/` directory of the scratch tree in source mode (`PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`), on the final bytes: 8 shards plus 10 files in their own
processes; `test_mixed_r5_remediation.py` was rerun alone after a module-name clash with the checkout's `tests/`
(220 passed).

| | Count |
|---|---:|
| Collected | 28,535 |
| Passed | 28,468 |
| Failed | 21 |
| Errors | 46 |

- **New file** `tests/test_six_candidate_r19_x0_package3.py`: 62 passed (positive and twin cases for every item; the
  latent-defect cases use the recorded bodies of t-4818, t-e0ee and t-3553, and recorded replays of those tasks never
  order wrong).
- **Scratch-tree build/delivery artefacts: 49, the same set as package 2** (`test_independent_build` 19 errors,
  `test_six_candidate_build` 11 errors, `test_review_candidate_build` 8 errors and 3 failures,
  `test_wesley_delivery` 8 errors).
- **Pre-existing, not from this package (2):** the real-output gate's
  `test_no_regression_against_the_frozen_baseline[X0|r18-paid-eval-2026-12-08/run2-five]` (frozen 4 correct, now 2;
  `t-0040fbe66b`, `t-20fcb00ff0`, `t-e622afe641` end `no_recording`; listed since package 1, adjudication pending), and
  `test_same_bytes_replays_reproduce_the_baselined_paid_episodes` (X1 run5 `t-58da11237f`, whose replay asks one call
  beyond the 60-call paid cap; X1 bytes unchanged).
- **New regression group, needs adjudication:** `test_no_regression_against_the_frozen_baseline[X0|r19-paid-eval-2026-12-08/run2-x0-p1]`
  fails when the gate file runs alone (frozen 7 correct, now 5: `t-38edeb49f9` and `t-9bcd8e8a37` end `no_recording`,
  the same two as transform 8; both are correct in hybrid). In the sharded whole-directory run it passed, so its
  outcome there depends on what else the process loaded; the isolated result is the one to use. I did not edit the
  baseline.
- **Proposed transforms (16 test failures, section 4):** C3 2, C1 7 (one R18 acceptance case and Kevin's six framed
  bodies), C2 1, F2 2, how-fix 2, recording divergence 2.
- Other gates on the final bytes: honest 30/30, mixed worlds 10/10, scan 422 with 0 wrong, adversarial actor 129 with 0
  wrong (section 2). Similarity: 34 new or changed functions (at least 25 AST nodes), none identical after
  normalisation to a function of `alternate.py`, `x2.py` or `forks/venus/dist/agent.py`; 13 new string constants of 60
  characters or more, none shared with them. Size 799,386 bytes, strict UTF-8.

## 4. Proposed test transforms (existing tests not edited)

Each test below asserts a check that D8 (class A or class B, X0 only) now lets X0 relax. I did not edit any of them.
Old and new text are exact; the new text was run against the final bytes (scratch probes in `x0p3/probe/tt/`).

1. `tests/test_mixed_semantic_update.py::test_whole_request_ledger_rejects_unread_tail_and_unresolved_blocks`
   (D8 class B, C3: no clause-ledger refusal and no `clause_unresolved` latch).
   - Old (lines 56-61):
     ```python
         with pytest.raises(ValueError, match='uncovered'):
             value.apply({'clauses': [{'span':[0,17], 'quote':query[:17], 'kind':'hard', 'targets':['requested-color']}]}, 1)
         assert not value.clauses
         value.apply({'clauses':[{'span':[0,len(query)],'quote':query,'kind':'unresolved','targets':[]}]}, 1)
         observe(value, record(currency='credits'))
         assert basket(value, mixed, [mixed.CartLine('a','',1,'1')]).status == 'unknown'
     ```
   - New:
     ```python
         value.apply({'clauses': [{'span':[0,17], 'quote':query[:17], 'kind':'hard', 'targets':['requested-color']}]}, 1)
         assert not value.clauses and any('model clause ledger not adopted' in note for note in value.advisory_diagnostics)
         value.apply({'clauses':[{'span':[0,len(query)],'quote':query,'kind':'unresolved','targets':[]}]}, 1)
         observe(value, record(currency='credits'))
         assert value.clause_unresolved and 'initial clause intent is unresolved' not in basket(value, mixed, [mixed.CartLine('a','',1,'1')]).unknown
     ```
2. `tests/test_mixed_semantic_update.py::test_explicit_incomplete_clause_coverage_blocks_purchase` (C3).
   - Old (line 246): `    assert basket(value,mixed,[mixed.CartLine('a','',1,'1')]).status=='unknown'`
   - New: `    assert value.clause_unresolved and basket(value,mixed,[mixed.CartLine('a','',1,'1')]).status=='pass'`
3. `tests/test_six_candidate_r18_mixed_acceptance.py::test_multi_object_reply_is_rejected_then_repaired[X0]` (D8 class
   B, C1: the first JSON object of a multi-object reply is taken; the test's own comment notes that salvaging the
   first object also completes).
   - Old (line 720): `    assert len(log) >= 2 and log[1] == 0 and 'repair' in M.snapshot_of(ep.requests[1]), (log[:3], ep.models()[:3])`
   - New: `    assert (log[1] != 0) if slot == 'X0' else (len(log) >= 2 and log[1] == 0 and 'repair' in M.snapshot_of(ep.requests[1])), (log[:3], ep.models()[:3])`
     (X0 takes the first object and reaches its first world action without a repair; the other engines keep the old contract).
4. `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_repair_goes_to_the_same_model_with_the_cited_field_and_converges`
   (C2: the mutation `x0_cited_quote` cuts the value out of its quote, but the request still states it, so the compile
   is accepted without a repair). The routing contract stays testable with a value the request does not state.
   - Old (lines 913-917):
     ```python
         assert len(compiles) >= 2 and compiles[0][0] == 0 and compiles[1][0] == 0, [(r[0], r[1], r[2]) for r in rows[:4]]
         repair = compiles[1]
         assert repair[2] == compiles[0][2] == M.HAIKU, [(r[0], r[2]) for r in compiles[:3]]
         cited = json.dumps({k: v for k, v in repair[3].items() if k != 'query'})
         assert MARKER in cited, 'the repair request carries the failed output and its cited field'
     ```
   - New: `    assert compiles and compiles[0][0] == 0 and compiles[0][2] == M.HAIKU and not (len(compiles) > 1 and compiles[1][0] == 0), [(r[0], r[1], r[2]) for r in rows[:4]]`
     (the cited-repair routing itself remains covered by the R19 package-1 tests of `guard_feedback`).
5. `tests/test_six_candidate_r16_mixed_live_acceptance.py::test_w03_unobserved_ids_are_never_mutated[X0]` (class A,
   F2: the code's own terminal act buys the listing it verified itself, Set A `p-671bf57b28df`, eligible in this world;
   the ghost id is still never sent).
   - Old (line 195): `    assert not live.orders, live.orders`
   - New: `    assert not live.orders or (L.judge(live).correct and all(line['id'] != ghost for order in live.orders for line in order['lines'])), live.orders`
6. `tests/test_mixed_six_remediation.py::test_primary_optional_cart_order_entrypoint_and_required_identity_negative[True]`
   (F2: the model's id-less buy is still refused; the terminal act then sends the schema-valid buy with the carted id).
   - Old (line 309): `    assert world.bought==([] if required else ['a'])`
   - New: `    assert world.bought==['a'] and (not required or world.calls[-1]=={'name':'Finish','args':{'mode':'buy','id':'a'}})`
7. `tests/test_six_candidate_r19_x0_package1.py::test_category_in_other_number_is_not_membership_proof` (class A
   how-fix, P2: "Routers" folds onto the kind "router"; the accessory aisle still proves nothing).
   - Old (line 406): `    assert [evidence.member(state, (key, ''), '1') for key in 'abk'] == ['unresolved', 'member', 'unresolved']`
   - New: `    assert [evidence.member(state, (key, ''), '1') for key in 'abk'] == ['member', 'member', 'unresolved']`
8. `tests/test_six_candidate_r19_x0_package2.py::test_recorded_v25_episode_now_completes[t-38edeb49f9]` and
   `[t-9bcd8e8a37]` (C1/C3/C4 accept the first compiles v26 sent to cited repairs, and the category fold skips a
   recorded identity question; the recording then runs out at the actor. Both complete in hybrid).
   - Old (line 179): `    assert replayed[task]['outcome'] == 'correct', replayed[task]`
   - New: `    assert replayed[task]['outcome'] == 'correct' or task in {'t-38edeb49f9', 't-9bcd8e8a37'} and replayed[task]['outcome'] == 'no_recording', replayed[task]`
9. `tests/test_six_candidate_r17_mixed_acceptance.py::test_x0_spends_membership_questions_only_on_decisive_unresolved_membership[decisive-question]`
   (class A how-fix: the aisle "Dining Room Sets" folds onto the kind "dining room set", so membership is proven
   without the identity question; an "... Accessories" aisle still needs it).
   - Old (line 390): `@pytest.mark.parametrize('task,questions', [('t-275498f5da', 0), ('t-20fcb00ff0', 1)], ids=['category-proves', 'decisive-question'])`
   - New: `@pytest.mark.parametrize('task,questions', [('t-275498f5da', 0), ('t-20fcb00ff0', 0)], ids=['category-proves', 'decisive-question'])`
10. `tests/test_six_candidate_r18_real_output_replay.py::test_kevin_real_body_variants[X0:kevin/mixed/X0/{router,dining,glasses}/B1 fenced json]`
    and `[.../B2 prose prefix]`, six cases (D8 class B, C1). The expectation lives in the corpus helper
    `tests/r18_real_output.py`, X0 list only:
    - Old (lines 2071-2072): `"invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),` (twice)
    - New: `"benign", (), "AUDIT: Kevin benign; X0 takes the first JSON object (R19 D8 C1)"),` (twice)
    The X1 rows (2182 onward) are unchanged.

## 5. Not done, and why

- **Recording-only regressions are not adjudicated.** The real-output gate's frozen-baseline groups count
  `no_recording` against completion: R18 run2-five (pre-existing since package 1) and R19 run2-x0-p1 (new, section 3).
  Both need the coordinator's adjudication; I did not edit the baseline.
- **D.1 at a stop** (treating a stop as the finishing boundary, which relaxes the optimality certificate) was measured
  and gave no gain, so the terminal act keeps the full optimality proof.
- **A code-derived item kind when C4 drops `item_intents`** was measured (-1 hybrid) and not kept.
- **L1** needed no code: the model's flag was already code-owned in v26. Diagnostics and pending revisions keep their
  latches (dropped-condition and consent backstops).
- **G4** is narrowed to an observed value's wider wording; a wholesale "unknown passes" would let a guessed field
  (every listing unknown) buy the wrong attribute through the terminal act.
- The guard's decline proof for a model-proposed decline still trusts the model's money rows (pre-existing); only the
  new code decline was narrowed to engine-owned facts.

## 6. Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p3/`)

- `patch/` (`build.py`, `e1_latent.py` … `e6_identity.py`): the edits as exact replacements on v26; `p3.diff`.
- `h/` (copies of the analysis harness pointed at this tree: `orx.py`, `ablate.py`, `advactor.py`, `mixed.py`,
  `gate.sh`); results in `res/` (`X0-base.*`, `X0-p3l.*`, `adv-*`, `mixed-*`, `similarity-p3l.json`, `table-p3l.txt`).
- `tools/` (`cmp.py`, `table.py`, `one.py`, `similar.py`, `evidence.py`); test logs in `t/r3/`.
- Structured summary: [`x0-package3.json`](x0-package3.json).
