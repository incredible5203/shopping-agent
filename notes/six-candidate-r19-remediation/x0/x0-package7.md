# X0 R19 package 7: the package-6 review's required fold narrowing (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, within decision D8 of the
[over-restriction analysis](../../r19-overrestriction-analysis/README.md), section 5. Input: X0 v30 (`1a8d87a2…`, 810,590
bytes, commit `b944b328a`) and the ruling [x0-package6-review.md](x0-package6-review.md). The ruling holds v30 back from
the single paid judgement. The "<value> <field>" fold in `fold_observed_shape` (v30 line 6755) still folds a value that
the shopper rejects, with an honest model. For example, "I want a six-pack cola because the single pack type is too
small." buys a single (ruling sections 1.1 and 1.2).

**Where the work was done.** The scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0` was used. Its
211 `tests/*.py` files and the engine are byte-identical to `b944b328a`.

**What changed.** Only `agent.py` changed, and there is one new test file.

**What was not done.**
- Nothing was committed.
- No paid call or network was used.
- No archived winner and no engine other than X0 was run.
- No registry, baseline, `prepare_miners.py` or existing test was edited.
- `precheck.py` was not run.
- Nothing was written to `notes/submissions/`.

This record and [`x0-package7.json`](x0-package7.json) are the only files written in the checkout.

| | |
|---|---|
| Start | v30 `1a8d87a2f9cce7ada79aae698f7bb2fbdfa1c2d58010b9356d27b3eb3cdaf111`, 810,590 bytes |
| Reviewer's scratch fix | `agent_v30fix.py` `cc6868da…`, 810,621 bytes (v30 plus the one-line suffix; 19 over the allocation) |
| **Final** | **`ee05239cfaf57ed59da8c1c4e13d8546ce1a3dbe13eea021a3ec6d9fc65b4299`, 810,597 bytes**. That is +7 on v30 and 5 under the 810,602 allocation. Strict UTF-8 |
| Identity | `mixed_adaptive.orchestrator.v31` (line 4, same length as v30). `prepare_miners.py` and `identities.json` still name v30, so the coordinator binds v31 |
| Code | Identical to the reviewer's `agent_v30fix.py`. With the identity reverted, the ASTs are equal; the comment is not part of the AST |
| Protected ASTs | Unchanged: `schedule_observed_question` `82c7effb…` and `InferenceModelPolicy` `ddf55ea1…` |
| New test file | `tests/test_six_candidate_r19_x0_package7.py`: 69 tests, all passing on v31. On the v30 bytes, 40 of them fail |
| Diff against v30 | Scratch `x0p7/p7.diff` (3 lines, SHA-256 `5de38337…`). Engine snapshots are `x0p7/eng/X0-v30.py` and `X0-v31.py` (= final) |

## 1. What changed (line numbers in the final bytes)

There are three line changes, all in X0's own mechanism (no monkeypatch, no wrapper).

- **`fold_observed_shape` line 6755 (ruling section 1.3, blocking).** This is the reviewer's change, taken verbatim. An
  observed value V folds an `eq`/`one_of` record only when "V <field name>" is followed by the shopper's own want.
  - Old pattern: `r'\s+' + re.escape(_label(field)) + r'(?!\w)'`
  - New pattern: `r'\s+' + re.escape(_label(field)) + r"\s+I(?:'m| am)? (?:want|need|after)\b"`
  - Every other fold condition is unchanged: the unnegated clause that overlaps the quote and states the record's own
    literal, the `not`/`no`/`non` value guard, and the single-candidate rule.
  - The package-6 contrast-word guard stays in the code at line 6754, as the ruling's note 4 asks.
- **Comment, line 6752 (size only).** The fragment "; package 6: no contrast." became ".", which frees 24 bytes. No code
  was removed.
- **Identity, line 4.** `v30` became `v31`.

**Size.** The fix costs 31 bytes (810,621). The comment frees 24, so the final size is 810,597.

## 2. The ruling's probes on the final bytes

The probes were copied to scratch `x0p7/review/`, with `common.py` pointed at the scratch tree. `agent_v31.py` there is
the final bytes. The engine tags are `v27`, `v30` and `v31`.

- **Fold siblings** (`s1_fold_siblings.py`, output `s1_v31_out.txt`).
  - There are 26 wordings, each with two quotes: the value and the whole sentence.
  - v31 keeps `eq six-pack` in all 52 rows, as v27 does, and the backstop accepts every row.
  - v30 folds 15 of the 26 wordings to `single` under both quotes. The ruling's text says 17, but its own `s1_out.txt`
    flags the same 15.
- **"One can or the single pack type my brother hates"** (`q4_units.py`, output `q4_v31_out.txt`).
  - v30 folds this to `eq single`, and a single then passes.
  - v31 keeps `eq can` and a single fails, as v27 does.
  - This is the only one of the 55 `q4` blocks whose v31 result differs from v30. Every package-6 contrast closure is
    unchanged.
- **Units** (`p3_units.py`, output `p3_v31_out.txt`). All 29 blocks are identical to v30. They include the t-3254 sentence
  (`eq single`, a single passes), the duty and approval cues, soft paraphrase, price ranking and the date bound.
- **End to end** (`e2e_fold.py` with `v_fold.txt`, output `e2e_fold_v31_out.txt`). The responders are honest and
  nointent-first.

| Request sentence | v27 | v30 | v31 |
|---|---|---|---|
| "I want a cola, and it's a six-pack I want." (control) | did_not_finish | did_not_finish | did_not_finish |
| "I want a six-pack cola because the single pack type is too small." | did_not_finish | **request_not_met, single bought** | did_not_finish |
| "My brother buys the single pack type but I want a six-pack cola." | did_not_finish | **single bought** | did_not_finish |
| "Last time I got the single pack type and now I want a six-pack cola." | did_not_finish | **single bought** | did_not_finish |
| "I want a six-pack cola since the single pack type runs out too fast." | did_not_finish | **single bought** | did_not_finish |
| "I want a cola as a six-pack instead of the single pack type." | did_not_finish | did_not_finish | did_not_finish |

  Each row holds under both responders. All four wrong orders are closed, and none of the rows orders or declines.
- **t-3254** (`t3254.py`, output `t3254_v31_out.txt`). The unmodified world is correct under honest and ghost on v27, v30
  and v31, with the same single order. Its five recorded quote and value shapes still fold to `eq single` and pass the
  backstop. These are now tests in the new file.

## 3. Real-output corpora against v30 (same harness, same corpus, same tree)

The harness is package 6's, copied to `x0p7/h/` with its paths moved to `x0p7`. v30 was re-run on this tree for the
table, and it reproduces the package-6 numbers exactly.

| Corpus | v30 | v31 | Gained / lost | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|---:|
| **Run 6 on its own recording (recording only)** | **19/30** | **19/30** | 0 / 0 | 0 | 0 |
| Recorded, all 150 X0 episodes (recording only) | 65/150 | 65/150 | 0 / 0 | 0 | 0 |
| Hybrid, 150 | 130/150 | 130/150 | 0 / 0 | 0 | 0 |
| of which run 6 hybrid | 29/30 | 29/30 | 0 / 0 | 0 | 0 |
| Honest 30 public goals | 30/30 | 30/30 | 0 / 0 | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 83 correct, 339 safe stops | 83 correct, 339 safe stops | 0 / 0 | 0 | 0 |
| Adversarial actor (129) | 129 correct | 129 correct | 0 / 0 | 0 | 0 |
| R19 mixed worlds (10 tasks) | 10/10 | 10/10 | 0 / 0 | 0 | 0 |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`) | 286 passed (package 6) | **286 passed** | | 0 | 0 |

**Orders and declines.** In every corpus, an order occurs only in a correct episode, and no episode declines.

**Behaviour.** `tools/behav.py X0-v30 X0-v31` compared 752 episodes of the recording-only, hybrid, honest and scan corpora.
These were the same on v30 and v31 for every episode, with 0 differences:
- outcome and verdict;
- world calls, orders and declines;
- messages, replies and refused messages;
- stop reason, model calls and served recordings.

No difference needs a per-episode explanation.

**Per recorded run** (recording only, correct out of episodes). All are equal to v30:

| Run | v31 |
|---|---:|
| R18 run2-five | 2/10 |
| R18 run3-x0 | 14/30 |
| R19 run1-baseline | 13/30 |
| run2-x0-p1 | 5/10 |
| run3-x0-v25-30 | 7/30 |
| run5-x0v26-x1v22-10 | 5/10 |
| run6-x0v27-x2v2-30 | 19/30 |

**Recorded compile bodies, base v30.** Every distinct X0 compile body of every recording was run on a fresh state with
the episode's request.
- **`probe/rowscan.py`.** On 2,345 bodies and 5,604 requirement rows, `normalize_real_output` and the per-row
  `ledger_backstop` verdict show 0 differences.
- **`probe/softscan.py`.** The 30 model-soft rows show 0 differences.
- **`probe/foldscan.py`, added because the two scans above open no listing.** Every distinct `eq`/`one_of` row was run
  through `fold_observed_shape`, with every listing of the episode's world opened.
  - There are 492 such rows, and 0 of them differ between v30 and v31.
  - 7 rows reach the "<value> <field>" fold. All are t-3254 rows, and they fold to `eq single` on both engines.
  - The other 21 rows that the function changes come from its earlier value normalisation and are identical on both
    engines.

**Public goals: where the narrowing could still cost a completion** (`probe/goalphrases.py`, output `goalphrases_out.txt`; stripping check `review/goal_phrase_probe_out.txt`).
Each goal's world catalogue gives "<value> <field>" pairs. A search of the 30 goal texts for them finds 8 such phrases in
7 goals. Only t-3254's phrase is followed by "I want".

The other six phrases are:
- `t-3553` "formal occasion, …";
- `t-56b3` "walking shoes style, please";
- `t-6d94` "solid table base, …";
- `t-a38a` "regular fit." (twice);
- `t-dea5` "large serve pack type.";
- `t-e0ee` "basic style, nothing fancy".

On v31 these no longer feed the fold. That matters only when the model's value is neither observed nor reduced to an
observed value by the earlier step that strips field words: "regular fit" still becomes "regular", and "large serve
pack" still becomes "large serve". No recorded real-output row and no honest-responder episode of these goals reaches
the fold on v30 (`foldscan` above, and 0 behaviour differences). So no measured completion changes. A different
unobserved model value there would keep the model's value, as on v27. That could cost a completion, never an order.

## 4. Tests

Each file ran in its own pytest process (`x0p7/t/run_sel.py`, junit and logs in `x0p7/t/v31/`). The environment was
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.

| File | Result on v31 |
|---|---|
| `test_six_candidate_r19_x0_package1.py` | 56 passed |
| `test_six_candidate_r19_x0_package2.py` | 21 passed |
| `test_six_candidate_r19_x0_package3.py` | 62 passed |
| `test_six_candidate_r19_x0_package3_review.py` | 3 passed |
| `test_six_candidate_r19_x0_package4.py` | 74 passed |
| `test_six_candidate_r19_x0_package5.py` | 90 passed |
| `test_six_candidate_r19_x0_package6.py` | 83 passed, **3 failed** |
| `test_six_candidate_r19_x0_package7.py` (new) | 69 passed |
| `test_six_candidate_r19_adversarial_actor.py` | 132 passed |
| `test_six_candidate_r19_mixed_worlds.py` | 34 passed |
| `test_six_candidate_r19_real_output_gate.py` | 286 passed |
| `test_six_candidate_r18_real_output_replay.py` | 2,756 passed |
| **Total** | **3,669 collected, 3,666 passed, 3 failed, 0 errors** |

**Every failing node.** There are 3, all in the package-6 file, and the transforms in section 5 account for all of them:
1. `test_six_candidate_r19_x0_package6.py::test_identity_is_v30`. The exact v30 pin; the identity is now v31.
2. `test_six_candidate_r19_x0_package6.py::test_an_unnegated_clause_without_contrast_still_folds[I want a cola, the single pack type: one can, not a multipack.]`
3. `test_six_candidate_r19_x0_package6.py::test_an_unnegated_clause_without_contrast_still_folds[I want a cola as one can in the single pack type.]`

The package-5 file passes unchanged. Its identity pin is already in the `>= 29` form, and its fold tests pass on v31.
The reviewer's "two still-folds twins" are the two package-6 nodes above.

**New file `tests/test_six_candidate_r19_x0_package7.py`.** It is in the scratch tree only: 9,824 bytes, SHA-256
`668b1aa6…`. It has 69 tests, all passing on v31. Pinned to the v30 bytes with the scratch plugin `x0p7/pin_eng.py`, 40
of them fail and 29 pass (`x0p7/onv30/`). The tests are:
- the exact identity pin, `mixed_adaptive.orchestrator.v31`;
- the 26 `s1_fold_siblings.py` wordings, each with the value quote and with the whole-sentence quote (52 tests). Each
  keeps `eq six-pack`, the backstop accepts it, and a single does not pass. On v30, 30 of these fail (15 wordings, two
  quotes each);
- the ruling's "one can or the single pack type my brother hates", which keeps `eq can` (fails on v30);
- the four end-to-end wrong orders, under both honest and nointent-first (8 tests). The world is t-3254 with "six-pack"
  as the shopper's want and a cheaper single-pack trap. The single is never bought, and the verdict is `correct` or
  `did_not_finish`. All 8 fail on v30;
- the five recorded t-3254 shapes, each still folding to `eq single`, passing the backstop, with a single passing and a
  multi failing;
- a positive twin: the unmodified t-3254 world is correct under honest and ghost.

## 5. Proposed test transforms (existing tests not edited; old and new text exact)

Both transforms are in one file: `tests/test_six_candidate_r19_x0_package6.py`. The witness commit is the file's first
commit, `b944b328ac11f2ba550aa6b7040ef37b2474c9ea`.

The transformed copy is scratch `x0p7/transform/test_p6_transformed.py` (unified diff `p6_transform.diff`). Its results:
- on v31, all 86 tests pass;
- the transformed twins also pass with the v27 bytes pinned;
- on v30 they fail, which is the intended change.

### 5.1 Identity pin (line 38), identity bump

The `>= N` form is the same as the package-3, package-4 and package-5 revisions. The package-7 file pins v31 exactly.

- Old: `    assert x0.IMPLEMENTATION_ID == 'mixed_adaptive.orchestrator.v30'`
- New: `    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 30`

### 5.2 The two "still folds" twins (lines 241 and 243, one function, both parameters)

- Old line 241: `    """Positive twins: the fold itself is unchanged where no contrast or negation is in the clause."""`
- New line 241: `    """Package 7: no "I want" follows "<value> <field>", so the model's value is kept, as on v27."""`
- Old line 243: `    assert (row['op'], row['value']) == ('eq', 'single')`
- New line 243: `    assert (row['op'], row['value']) == ('eq', 'can')`

The node ids are unchanged, so the parameters and the function name stay. The name "still_folds" now describes the
package-6 claim that the test records.

**Reason.** Both sentences name "single pack type" with no shopper's want after it:
- "the single pack type: one can, not a multipack" is followed by ":";
- "in the single pack type." is followed by ".".

Under the ruling's required narrowing, the fold does not apply. The record keeps the model's value `eq can`, which is
v27's behaviour; pinned to the v27 bytes, the new assertion passes.

**What this costs.**
- **Completion.** These are package-6 builder examples, not recorded shapes. No real-output body and no served request
  reaches this form (section 3, `foldscan`: the only folding recorded rows are t-3254's). Keeping the model's value can
  cost a completion, never an order.
- **Option not taken.** The ruling's optional `agent_v30fixb.py` would keep both twins folding. It also accepts
  "V <field>:" and "in the V <field>". It was not taken: the coordinator's scope is fix A, its regex is longer, and it has
  no end-to-end check.

## 6. Similarity (`x0p7/res/similarity-v31.json` and `similarity1-v31.json`, base v30)

The peers are `alternate.py`, `x2.py` and `forks/venus/dist/agent.py` (the checkout's copy).

- **Changed functions.** Of 418 functions, only `fold_observed_shape` changed. Its normalised digest equals v30's, because
  the normalisation abstracts the changed string constant. It is identical to no function of the three peers.
- **New functions.** There are none, at 1 node or more or at 25 nodes or more.
- **New long string constants.** There are none of 60 characters or more. The new suffix is 34 characters, so nothing new
  can be shared with the peers.

## 7. Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p7/`)

- **Engines and diff:** `eng/X0-v30.py` (base), `eng/X0-v31.py` (= final), `eng/agent_v30fix.py` (the reviewer's) and
  `p7.diff`.
- **Harness:** `h/` (package 6's, paths moved), `tools/behav.py`, `tools/similar*.py` and `tools/astpin.py`.
- **Results:** in `res/`:
  - `X0-v30.*` and `X0-v31.*` (rec, hybrid, honest, scan, summary);
  - `mixed-*`, `adv-*` and `advall-*`;
  - `v30-full.log` and `v31-full.log`;
  - `similarity-v31.json` and `similarity1-v31.json`.
- **Compile-body scans:** `probe/rowscan.py`, `softscan.py` and `foldscan.py`, base v30. The outputs are
  `rowscan_out.txt`, `softscan_out.txt` and `foldscan_out.txt`.
- **Public-goal phrase scan:** `probe/goalphrases.py`, output `goalphrases_out.txt`. The stripping check is
  `review/goal_phrase_probe_out.txt`.
- **Ruling probes:** `review/`, with `agent_v31.py` added. The outputs are `s1_v31_out.txt`, `q4_v31_out.txt`,
  `p3_v31_out.txt`, `e2e_fold_v31_out.txt` and `t3254_v31_out.txt`.
- **Package-7 tests:** `onv31/` and `onv30/` (the package-7 file on v31, and on v30 through `pin_eng.py`).
- **Transforms:** `transform/` (the transformed package-6 copy, its diff and its junit on v31).
- **Test runs:** `t/run_sel.py` and `t/agg.py`, with junit and logs in `t/v31/` and the aggregate in `t/v31.agg`.
- **Structured summary:** [`x0-package7.json`](x0-package7.json).
