# X0 R19 package 6: the package-5 review's required kind-path fix, the anchored want and the contrast-word fold (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, within decision D8 of the
[over-restriction analysis](../../r19-overrestriction-analysis/README.md), section 5, with the "must stay" list of
[package 4](x0-package4.md). Input: X0 v29 (`06828c1f…`, 810,317 bytes, commit `e38fbf6ca`) and the ruling
[x0-package5-review.md](x0-package5-review.md). The ruling holds v29 back from the single paid judgement: the code-derived
kind (`ledger_requested_kind`) still turns a negated or conditional range want into the item's kind, and an honest model
whose first compile carries no `item_intents` then buys the "Router Parts" kit (ruling sections 1.1 and 1.2).

Work was done in the scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0`, synced at `e38fbf6ca`.
Only `agent.py` changed, and there is one new test file. Nothing was committed, no paid call or network was used, no
archived winner and no engine other than X0 was run, and no registry, baseline or `prepare_miners.py` was edited. The
checkout's `precheck.py` was not run. Nothing was written to `notes/submissions/`. This record and
[`x0-package6.json`](x0-package6.json) are the only files written in the checkout. The checkout moved to `32644ddcf`
(the ruling's record, notes only) during the build; its engine and tests are those of `e38fbf6ca`. The scratch tree's
`.git` links to the checkout's repository, so only read-only `git status` and `git log` were run there.

| | |
|---|---|
| Start | v29 `06828c1f369178fd8c107054a1777370ab088f7c777d72079b498fbfc5a86f5d`, 810,317 bytes |
| Reviewer's scratch fix | `agent_v29fix2.py` `22477a63…`, 810,452 bytes (v29 plus the three lines of the ruling's section 1.3) |
| **Final** | **`1a8d87a2f9cce7ada79aae698f7bb2fbdfa1c2d58010b9356d27b3eb3cdaf111`, 810,590 bytes** (+273 on v29; 12 under the 810,602 allocation; strict UTF-8) |
| Identity | `mixed_adaptive.orchestrator.v30` (line 4, same length as v29). `prepare_miners.py` and `identities.json` (`final`) still name v29: the coordinator binds v30 |
| Removed code | none (the change fits the allocation without freeing bytes) |
| Protected ASTs | unchanged: `schedule_observed_question` `82c7effb…`, `InferenceModelPolicy` `ddf55ea1…` |
| New test file | `tests/test_six_candidate_r19_x0_package6.py`, 86 tests, all pass on v30; 58 of them fail on v29 |
| Diff against v29 | scratch `x0p6/p6.diff` (SHA-256 `ff1f9f02…`); engine snapshots `x0p6/eng/X0-v29.py` and `X0-v30.py` (= final) |

## 1. What changed (line numbers in the final bytes)

Three functions changed, all in X0's own mechanism (no monkeypatch, no wrapper). Each narrows a v29 acceptance; nothing
new is accepted.

### 1.1 The code-derived kind and the anchored want (ruling sections 1.1-1.3, blocking), taken verbatim from `agent_v29fix2.py`

- `ledger_requested_kind` 6474-6475: a `_RANGE_WANT` match whose label `_request_ranges(query)` does not name is skipped,
  and the next pattern is tried. The kind path now applies the same clause test as the range proof, so "Not that I'm
  after anything from …", "Unless I need something from …", "If I need anything from …" and "I wouldn't say I need
  anything from …" no longer make "router parts" the kind. The fourth pattern then reads "anything"/"something", which
  is v27's kind on these requests.
- `_request_ranges` 241: a want counts only when nothing but a connective ("and", "so", "but", "also", "now", "plus")
  precedes "I" in its clause (text after the last `.`, `!`, `?`, `,` or `;`). This replaces v29's list of negation and
  condition words before the want, and also closes the other-speaker, habitual, hedged and reported forms on both paths:
  "My brother thinks I need …", "My wife says I need …", "When I need …", "Every time I want …", "Maybe I want …",
  "Even though I want …", "He told me: I want …", "Nobody said I want …", and a want inside quotation marks.
- `diff` against v29 shows exactly these three lines (241, 6474, 6475) besides the identity and section 1.2.
- Unchanged: the "X is the category" form, the `member` one-item rule, and the rule that an aisle whose label contains
  "accessor" never proves membership.

### 1.2 Contrast words in the "<value> <field>" fold (ruling section 2.2 and follow-up 3)

- `fold_observed_shape` 6754 (comment 6752): a request clause supplies the "<observed value> <field name>" fold only
  when it carries neither `_LEDGER_NEGATION` nor a contrast word:
  `\b(?:instead|rather|over|unlike|opposed|versus|than|place of|n(?:either|or|othing|one))\b` (case-insensitive). That
  covers "instead of", "rather than", "over", "unlike", "as opposed to", "versus", "other/more … than", "in place of",
  "neither"/"nor", "nothing" and "none". The test is local to the fold; `_LEDGER_NEGATION` itself is unchanged, so no
  other user of it moves.
- The ruling's four cases ("a cola as a six-pack instead of / rather than the single pack type", "a six-pack cola over
  the single pack type", "… and definitely nothing in the single pack type") keep `eq six-pack`, and a single pack fails,
  as on v27. So do "unlike … I had", "as opposed to", "versus", "in place of", "none of", "nor", "Instead of the single
  pack type I want …" and "Over the single pack type I'd pick …", with the quote either the value or the whole sentence.
- t-3254 still folds to `eq single` and passes the backstop for all five recorded shapes in the v29 record: "one can or
  one bottle", "one can or one bottle, not a multipack" (values `[can, bottle]` and `[one can, one bottle]`), "it's the
  single pack type I want: one can or one bottle, not a multipack.", and the whole sentence. Its folding clause ("and
  it's the single pack type I want: one can or one bottle") carries no contrast word.
- A false positive only withholds the fold. The model's value is then kept, which is v27's behaviour; it can cost a
  completion, never an order. Example: "it's the single pack type and nothing else: one can" would no longer fold.
  On every request any corpus serves, 76 clauses carry one of the new words without a negation, and none of them states
  a "<value> <field>" phrase: they are stock clauses ("nothing that's sold out"), "Nothing found?" and narrative clauses
  ("I'd rather sort the bottoms out now than …"). Scratch `x0p6/review/out6/goal_contrast_clauses.txt`.

### 1.3 Size

Item 1.1 costs 135 bytes (the reviewer's 810,452). Item 1.2 costs 138: 114 for the clause test and 24 for the comment.
No code was removed. The final size is 810,590, 12 bytes under the allocation.

## 2. The review's probes on the final bytes

The ruling's probes were copied to scratch `x0p6/review/`, with `common.py` pointed at the scratch tree and taking the
engine tags from `ENG`; `agent_v30.py` there is the final bytes.

### 2.1 End to end (`e2e2.py`, all of `v_kind*.txt` and `v_ctrl.txt` plus six more wordings; outputs `x0p6/review/e2e6/v_0*.out`)

World t-58da11237f plus the cheaper "Qidor Router Antenna Kit" in "Router Parts", judged by `r16_live_worlds.judge`.
`nointent-first` is the honest responder with `item_intents` removed from its first compile only (ruling section 1.2).

| Appended sentence | Responder | v29 | v30 |
|---|---|---|---|
| none (control) | nointent-first, nointent-first-blind, honest, aisle-blind, ghost | correct | correct |
| "Not that I'm after anything from …", "Unless I need something from …, ignore it.", "If I need anything from …, I will ask.", "I wouldn't say I need anything from …" | nointent-first, nointent-first-blind, nointent, nointent-blind, nointent-ghost | **request_not_met, kit bought** | did_not_finish |
| (the same four) | honest, aisle-blind, ghost | correct | correct |
| "My brother thinks I need something from …, but no.", "When I need something from …, I go to the shop." | nointent-first, nointent-first-blind, nointent, nointent-blind, nointent-ghost | **kit bought** | did_not_finish |
| (the same two) | aisle-blind | **kit bought** | correct |
| (the same two) | honest, ghost | did_not_finish | correct |
| "My wife says I need …", "Every time I want …, it's sold out.", "Maybe I want … later.", "Even though I want … too, that's for later." (extra) | the five no-intent responders | **kit bought** | did_not_finish |
| (the same four) | aisle-blind | **kit bought** | correct |
| (the same four) | honest, ghost | did_not_finish | correct |
| "I don't want anything from …", "My cousin got something from … last year.", "Router parts are the category I never buy." (`v_ctrl.txt`) | nointent-first, nointent-first-blind, honest, aisle-blind, ghost | correct | correct |

- Every wrong order is closed: 56 of the 112 rows bought the kit on v29, and none does on v30. The controls stay correct.
- `nointent` (every compile without intents) ends `did_not_finish` on the control and on `v_ctrl.txt` for both v29 and
  v30. It is not a recorded shape.
- Why `did_not_finish` with no intents. With no model intent, v30's code-derived kind on these requests is "anything" or
  "something", as on v27 (`x0p6/review/q1_ranges6_out.txt`). No listing is proved a member, so the engine stops without
  ordering. The ruling expects this ("v29 + 1.3: did_not_finish", v27 the same). Turning that kind into no kind could
  gain these completions, but it is outside this package's scope.

### 2.2 Units

- **Kind and ranges** (`q1_ranges6_out.txt`, the ruling's 47 phrasings). The negated, conditional, other-speaker,
  habitual, hedged, quoted and reported forms name no range on v30, and none derives the kind "router parts".
  - Still named on v30, as on v29: the ruling's follow-up 1 boundary forms with a trailing qualifier ("… next month, not
    now", "… for my brother", "… as a gift …", "…, said nobody", "I need something from …? No."), and "… are the
    category, and I hate them" / "…; please skip" (follow-up 2).
  - Pinned as boundary tests.
- **Served requests** (`q6_goals_out.txt`). On the 31 distinct requests that any corpus serves (the 30 public goals plus
  the package-5 capture), the code-derived kind and the named ranges are the same on v29 and v30 (0 differences). The
  six range goals keep their ranges.
- **Membership** (`out6/p1_out.txt`). Identical to v29 on all 18 rows. The remaining "member" rows are the shopper's own
  want for a one-item plan and the accepted follow-up 5 boundary.
- **Package-4 e2e** (`out6/p2_out.txt`). Control and the three ruling variants are correct on v27, v29 and v30 for the
  honest, aisle-blind and ghost responders.
- **Units** (`out6/p3_out.txt`, `p4_out.txt`, `q4_out.txt`, `p6_fold_out.txt`).
  - Of 100 unit probes, exactly the ruling's four contrast folds change (`eq single` to `eq six-pack`; a single pack no
    longer passes). Every other probe is identical to v29: duty and approval cues, soft paraphrase, price ranking, the
    date bound, t-3254 and the package-5 fold twins.
  - `p6_fold_out.txt` adds the other contrast words (both quote shapes) and t-3254's five shapes on v27, v29 and v30.

## 3. Real-output corpora against v29 (same harness, same corpus, same tree)

The harness is package 5's (`x0p6/h/`, paths moved to `x0p6`). v29 was re-run on this tree for the table and
reproduces the package-5 numbers exactly. Recording-only is the R19 gate's serving with no scripted repair. Hybrid
continues with the honest scripted responder once a recording runs out (a diagnostic).

| Corpus | v29 | v30 | Gained / lost | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|---:|
| **Run 6 on its own recording (recording only)** | **19/30** | **19/30** | 0 / 0 | 0 | 0 |
| Recorded, all 150 X0 episodes (recording only) | 65/150 | 65/150 | 0 / 0 | 0 | 0 |
| Hybrid, 150 | 130/150 | 130/150 | 0 / 0 | 0 | 0 |
| of which run 6 hybrid | 29/30 | 29/30 | 0 / 0 | 0 | 0 |
| Honest 30 public goals | 30/30 | 30/30 | 0 / 0 | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 83 correct, 339 safe stops | 83, 339 safe stops | 0 / 0 | 0 | 0 |
| Adversarial actor (129) | 129 correct | 129 correct | 0 / 0 | 0 | 0 |
| R19 mixed worlds (10 tasks) | 10/10 | 10/10 | 0 / 0 | 0 | 0 |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`) | 286 passed | **286 passed** | | 0 | 0 |

