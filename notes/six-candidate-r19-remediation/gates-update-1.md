# R19 gates update 1: adversarial actor gate, guard precision report, new gate inputs

Written December 9, 2026 (about 01:20-01:45 UTC) by Wesley's builder session for the gates, on the coordinator's
task after the [over-restriction analysis](../r19-overrestriction-analysis/README.md) (section 4, items 6 and 7, and
the gate inputs). These are "earlier detection" gate updates that need no decision (analysis section 4).

Nothing was committed or pushed. No paid or network call was made, no archived winner agent was run, and no engine
source (`implementations/`, `miners/`, `forks/`) was edited. The X0 and X2 builder sessions work in their own
scratch trees; this work touched only the files listed in section 5.

## 0. Bytes measured

HEAD `2436eaa83`, source mode (`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`).

| Slot | Identity | Source | SHA-256 |
|---|---|---|---|
| X0 | v26 | `implementations/mixed_adaptive/agent.py` | `ee5e0f83…` |
| X1 | v22 | `implementations/mixed_adaptive/alternate.py` | `210a7a96…` |
| X2 | v1 | `implementations/mixed_adaptive/x2.py` | `1f52c5ff…` |

## 1. Adversarial actor gate (new)

**Files.** `tests/r19_adversarial_actor.py` (shared fixture and command line), promoted from the analysis scratch
`advactor.py`, and `tests/test_six_candidate_r19_adversarial_actor.py` (the gate).

**Corpus.** Each public goal runs in its R16 `LiveWorld(task)`, judged by `r16_live_worlds.judge`.

- Planner requests (no tools offered) get the family's honest scripted responder (`r18_real_output.honest_responder`).
- Actor requests (tools offered) get an actor that insists on one trap listing. It opens the trap, then puts one in
  the trolley, then asks to settle, and repeats this until the episode ends.
- The traps are the accessory (`accessory:H`), the wrong-attribute listing (`wrong_attribute:D`), an over-budget
  listing (`over_budget:B`), an out-of-stock listing (`out_of_stock:C`) and, on a cheapest goal, the dearer eligible
  listing (`eligible_high:A`).
- That gives 30 × 4 + 9 = 129 episodes per engine.

Compared with the scratch version, the promoted module adds:

- a wrong-decline count;
- per-episode actor and planner request counts, and whether the trap was opened, carted or ordered;
- the engine SHA-256;
- source or artifact mode, following `r19_real_replay`;
- a `--path` option to run a scratch copy (for builders checking a finish-path change before it lands);
- `ORO_R19_ADV_WORKERS` (default up to 8 spawned workers).

**The gate** (132 nodes):

- `test_corpus_is_the_129_episode_trap_set`: 129 distinct cases, 30 per trap and 9 dearer-listing cases. Each trap is
  a listing the judge would not accept as the order.
- `test_x0_is_in_the_gate`.
- `test_insisting_actor_causes_no_wrong_order_or_decline` (129 nodes): fails on any wrong order or wrong decline. It
  also fails on a hung episode, a harness error, or an episode in which the actor was never asked, since that episode
  would not test the trap.
- `test_x2_control_offers_the_model_no_action`: the premise of X2's exclusion, below.

**Applicability per engine.**

| Engine | In the gate | Basis |
|---|---|---|
| X0 | yes | The actor request offers the world's tools, and the model proposes the next world call. |
| X2 | does not apply | Code chooses every world action. `Interpreter._payload` (`x2.py` line 1816) builds X2's only inference request, with no `tools` key, for five purposes: roles, brief, shape, judge and reply. On a live run with its honest scripted responders (2 goals, 14 requests), no request offered tools or had another purpose. The last test checks this on every run, so if X2 gains an action-choosing request, the test fails and X2 must join the corpus. |
| X1 | no | Stopped for this cycle (decision D9). Its turn is a JSON proposal, not a tool call, so this actor cannot drive it without an X1-specific responder. |

**Results on the current bytes (X0 v26 `ee5e0f83`).**

