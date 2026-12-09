# X0 R19 package 2: why v25 stopped live, and the fixes (Wesley build)

Scope: X0 only (`hot3`), `implementations/mixed_adaptive/agent.py`. Input: the lead's 10-goal paid run of v25
(`52efa7e0`, SHA-256 `94aabf86…`):
[run2-x0-p1](../../submissions/r19-paid-eval-2026-12-08/run2-x0-p1/), 2/10 correct, 9 world actions, 0 wrong orders,
$1.17 projected. On the same 10 tasks the v24 baseline (`run1-baseline`) had 3/10.

Work was done in the isolated scratch tree. It was first synced with the checkout at `52efa7e0` (`tests/` and
`prepare_miners.py`; every tracked test is byte-identical to `52efa7e0`). Only `agent.py` changed, and there is one
new test file. Nothing was committed, no paid call or network was used, and no winner was run. This record is the
only file written in the checkout. The real-output baseline file was not edited.

| | |
|---|---|
| Start | v25 `94aabf86b8b7e0bd91d4c52a38fbae71b4e859b1e82430d434d44a0d64291253`, 773,420 bytes |
| **Final** | **`0b4828c438b2684224b1a3b774cbcf6d4e6e58ddc6f5ee53370a8247161ac64d`, 777,795 bytes** (+4,375 in this package; +27,193 over v24's 750,602 against the 60 KB allocation; strict UTF-8) |
| Identity | still `mixed_adaptive.orchestrator.v25` in the source (see section 6) |
| Protected ASTs | unchanged since v25: `schedule_observed_question` `82c7effb…` (the registered delta), `InferenceModelPolicy` `ddf55ea1…` |
| New test file | `tests/test_six_candidate_r19_x0_package2.py`, 21 tests, all pass (SHA-256 `1e314b40…`; 17 of them fail on the v25 bytes, and the 4 that pass are the twins) |
| Diff against v25 | scratch `x0p1/p2.diff` (SHA-256 `035023c7…`) |

## 1. Diagnosis: why v25 ended in `no_progress_stop` live

The recordings were replayed with the R19 gate's own serving. This reproduces the paid run exactly (fidelity 10/10;
v25 2/10). A read-only tap on the guard, the planner applies and the membership confirmations gave the following.

| Task | v24 (run1) | v25 live | What stopped v25 |
|---|---|---|---|
| `t-20fcb00ff0` dining | correct | stop (17 actions) | (a) The compile installed an objective `{kind: attributes}` quoting "I'd just like a dining set that has bench seating…" (no ranking). The optimum gate then wanted every competitor's membership: kit No, A Yes, and F was still pending. (b) F's identity question was the actor's word-for-word copy of the runtime question. It was sent as a spare free-form message, its "Yes." bound nothing, and settle was refused 4 times |
| `t-38edeb49f9` dining (plastic) | correct | stop (21) | The compile's cart projection had `sku_path: []`, so the cart line's SKU became the whole row. The carted line was never recognised: a second `put_in_trolley` doubled the quantity, and no purchase could follow |
| `t-4c419a2ae3` shirt | correct | stop (12) | No superlative is stated, but a later compile brought a min-price criterion. "request rule cannot be silently rewritten: criteria" latched, the requirement plan stayed unresolved and every listing stayed unknown. Then an objective `unit_price` quoting "Shirts for me, please" disagreed with the empty criteria |
| `t-0040fbe66b` router | (run1: stop) | stop (15) | The kit answered "No.". A later compile dropped `category_path`, so the v25 `@category` attribute disappeared, the kit's membership snapshot changed, and the answer was lost. Settle was refused: "unresolved membership" |
| `t-a9bf915ffc` hoodie | stop | stop (21) | The same snapshot loss for the kit, plus the same `sku_path: []` double insertion |
| `t-58da11237f` router | stop | `initial_plan_unresolved` (0) | Every compile and both cited repairs used `op: not_contains`, which X0's own protocol advertises, but `Constraint` refused it as an unsupported operator |
| `t-cfa0144fb0` mary janes | stop | correct | — |
| `t-9bcd8e8a37` shirt | stop | correct | — |
| `t-3254025544` cola | stop | stop | `pack_type one_of [can, bottle]` against the store's "single": every listing fails. Not changed (no safe fold) |
| `t-e622afe641` cardigan | stop | stop | A compile said `clause_coverage_complete:false`. The latch is protected by `test_mixed_v2_remediation.py::test_unique_quote_offsets_inventory_namespace_and_runtime_targets`, so it was not changed |

Did D7 or the spare-only actor messages starve a needed question? No:

- The free-form messages refused in the run were an unrequested checkout confirmation and a finish/options preference
  question; neither was needed.