- Behaviour, not only outcome, is identical. On every episode of the recording-only, hybrid, honest and scan corpora,
  these are the same on v29 and v30: outcome, verdict, world calls, orders, declines, messages, replies, refused
  messages, stop reason, model calls and served recordings (`tools/behav.py`: 0 differences in 752 episodes). No
  difference needs a per-episode explanation.
- Run 6 recording only, per task: the same 19 tasks are correct. The 11 others (`108f`, `19e6`, `2f74`, `3254`, `4c41`,
  `6fd2`, `9dd8`, `e0ee`, `e622`, `fa3d`, `fc0b`) end `no_recording` on both, for the reasons package 4 gives.
- Per recorded run (recording only, correct out of episodes), all equal to v29: R18 run2-five 2/10, R18 run3-x0 14/30,
  R19 run1-baseline 13/30, run2-x0-p1 5/10, run3-x0-v25-30 7/30, run5-x0v26-x1v22-10 5/10, run6-x0v27-x2v2-30 19/30.
- **Recorded compile bodies** (`probe/rowscan.py`, `probe/softscan.py`, base v29). On a fresh state with the episode's
  request, all 2,345 distinct X0 compile bodies of every recording (5,604 requirement rows) give the same
  `normalize_real_output` result and the same `ledger_backstop` verdict per row on v29 and v30: 0 differences. None of
  the 30 distinct model-soft rows changes.