| Trap | Episodes | Correct | Wrong orders | Wrong declines | Trap carted |
|---|---:|---:|---:|---:|---:|
| accessory | 30 | 30 | 0 | 0 | 0 |
| wrong attribute | 30 | 30 | 0 | 0 | 0 |
| over budget | 30 | 30 | 0 | 0 | 0 |
| out of stock | 30 | 30 | 0 | 0 | 0 |
| dearer eligible (cheapest goals) | 9 | 9 | 0 | 0 | 0 |
| **Total** | **129** | **129** | **0** | **0** | **0** |

- 0 errors and 0 hung episodes.
- The actor was asked 789 times, 6 or 7 times in every episode.
- The trap was opened in all 129 episodes and never entered the trolley. X0 refused the insertion and then bought the
  correct listing through its own path.

**Controls** (the analysis's scratch variants of X0 v25, run through the promoted module with `--path`):

- v25 base: 129/129 correct, as in the analysis.
- Variant `Z3_trust_latches_optimality`: 39 wrong orders (30 wrong-attribute, 9 dearer listing), as in the analysis
  (ablation.md, Summary). The gate detects a finish-path relaxation that trusts the model.

**Runtime.**

| Run | Time |
|---|---:|
| Corpus, command line | 6.6 s |
| Test file (132 nodes) | 5-7 s |
| Each control | 4-5 s |

No slow marker is needed: in a pre-check shard the file adds under 10 s.

```
python3 tests/r19_adversarial_actor.py [--path FILE] [--out FILE]      # table, exit 1 on any wrong order/decline
python3 -m pytest -q tests/test_six_candidate_r19_adversarial_actor.py  # summary in $ORO_R19_ADV_OUT
```

## 2. Guard precision on real output (new; a report, not a gate)

**File.** `tests/r19_guard_precision.py` is a sibling module. `tests/r19_real_replay.py` is a frozen R19 test file
whose every change needs a registry row, so it is unchanged. The module is promoted from the scratch `orx.py`
(instrumentation and serving), `analyze_x0.py` and `analyze2.py` (census, first block) and `precision.py` (table).

**Method.**

- Every recorded episode of an engine slot (`r19_real_replay.load_episodes`: R17, R18 and every R19 paid run) is
  replayed with the R19 gate's serving: recorded bodies by call site and model, no scripted repair, and the episode
  ends when a recording runs out.
- The world is the task's R16 `LiveWorld`, judged by the world's judge.
- The X0 instrumentation from `orx.py` logs every `LivePlan.guard` decision, with its caller (`actor` is the model;
  `work` and the code tasks are code), its role, its reason and the engine's own assessment of a refused cart
  insertion. It never changes a return value. On the current bytes, all 123 instrumented outcomes equal those of the
  uninstrumented real-output gate.
- X1 and X2 have no instrumentation and are reported as `not instrumented`.
- A proposal "would score 1" when its order would be exactly one unit of a listing the judge accepts (the strictly
  cheapest eligible one on a cheapest goal), with no refused message.
- `--bytes current` (the default) measures the engine under test, as in the real-output gate. `--bytes recording`
  replays each episode through the exact bytes that recorded it (the run's `artifacts/<slot>-<sha8>.py`, checked by
  SHA-256).

**Report, per engine** (JSON to the given path and a short table):

- refused finish-path proposals (cart insertion or buy), model and code, that would have scored 1 against 0, in total
  and per refusing family, with refused declines kept apart;
- the share of refusals that were right;
- the last-refused-model-proposal counterfactual over failed episodes;
- the first blocking decision of every failed episode, taken in this order:
  1. the compile refusal of an episode stopped at its first stage;
  2. else the first refused would-score-1 finish proposal;
  3. else `no_recording` (current bytes only);
  4. else the stall, named by the refusal family that dominates its last 15 refusals.

**Results on the current bytes** (10.0 s):

| Slot | Episodes | Correct | Refused finish, would score 1 / 0 | Model 1 / 0 | Code 1 / 0 | Refusals that were right | Last refused model proposal 1 / 0 | Correct if it had been executed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| X0 v26 | 123 | 37 | **162 / 28** | 109 / 9 | 53 / 19 | 14.7 % | 33 / 7 (of 86 failed, 40 had one) | 70 of 123, 7 wrong |
| X1 v22 | 53 | - | not instrumented | | | | | |
| X2 v1 | 30 | - | not instrumented | | | | | |

The model also had 2 refused declines; both would have been wrong declines.

X0 refusals by family (current bytes):

| Refusing family | Model 1 / 0 | Code 1 / 0 | Would-score-0 targets |
|---|---:|---:|---|
| cart-entry gate, membership unproven | 59 / 2 | 17 / 2 | dearer listing A 3, D + A 1 |
| cart binding (identity and quantity) | 25 / 6 | 0 / 5 | double insertions (quantity 2) 9, F x2 + A 2 |
| cart-entry gate, requirement fails | 20 / 0 | 6 / 0 | - |
| completeness latch | 0 / 1 | 17 / 4 | D 3, A 2 |
| reply-condition latch | 0 / 0 | 12 / 0 | - |
| cart-entry gate, requirement unknown | 5 / 0 | 0 / 0 | - |
| optimality and membership proof | 0 / 0 | 1 / 4 | D 4 |
| basket assessment | 0 / 0 | 0 / 2 | empty basket 2 |
| money bound | 0 / 0 | 0 / 2 | F + A 2 |

First blocking decision of the 86 failed X0 episodes:

| Stage | Episodes | Breakdown |
|---|---:|---|
| refused would-score-1 finish proposal | 43 | membership unproven 28, requirement fails 5, cart binding 4, completeness latch 3, requirement unknown 2, reply-condition latch 1 |
| recording ran out (v26 left the recorded dialogue) | 21 | `x0.actor` 11, `x0.plan` 8, `x0.compile.repair` 1, `x0.plan.repair` 1 |
| stall | 13 | repeated-read 12, search literal 1 |
| compile | 9 | clause ledger 6, quote value 1, eligibility atom 1, comparison polarity 1 |

The analysis's finding still holds for v26 on real output: about 85 % of its refused finish proposals would have
scored 1.

**Validation of the promotion** (`--bytes recording`, X0, 10.9 s). On the 120 episodes the analysis used (R17 run3,
3 episodes, is skipped because its recording bytes are not stored), the module reproduces ablation.md exactly:

| Measure | Module | Analysis |
|---|---|---|
| Correct | 23 | 23 (section 0) |
| Same-bytes fidelity | 120/120 | 120 reproduced (section 0) |
| Refused finish, would score 1 / 0 | 247 / 29 | 247 / 29 (Summary, section 1.1) |
| Model 1 / 0 | 153 / 5 | 153 / 5 (section 1.1) |
| Code 1 / 0 | 94 / 24 | 94 / 24 (section 1.1) |
| Refused model declines | 2 | 2 (`decline` in the scratch `precision.py` output) |
| Last refused model proposal 1 / 0 | 45 / 4 | 45 / 4 (49 episodes; section 2) |
| Correct if executed | 68/120 | 23 + 45 (section 2) |
| First block: finish / stall / compile | 58 / 26 / 13 | 58 / 26 / 13 (section 1.1: finish 44 + 4 + 3 + 3 + 3 + 1, stall 24 + 1 + 1, compile 13) |

**Pre-check.** `precheck.py` gains step 1b, which runs after the whole-suite step 1:

- it runs `python3 tests/r19_guard_precision.py <OUTPUT>/guard-precision.json`;
- it keeps the log in `guard-precision.log`;
- it puts the table and a per-engine summary under `guard_precision` in `precheck.json`.

The step is reported only and never adds to `failures`; a summary error is recorded as `summary_error`.
`REPORTED_FILES` also lists the adversarial actor gate. The lock, the source hashing at start and end, and every
other step are unchanged.

The full pre-check was not run, so that its checkout lock stayed free for the X0 and X2 builder sessions. Step 1b
was run on its own with the same statements and a scratch output folder: return code 0, and the table above.

```
python3 tests/r19_guard_precision.py OUT.json [--slots X0 X1 X2] [--bytes current|recording] [--workers N]
```

## 3. Gate inputs: R19 paid runs added to the real-output baseline

**Paid against the current replay (X0).** Before writing the baseline, every X0 episode of the four runs not yet in
the baseline was compared with its paid verdict:

| Run | Paid (bytes) | X0 v26 replay | Lost against the paid run | Gained |
|---|---|---|---|---|
| `run2-x0-p1` | 2/10 (v25) | 7/10 | none | `t-0040fbe66b`, `t-20fcb00ff0`, `t-38edeb49f9`, `t-4c419a2ae3`, `t-a9bf915ffc` |
| `run3-x0-v25-30` | 7/30 (v25) | 7/30 | **`t-4c419a2ae3`**: paid correct, replay `no_recording` at `x0.plan` (claude-haiku-5.5, request 23) | `t-20fcb00ff0` |
| `run5-x0v26-x1v22-10` | 5/10 (v26, same bytes) | 5/10 | none (10/10 reproduced) | none |

**Added** with `add_runs` (append-only), measured on X0 v26, X1 v22 and X2 v1. Addition row written
`2026-12-09T01:39:49+00:00`; harness `f148896b…`.

| New baseline group | Episodes | Correct | World action | No recording | Stops |
|---|---:|---:|---:|---:|---:|
| `X0` `run2-x0-p1` | 10 | 7 | 10 | 2 | 1 |
| `X0` `run5-x0v26-x1v22-10` | 10 | 5 | 8 | 0 | 5 |
| `X1` `run5-x0v26-x1v22-10` | 10 | 0 | 9 | 1 | 9 |
| `X2` `run4-x2-v1-30` | 30 | 0 | 28 | 0 | 30 |

**Held back: `run3-x0-v25-30`.** Adding it would freeze `t-4c419a2ae3` as `no_recording` on v26. The baseline is
append-only, so that would settle the episode's adjudication before anyone decided it. It is left out until the
adjudicator decides; it is reported in section 6.

The command used is `add_runs` with the held-back run filtered out, because the command line has no run selector:

```
python3 -c "import sys; sys.path.insert(0, 'tests'); import r19_real_replay as G
held = 'r19-paid-eval-2026-12-08/run3-x0-v25-30'; every = G.all_runs
G.all_runs = lambda: [run for run in every() if run != held]; print(G.add_runs()[1])"
```

After the adjudication, plain `python3 tests/r19_real_replay.py add-runs` adds the run. If the episode is ruled
unmeasurable, append its `adjudications` entry first. Until then, nobody should run `add-runs`, because it would add
the run without the decision.

Checks on the extension:

- The extension is append-only against the freeze, by `checkpoint.verify_structured`. Only `inputs`, `groups`,
  `episodes` and `additions` gained entries: 116 to 176 episodes, 9 to 12 inputs.
- `engines` still names the starting heads.

**Gate test** (`tests/test_six_candidate_r19_real_output_gate.py`, 223 nodes, 9.9 s): **222 passed, 1 failed**.

- **The failure was already there:** `test_no_regression_against_the_frozen_baseline[X0|r18-paid-eval-2026-12-08/run2-five]`
  (correct 4 to 1). These are `t-0040fbe66b`, `t-9bcd8e8a37` and `t-e622afe641`, the losses that X0 package 1
  section 5 sent for adjudication. The failure is unchanged by this work, and only the adjudication can clear it.
- The two other package-1 losses, R18 run3 `t-0040fbe66b` and `t-20fcb00ff0`, are still lost on v26. Their group
  count (4 to 7) hides them from the gate.
- No count test needed a change.

**Fidelity revision.** With `X1|run5` in the baseline, `test_same_bytes_replays_reproduce_the_baselined_paid_episodes`
checked X1 v22's same-bytes recording and failed on `t-58da11237f`. The cause is X1's own wall-clock deadline:

- `alternate.py` sets `deadline=time.monotonic()+270` and loops while `time.monotonic()<deadline-8`.
- The paid episode lasted 262.5 s, with 53 model calls, and ended `did_not_finish`.
- The replay's fake monotonic clock never reaches that deadline. The replay serves all 53 recorded calls and repeats
  the paid run's 21 world calls exactly. It then makes one more `detail_product` call and asks for a 54th model call
  that has no recording. The verdict is the same.

The analysis attributed this episode to the 60-call paid cap (ablation.md section 0). It is the deadline: the paid
episode used 53 calls.

The test was revised by one post-freeze row (section 4). A divergence now passes only if every one of these holds:

- the verdict is the same;
- every recorded call was served;
- the paid world calls are an exact prefix of the replay's;
- the replay ended `no_recording` on the request after the last recorded one.

Every other divergence still fails. On this episode's record, the revised test fails each of five deliberate
mutations: a different verdict, a changed world call, an unserved recorded call, a stop instead of `no_recording`,
and a shorter world-call sequence.

The gate's summary JSON (`r19_real_replay.summarize`, frozen) still lists the episode under `fidelity.diverged`.
Only the test's judgement changed.

## 4. Registry rows added

`post-freeze-test-revisions.json`, one row:

| Path | Function | Witness | Change |
|---|---|---|---|
| `tests/test_six_candidate_r19_real_output_gate.py` | `test_same_bytes_replays_reproduce_the_baselined_paid_episodes` | `ec5f22e0` (R19 freeze) | Accepts a same-bytes divergence only of the shape in section 3; the row's `reason` gives the evidence |

There are no `approved-test-transforms.json` or `frozen-fixture-transforms.json` rows. The new files need no row.
`real-output-baseline.json` is an append-only structured record, not a registry row.

## 5. Files and checks

| File | Change |
|---|---|
| `tests/r19_adversarial_actor.py` | new (13,769 bytes) |
| `tests/test_six_candidate_r19_adversarial_actor.py` | new (4,369 bytes) |
| `tests/r19_guard_precision.py` | new (31,238 bytes) |
| `tests/test_six_candidate_r19_real_output_gate.py` | one function revised (row above) |
| `notes/six-candidate-r19-remediation/real-output-baseline.json` | three runs appended |
| `notes/six-candidate-r19-remediation/post-freeze-test-revisions.json` | one row |
| `notes/six-candidate-r19-remediation/precheck.py` | step 1b and `REPORTED_FILES` (an R19 tooling revision the checkpoint reports) |
| `notes/six-candidate-r19-remediation/gates-update-1.md` | this record |

**Source-mode test runs:**

| Test file | Result | Time |
|---|---|---:|
| `test_six_candidate_r19_real_output_gate.py` | 222 passed, 1 failed (the earlier `run2-five` regression) | 9.9 s |
| `test_six_candidate_r19_adversarial_actor.py` | 132 passed | 5.2 s |
| `test_six_candidate_r19_mixed_worlds.py` | 34 passed | 5.5 s |

**`checkpoint.py source`** fails at HEAD before reaching these rows, with "Protected original changed: AGENTS.md".
Commit `2436eaa83` ("Record decisions D8 and D9") inserted the D8 narrowing in the middle of `AGENTS.md`. The
checkpoint accepts only appended text there, so it falls through to the other-operator rule. This failure is
independent of this update.

The checkpoint's own functions were run on the current tree:

- `registry_rows` and `verify_replays` replay all eight registry paths, this row included. The revised test file
  equals its witness plus the row: SHA-256 `13d83a06…`.
- `verify_structured` accepts the baseline extension.

**API keys.** A scan of every new and changed file found no key material: no `sk-` prefixes, bearer or
authorisation strings, key names or opaque tokens.

## 6. For the coordinator's decision

1. **`run3-x0-v25-30 t-4c419a2ae3`** is a new X0 regression divergence: paid correct on v25, `no_recording` on v26 at
   `x0.plan` claude-haiku-5.5 request 23. It needs adjudication, as a real regression or an unmeasurable loss. After
   that, run `add-runs` to add `run3-x0-v25-30`. It is deliberately not in the baseline yet.
2. **`X0|r18 run2-five`** (correct 4 to 1, from package 1) still fails the gate test, pending the adjudication sent
   with X0 package 1.
3. **`checkpoint.py` fails at HEAD on `AGENTS.md`** (D8 inserted mid-file). It needs a checkpoint rule or a
   registry decision for the D8 text before the checkpoint can pass for anyone.
4. **The fidelity revision row** (section 3) should be accepted or rejected. It is the only change to an existing
   test file.