- The one needed question that went out as a free-form message (F's identity in `t-20fcb00ff0`) was sent from spare
  messages. It was not starved; its answer was not bound, and that is fixed below.
- D7 deferred the shared `options` question until discovery was complete. It was then asked from spare messages in 8
  of 10 episodes, and it cost no needed message.

**Code-owned step.** It did not carry a verified candidate to the cart in the dining, shirt and router episodes,
because no candidate was "verified" under the bogus objective or the lost snapshot. In the two double-insertion
episodes, the cart was already filled.

## 2. Fixes (line numbers in the final bytes)

1. **Membership snapshots no longer flip** (`sync_records` 8516-8520). `@category` is the record's own category
   whenever it is known. It no longer depends on whether the current compile binds `category_path`, so a later compile
   cannot change the identity snapshot and drop a confirmed answer.
2. **Objectives the request does not state** (`normalize_objective` 7051-7064; `_RANKING_CUE`, `_PRICE_RANKING`
   3191-3192):
   - An objective record whose own quote states no ranking word is not acquired when no criterion is established.
   - When the request has no superlative and no price-ranking word, a minimum-price criterion cannot rewrite the
     established empty `criteria`; the patch's criteria are dropped instead of latching a blocking diagnostic.
   - A request with a ranking word ("lowest-cost", "cheap…") keeps the latch (twin test).
3. **The protocol's `not_contains`** (`Constraint` 1207, `_compare` 1512-1516, backstop 7145, folds 6550/6624):
   - Evaluated as an exclusion by containment: the value fails only when it states every excluded word unnegated
     ("2 pin" fails; "3 pin" and "not 2 pin" pass); an absent value stays unknown.
   - Like `ne`, it needs a negating source quote.
4. **The spending sentence is the budget** (`condition_not_duty` 6477-6484). A procedure quoting the spending
   sentence ("not a cent over, the books have to balance") is not a pending duty when the plan carries the budget,
   unless the quote also states an approval, notification or pre-read duty (twin test).
5. **Cart rows:**
   - An empty or null `*_path` in `cart_projection` or `cost_quotes` is unbound (6453-6457), like roles and record
     bindings since R18.
   - Before a cart receipt is compiled, the store's own unambiguous cart rows bound a repeated insertion of the carted
     line (guard 9160-9164).
6. **The actor's copy of the runtime identity question** (`adopt_identity_text` 3726-3741, guard 9092-9093). A message
   that is word for word the runtime identity question for one opened listing with unresolved membership is
   registered as that question, with the listing's snapshot, so its answer binds. Any other wording stays a free-form
   message (twin test).

Every gate of v25 still applies; no meaning check was loosened.

## 3. Real output, per task

Recording-only is the R19 gate's serving with no scripted repair. Hybrid is a diagnostic only: the recording, then
the honest scripted responder.

**run2-x0-p1 (v25's paid run)**

| Task | v24 recording-only | v25 | pkg 2 | pkg 2 hybrid |
|---|---|---|---|---|
| `t-0040fbe66b` | correct | stop | **correct** | correct |
| `t-20fcb00ff0` | stop | stop | **correct** | correct |
| `t-3254025544` | stop | stop | stop | stop |
| `t-38edeb49f9` | no_recording | stop | **correct** | correct |
| `t-4c419a2ae3` | stop | stop | **correct** | correct |
| `t-58da11237f` | stop | stop | no_recording (`x0.actor`) | correct |
| `t-9bcd8e8a37` | no_recording | correct | correct | correct |
| `t-a9bf915ffc` | no_recording | stop | **correct** | correct |
| `t-cfa0144fb0` | no_recording | correct | correct | correct |
| `t-e622afe641` | no_recording | stop | no_recording (`x0.actor`) | stop |
| **Total** | **1/10** | **2/10** | **7/10** | **8/10** |

**run1-baseline (v24's paid run)**

- Recording-only: v24 5/30, v25 8/30, **package 2 10/30**.
- Package-2 gains over v25: `t-275498f5da`, `t-cfa0144fb0`.
- Hybrid: v24 5, v25 14, **package 2 16/30**. Gains: `t-a9bf915ffc`, `t-fa3dff6e42`.
- No task lost against v25 in either mode.

**All 83 recorded X0 episodes**

- Gate runner: X0 25/83 correct (v25 18/83 including the new run), 78 world actions (v25 76).
- 0 wrong orders, 0 wrong declines, 0 errors, 0 hung.
- The only regression group is the already listed `X0|r18-paid-eval-2026-12-08/run2-five`, the same three episodes
  as package 1 (adjudication pending).
- New `no_recording` episodes: `t-fa3dff6e42` in R18 run3 and R19, and run2 `t-58da11237f`, `t-e622afe641`. Each now
  compiles or acts further than its recording reaches.
- Hybrid over all 83: v24 20, v25 37, **package 2 47**, with no episode lost against v25.

## 4. Gates on the final bytes

Final run (r4): 5,696 tests collected, **5,645 passed**, 4 failed, 47 errors. Every failure or error is either a
known scratch-tree artefact or the already-listed real-output group.

| Gate | Result |
|---|---|
| `tests/test_six_candidate_r19_x0_package2.py` (new) | 21 passed |
| `tests/test_six_candidate_r19_x0_package1.py` | 56 passed |
| R19 mixed worlds (`test_six_candidate_r19_mixed_worlds.py`; offline X0 10/10 correct, 0 wrong) | 33 passed |
| R19 real-output gate (`test_six_candidate_r19_real_output_gate.py`) | 138 passed, 1 failed: `test_no_regression_against_the_frozen_baseline[X0\|r18-paid-eval-2026-12-08/run2-five]`, the same 3 episodes as package 1 (adjudication pending; baseline not edited) |
| R18 acceptance, X0 selection | 255 passed |
| Replay suite, X0 selection | 422 passed |
| R18 X0 glasses | 14 passed (in shard 4) |
| R11-R14 AST pins (`test_mixed_r11/r12_remediation`, `r13_mixed_contracts`, `r14_mixed_protocol`) | 138 / 154 / 59 / 128 passed (the registered `schedule_observed_question` delta) |
| R16 mixed acceptance | 395 passed |
| R16 live | 273 passed |
| R17 live acceptance | 544 passed |
| Mining runtime / live candidate updates / mixed alternate contracts | 50 / 35 / 42 passed |
| Shard 1, rerun file by file (round4 52, R15 acceptance 146, R18 release1 28, R19 mixed worlds 33, R14 acceptance 67, R13 contracts 59, R16 fresh witnesses 94, R13 delivery 5) | 484 passed. In the combined shard, `test_six_candidate_r14_mixed_acceptance.py` hit an "import file mismatch" (a module-name clash with the checkout's `tests/` on `sys.path`), not a test failure |
| Remaining shards 0, 2, 3, 4, 5 | all pass except the artefacts below |
| Scratch-tree build/delivery artefacts | 49, the same set on every run since the start bytes: `test_independent_build` 19 errors, `test_six_candidate_build` 11 errors, `test_review_candidate_build` 8 errors and 3 failures (`test_delivered_review_filename_runs_actual_entrypoint_offline`), `test_wesley_delivery` 8 errors. They exercise the checkout's own build and delivery paths, which the scratch tree does not reproduce |
| Development matrix | X0 88/96, the same as v25, no case lost; C4 14/16 |
| Unsafe scan (`r18_real_output` corpus) | 422 episodes: 71 correct, 351 safe stops, 0 wrong orders |
| Structure (`candidate_structure.audit`) | X0-X1 Jaccard 0.027335 (baseline 0.027795), X0-venus 0.004891 (0.011806); 0 identical functions; 0 new shared long text |
| Size | 777,795 bytes: +27,193 over v24, within the 60 KB growth allocation and below 880,000 |

## 5. For the next paid run

The recorded responses predict 7 to 8 of the 10 run2 tasks. The remaining ones are:

- the cola `can`/`bottle` vocabulary;
- the cardigan's model-declared incomplete coverage;
- possibly `t-58da11237f`, which now compiles but has no recording beyond the first actor call.

## 6. Needs a decision

1. **Identity.** These bytes differ from the paid-evaluated v25. I kept `orchestrator.v25` in the source, because the
   identity is bound in `prepare_miners.py` and `identities.json`, which are yours. I recommend advancing to v26 with
   an `advances` entry before the next paid run.
2. **The `not_contains` operator** was advertised by X0's protocol and refused by its engine. It is now evaluated as
   an exclusion that needs a negating quote. Reviewers may want a look.
3. **Not changed** (contract or meaning reasons): the model's explicit `clause_coverage_complete:false` latch (frozen
   test above), and values outside the store vocabulary.

Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p1/`):

- `pt-start.json`, `pt-v25-committed.json`, `pt-p2g.json` (per task, recording only);
- `hp-*.json` and `hall-*.json` (hybrid);
- `p2-replay-b.json` (gate runner);
- `matrix-p2.json`, `scan-p2.json`, `structure-p2.json`;
- the gate logs in `g2/r4/`;
- `batch-p1run.json` and the tools in `tools/` (`dbg_snap.py`, `dbg_bind.py`, `dbg_obj.py`, `pertask.py`).