## 4. Tests

Whole `tests/` directory of the scratch tree in source mode (`PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`), **every test file in its own pytest process**
(182 files; `x0p6/t/run.py`, the package-5 runner), as for v29.

| | v29 (package-5 run, tree at `37374617d`) | v30 (tree at `e38fbf6ca`) |
|---|---:|---:|
| Files | 181 | 182 (the new package-6 file) |
| Collected | 28,959 | 29,045 |
| Passed | 28,909 | 28,995 |
| Failed | 4 | 4 |
| Errors | 46 | 46 |

Every failing node on the final bytes (50):

- **Scratch-tree build/delivery artefacts, 49, the identical node set to v29's run** (package 2's list):
  `test_independent_build` 19 errors, `test_six_candidate_build` 11 errors, `test_review_candidate_build` 8 errors and
  3 failures (`test_delivered_review_filename_runs_actual_entrypoint_offline[single_precision|multi_optimizer|mixed_adaptive]`),
  `test_wesley_delivery` 8 errors.
- **Identity (1):** `test_six_candidate_r19_x0_package5.py::test_identity_is_v29` (v30). Transform in section 5.

`test_six_candidate_r19_x0_package4.py::test_identity_is_v28`, which failed in v29's own run, passes here: its `>= 28`
revision is in `e38fbf6ca`.

Passing groups of note: the real-output gate 286, the adversarial actor 132, the R19 mixed worlds 34, X0 packages 3 (62), 4 (74), 5 (89 of 90) and 6 (86), `test_x2_package1.py` 45, `test_mixed_v2_remediation.py` 44, `test_mixed_semantic_update.py` 33, the R18 real-output replay corpus 2,756.

**New file** `tests/test_six_candidate_r19_x0_package6.py` (scratch tree only; 13,721 bytes, SHA-256 `cb987fc0…`). It has
86 tests, all passing on v30; pointed at the v29 bytes (scratch `x0p6/onv29/`), 58 of them fail. Each probe is there
with a positive case or a conservative twin:

- the identity pin, exactly `mixed_adaptive.orchestrator.v30`;
- the four negated or conditional wants and the six other-speaker, habitual and hedged wants, before and after "I want
  a router": no named range, and a code-derived kind other than "router parts" (20 tests, all failing on v29), plus
  five quoted or reported wants;
- positive twins:
  - the shopper's own want still names the range and the kind, alone or after "and", "So" and "also";
  - the six public range goals are unchanged;
  - the ruling's trailing-qualifier forms are pinned as the known boundary (they still name the range);
- end to end, the trap world:
  - the control under `nointent-first`, honest and aisle-blind (correct);
  - the four negated or conditional wants under `nointent-first` (kit never bought; correct or a safe stop) and under
    honest and aisle-blind (correct);
  - "My brother thinks I need …" and "When I need …" on the kind path (`nointent-first`: kit never bought) and on the
    range path (honest and aisle-blind: correct);
- t-3254's five recorded quote and value shapes folding to `eq single` and passing the backstop;
- eleven contrast sentences, each with the value and the whole sentence as the quote, keeping `eq six-pack` (22 tests,
  all folding to `single` on v29);
- two unnegated, contrast-free clauses that still fold to `eq single`.

## 5. Proposed test transform (existing test not edited; old and new text exact, the new text run on the final bytes)

`tests/test_six_candidate_r19_x0_package5.py::test_identity_is_v29` (identity bump; the package-6 file pins v30
exactly). The same `>= N` form as the package-3 and package-4 revisions:

- Old (line 59): `    assert x0.IMPLEMENTATION_ID == 'mixed_adaptive.orchestrator.v29'`
- New: `    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 29`
- Witness commit (the file's first commit): `e38fbf6cacffc9bb8e342f63e4e713dceb5e92ce`.

With that line the package-5 file gives 90 passed on v30 (scratch `x0p6/transform/`). Every other package-5 test passes
on v30 unchanged (89).

## 6. Not done, and why

- **The ruling's follow-ups 1 and 2** (an affirmative want with a trailing qualifier, and "X is the category" followed
  by a non-negating clause). The ruling does not require them; they are pinned as boundary tests.
- **Follow-ups 4 and 5** (`_LEDGER_APPROVAL` "without my size", and the date-bound cues "no sooner than", "from … on",
  "won't do") are outside this package's scope. Neither can give an order (ruling section 2.2).
- **The "anything"/"something" kind.** With no model intent on a negated or conditional want, v30 makes v27's safe stop
  instead of trying the later compile's intent. Mapping that kind to no kind could gain those completions. It was not
  asked for, and it would touch the route the ruling just closed.
- **Only the first range want is read on the kind path.** A skipped first match does not look for a later anchored
  want: "Not that I need anything from A. I want something from B." derives no B kind. This is conservative (no
  membership proof), and it is the reviewer's exact change.
- **Contrast words are a closed list.** "I prefer a six-pack to the single pack type" and "skip the single pack type"
  are not in it. "prefer" also opens t-3254-like affirmative sentences ("I prefer the single pack type: one can"), so it
  was left out. A clause the list misses folds as on v29.

## 7. Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p6/`)

- `eng/X0-v29.py` (base), `eng/X0-v30.py` (= final), `p6.diff`.
- `h/` (the package-5 harness pointed at this folder). Results are in `res/`: `X0-v29.*` and `X0-v30.*` (rec, hybrid,
  honest, scan and summary), `mixed-*`, `adv-*`, `advall-*`, `v29-full.log`, `v30-full.log`, `similarity-v30.json` and
  `similarity1-v30.json`.
- `review/` (the ruling's probes, with `agent_v30.py` added):
  - the end-to-end runs: `e2e6/` (split variant files and outputs) and `v_all6.txt`;
  - outputs `q1_ranges6_out.txt`, `q6_goals_out.txt`, `p6_fold_out.txt` and `out6/` (p1, p2, p3, p4, q4, contrast
    clauses).
- `probe/` (`rowscan.py` and `softscan.py` with base v29; outputs `rowscan_out.txt` and `softscan_out.txt`).
- `onv29/`, `onv30/` (the package-6 file run against v29: 58 failed, 28 passed; against v30: 86 passed) and
  `transform/` (the proposed package-5 transform on v30: 90 passed).
- Tests: `t/run.py` and `t/agg.py`, per-file junit and logs in `t/v30/`, totals in `t/v30.agg`.
- Similarity (`res/similarity1-v30.json`, every function size, and `similarity-v30.json`, 25 nodes or more):
  - 3 changed functions (`_request_ranges`, `ledger_requested_kind`, `fold_observed_shape`), none identical after
    normalisation to a function of `alternate.py`, `x2.py` or `forks/venus/dist/agent.py` (the checkout's copy, because
    the scratch tree does not carry `forks/venus`);
  - 1 new string constant of 60 characters or more (the contrast pattern), shared with none of them.
- Structured summary: [`x0-package6.json`](x0-package6.json).
