# Pre-registration: the race judge for fork_2 v15 (G1), restated after the v15 reviews

December 13, 2026, about 09:30 UTC. Kevin's builder session.
- **The instruction** (translated): "I approve the record corrections. Commit the measurement-tool repairs and the
  judging criteria."
- **The source.** The [v15 review assessment](../../../../notes/review-fork2-v15-2026-12-13/assessment-kevin.md),
  section 4.

**What it replaces.** The v15 plan's race measures G1-1 to G1-4. Both v15 reviews found them unfit:
- G1-1 counts unused slots that G1 cannot touch;
- G1-2 is borderline;
- G1-3 depends on the cart reader;
- G1-4's ±3-point band is about one null standard deviation.

**When it applies.** To the first race in which v15 runs, if it is submitted. It is committed before any submission.
Any later change to a script, a definition or a threshold is recorded as a departure, with its commit.

## 1. What is frozen by this commit

**The measures.** [`../tools/g1_race_measures.py`](../tools/g1_race_measures.py), run as
`python3 -I -B g1_race_measures.py RAW --agent train --control sasu_v8 --json OUT`.
- **Role-free reading.** It reads messages (steps with a shopper reply) and cart writes (calls that name a listing
  and get a cart back) without tool names.
- **Finishing calls** come from the replay engine's role table.
- **Loud failure.** It stops with exit 2 when a world has placed orders but no cart write, finishing call or message
  read.

**The instrument repairs (P2 of the v15 plan), recorded as departures from the earlier frozen tools:**

| Repair | Where | Regression check |
|---|---|---|
| **The `hold_item` cart reader.** A cart row with several count candidates uses `line_count` if one is so named (race 52's `w-8e8aeb` rows carry `item_amount`, a price, beside `line_count`) | `notes/qualifying-replica/membership.py`, `cart_lines`, which `field_divergence`, `heard_by_shape`, `properties_per_run` and `question_width` read through | `field_divergence.py` (`train`, `sasu_v8`) gives byte-identical output on races 49, 50 and 51; race 52 changes, because `w-8e8aeb`'s orders are now read |
| **Loud failures and orders read per world** | `analysis/v14-candidates/field_silent.py`, `analysis/e2-judge/replay/field_own.py` | Race 52's `silent_hold` replay prints `w-0a1d70 1075/1075, w-8e8aeb 1205/1205, w-b8a5cf 1168/1168` and otherwise the same output |
| **A wording-free requirement reader** (G1-4's "spread" classifier) | `g1_race_measures.py`. A reply whose normalized text occurs in 5 or more tasks is a pool reply; any other reply naming a property of the question, or of the task's question vocabulary, states it. This also reads cross-reference requirements | `shopper_replies.py` is unchanged. The frozen classifier stays available through `heard_by_shape.py` |
| **Bytecode** | `run_checks.sh` and `full_suite.sh` now call `python3 -I -B` | — |

**Not repaired here (still open):**
- **The pacing classes for M1** (P3). M1's refit needs them, and this judge does not.
- **Role derivation from tool schemas.** The role table stays, guarded by the loud failure.
- **Bytecode from three checks.** `authority_r1_r2`, `purchase_validation` and `review_v5_cases` start child
  interpreters that can still write bytecode. Those folders are git-ignored.

## 2. The judge

**Pairing.**
- **All runs, task-paired,** is primary.
- **The shared validator** is secondary, if there is one.
- **With no `sasu_v8` in the harvest,** every agent with 150 or more runs is the control in turn, and the verdict
  uses the median of their results.

| | Measure | Bar | Kind |
|---|---|---|---|
| **LS** | Lost slots: tasks where a `train` run asked fewer property questions than every `sasu_v8` run, minus the reverse. Reported by kind: step-starved, gate, order-stage shared, unused, other | **At most the field maximum** of the same race. The field is every agent whose property questions per run are within 3% of `sasu_v8`'s and that sends no non-interview message before a first cart write, each measured the same way against `sasu_v8` | **Primary** |
| G1-2 | Property questions, `train` against `sasu_v8`, overall and per world, with tasks on which no harvested run sent a message excluded | at least −2% overall | Secondary |
| G1-3 | `train` runs with a non-interview message before the first cart write | at most `sasu_v8`'s count + 2 (a model can still send a choose-stage step from the ledger) | Tripwire |
| G1-4 | Held-back properties heard, task-paired: the spread classifier (this tool) and the frozen one (`heard_by_shape.py`), side by side | none | Report |
| E-1 to E-3 | The endgame: runs with no final order; runs whose first finishing call carried a store note with 0 steps left; an A → B → A cart in the 8 steps before the first finishing call | none; v15 does not address the endgame | Report |
| C-1 | Passes and `process_requirement_missed`, `train` against `sasu_v8`, all tasks; and `train` runs that still send a pre-cart non-interview message | none. There is no public proxy for a choose-stage step: in races 51 and 52 no field agent sends such a message except agents that do so in most runs | Report |

**How G1 is judged.**
- **G1 acts in the race** if LS passes and G1-3 passes. That is the claim this judge can make.
- **G1-2 corroborates it.**
- **No pass count is predicted.** The reviews put G1's effect at about +2 passes in race-52 conditions, inside one
  race's noise.

## 3. The dry run on races 50-52 (outputs in [dry-run/](dry-run/))

| Race (version) | LS (bar) | LS kinds | G1-2 | G1-3 | G1-4 spread | E-1 / E-2 / E-3, `train` against `sasu_v8` |
|---|---|---|---|---|---|---|
| 50 (v0, the source's budget) | **0** (4), pass | unused 3 | −0.2%, pass | 0 against 0, pass | −4.6 | 0/0/3 against 0/0/1 |
| 51 (v8) | **+10** (4), fail | gate 9, step-starved 4, unused 4, other 1 | −5.6%, fail | 10 against 0, fail | −3.6 | 0/0/1 against 0/0/0 |
| 52 (v13) | **+13** (5), fail | gate 10, unused 7, other 2 | −4.8%, fail | 10 against 0, fail | −2.4 | 4/3/4 against 0/0/1 |

- **The judge separates the budgets.** v0, with the source's message budget, passes every bar. v8 and v13, with the
  fork's budget, fail LS, G1-2 and G1-3.
- **LS reproduces the v15 review's figures** (v0 0, v8 +10, v13 +13).
- **The shared validator** gives the same verdicts:
  - race 51: LS +7 against a bar of 5;
  - race 52: LS +11 against a bar of 6.
- **The frozen classifier** (`heard_by_shape.py` with the repaired cart reader), race 52: one-item −10.0 points over
  20 tasks, several-item −3.2 over 39.

## 4. Predictions for v15

| | Prediction |
|---|---|
| LS | at most the field maximum (pass); the gate kind 0 |
| G1-2 | at least −2% (pass); the v15 review expects −1.9% to −0.2% in race-52 conditions |
| G1-3 | at most `sasu_v8` + 2 (pass) |
| E-1 to E-3 | no improvement expected; v15 carries the endgame defect |

## 5. Addendum for v16 (December 13, 2026, about 12:00 UTC, before any submission)

**The instruction** (translated): "I approve the record corrections. Proceed with 1-3 first. Keep v16 as the
submission candidate."
- **The source.** The [v16 review assessment](../../../../notes/review-fork2-v16-2026-12-13/assessment-kevin.md).
- **The candidate.** v16 (`agent_v16.py`, `18a691d7…`) = v15 + D1-out.
- **Unchanged.** Sections 1-4 stand for v16: D1-out acts at the finishing call, after the interview, so LS, G1-2 and
  G1-3 and their predictions carry over.

### 5.1 The judge repairs (pre-declared and committed with this addendum)

**`g1_race_measures.py`, changed after the v16 reviews:**
- **Role-free finishing calls** (`derive_finish`). Per world, the tool that ends placed runs is a buy and the tool
  that ends declined runs a refusal. A tool that ends both is split by the string argument whose values never overlap
  between the two kinds of run. This replaces the role table, which every new race's tool names had broken.
- **The loud check** now requires at least 98% of the placed or declined runs of each world to end on a call with a
  role.
- **Empty-cart writes** are read as an empty cart. There are two forms:
  - a whole-selection call with an empty list answered with success;
  - a cart call whose reply holds an empty list beside a cart total of 0.
- **The shared-validator null** takes each field agent one validator at a time, like the pair.
- **The no-`sasu_v8` fallback** uses the agents with 150 or more runs and no pre-cart non-interview run as controls.
  The verdict is the median of (LS − bar) over them, and the script exits 2 when none qualifies.
- **E-4, swap then return** (a report):
  - a held cart state;
  - then states that bring in a listing it did not hold;
  - then the same state again, the return within 8 steps of the first finishing call.

  It is printed with the field's per-agent maximum.

**The repaired script on races 49-52** (outputs in [dry-run/v16-repairs/](dry-run/v16-repairs/)):
- **Finishing roles** come out as the race worlds' own tools. Every placed or declined run's last call has a role
  (778/778, 780/780, 775/775; 837/837, 839/839, 837/837; 1437/1437, 1438/1438, 1440/1440; 1374/1374, 1380/1380,
  1378/1378).
- **The all-runs verdicts of section 3 are unchanged:** LS 0/+10/+13 against bars 4/4/5, and the G1-2 and G1-3
  verdicts.
- **The shared-validator bars** fall to 3 (race 51) and 4 (race 52), from 5 and 6. Wesley's v16 review measured the
  same.
- **E-3 with empty carts read,** race 52: `train` 4, `sasu_v8` 2 (1 before).
- **E-4 is broad:** `sasu_v8` shows 10, 3 and 9 in races 50-52, and the field's per-agent maxima are 14, 5 and 12. It
  is a report, not a bar.

### 5.2 The v16 endgame predictions (falsify-only)

The endgame defect needs a cheapest-pick task, a refused first finish and a model revert together. So a low count is
expected whether or not D1-out works (v8, which had `pick_swap`, showed E-1 0 and E-2 0 in race 51). These bars can
only falsify.

| Measure | Race 52 (v13) | Expected for v16 (race-52-like worlds) | **Falsifies "`pick_swap` was the fork's endgame excess"** |
|---|---|---|---|
| E-1, runs with no final order | 4 against 0 | 0-2. The decline-fill shape (`t-427b025a79`, `t-88b1a1a9da`) is not addressed by v16 | **3 or more** |
| E-2, first finishing call noted with 0 steps left | 3 against 0 | 0-1 | **2 or more** |
| E-3, A → B → A before the first finish | 4 against 2 (empty carts read) | about 0-4 | report only |
| E-4, swap then return | 11 against 9 | report only | report only |

**How E-1 and E-2 runs are classified.** Each is classified by signature:
- **swap and revert:** a cheaper replacement, then the old line back, before the first finish;
- **decline fill:** a cart write right before a declined finishing call, then an emptied cart;
- **other.**

Only the swap-and-revert kind counts against D1-out.

**D1-out's cost** is reported as `not_the_best_option`, `train` against `sasu_v8`, beside races 50-52 (−1, −4, −2).
The v16 reviews read a difference above +2 as a sign that D1 had a race gain they could not see. It is a report.

## 6. Addendum for v17 (December 13, 2026, about 16:20 UTC, before any v17 submission)

**The sources.**
- The [v17 build log](../../build-log-agent-v17.md).
- The three v17 reviews, each of which proposed bars:
  - [Anthony](../../../../notes/review-fork2-v17-2026-12-13/review_Anthony.md), section 8;
  - [Kevin-Claude](../../../../notes/review-fork2-v17-kevinclaude-2026-12-13/v17-review_KevinClaude.md), section 7;
  - [Wesley's Claude](../../../../notes/review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md), section 2.3.

This addendum adopts their bars as written. Where two of them differ, it says which is used.

**The candidate.** v17 (`agent_v17.py`, `2b23198a…`) = v16 + DF + V1c + SR.

**Unchanged.**
- **Sections 1-4 and 5.1 stand for v17.** v17 acts after the interview, at the decline, at the end and at a failed
  `silent_hold` swap. So LS, G1-2 and G1-3 and their predictions carry over.
- **Section 5.2's endgame bars stand.** 6.1 lowers the expectation for the decline-fill kind.

**Not a decision.** Which version races is the user's.

### 6.1 The endgame (falsify-only)

| Measure | Race 52 (v13) | Expected for v17 | **Falsifies** |
|---|---|---|---|
| E-1, runs with no final order | 4 against 0 | 0-2 | **3 or more:** "D1-out and DF removed the fork's endgame excess" |
| E-1 runs of the decline-fill kind (`fill_sig_nofinal`, below) | 2 against 0 | 0 | **2 or more:** "DF removed the fork's decline-fill endgame". Without DF, the field's maximum was 0, 0 and 1 in races 50-52 |
| E-2, first finishing call noted with 0 steps left | 3 against 0 | 0-1 | **2 or more** |
| E-3, A → B → A before the first finish | 4 against 2 | 0-3 | report only |
| E-4, swap then return | 11 against 9 | report only | report only |

- **The ranges** are Kevin-Claude's (E-1 0-2, E-2 0-1, E-3 0-3). The decline-fill bar is Anthony's.
- **The caveat** (Kevin-Claude). The model may still empty a source-style fill, as other agents do without DF. One
  such run is within the expectation. Two falsify.
- **E-1 and E-2 runs are classified by signature,** as in section 5.2: swap and revert, decline fill, or other.

### 6.2 V1c

| Measure | Races 50 / 51 / 52, `train` / `sasu_v8` | **Reading for v17** |
|---|---|---|
| Purchases on decline-correct tasks (`dc_bought`); a decline-correct task is one some field run passed by declining | 1 / 0, 1 / 0, none | **3 or more above `sasu_v8` falsifies V1c's premise in race worlds** (Anthony) |
| Declines, failed (`decl_fail`) | 33 / 28, 57 / 56, 33 / 30 | report. V1c predicts no more than `sasu_v8` + 3 |
| Declines on passable tasks, and those with the accepted listing already opened or carted (Wesley's `reach.py`) | 4 (4), 20 (6), 6 (0) for `train` | report. This bounds what any decline-path rule can gain |

**What V1c's measures also cover.**
- **They count V1c's reach through `decline_hold` together with `sound_end`'s** (Anthony, section 3.3). The decline
  replay could not see that path. The race bar does not separate them.
- **Kevin-Claude's proposed report is not computed:** purchases of carts in which a line names no key for a property
  the shelf states. No instrument reads that from race records. This is recorded as a gap, not measured.

### 6.3 SR and DF's cost

- **SR has no race measure.** It rests on the offline fixtures. Its known limit is whole-cart worlds
  (Kevin-Claude's `sr_whole_cart.py`).
- **`not_the_best_option`** (`train` against `sasu_v8`) is reported, as in section 5.2. Races 50-52: −1, −4, −2.

### 6.4 Wesley's readout

The readout registered at 15:13 UTC in
[race53-readout-preregistration.md](../../../../notes/review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md)
(R1-R8, `train` against `sasu_v8`, with readings and the path each leads to) is part of this addendum by reference,
unchanged. It answers a different question from these bars: whether the line came closer to its source.

### 6.5 The instruments (frozen by this commit)

| Instrument | State | Use |
|---|---|---|
| `analysis/tools/g1_race_measures.py` | unchanged since `5531984b3` | LS, G1-2, G1-3, E-1 to E-4 |
| Anthony's [`decline_baselines.py`](../../../../notes/review-fork2-v17-2026-12-13/evidence_Anthony/scripts/decline_baselines.py) | as committed in `0bcc4dd2a`. Re-run here on races 50-52, it reproduces his output exactly ([out](dry-run/v17/decline_baselines.out)) | `fill_sig_nofinal`, `dc_bought`, `decl_fail` |
| Wesley's [`scripts/`](../../../../notes/review-fork2-v17-wesley-2026-12-13/scripts/) | as committed in `4692cb819` | R1-R8 and `reach.py` |
| The signature reading of E-1 and E-2 runs | by hand, from each run's body, with section 5.2's definitions | the kind of each run |

**How to run.** When the race-53 harvest exists:
- `decline_baselines.py` takes its raw directory;
- `g1_race_measures.py` takes it as in sections 2 and 5.1;
- Wesley's scripts take it as his document says.


## 7. Addendum for v18 (December 14, 2026, 14:12 UTC, commit `581b850d0`, before any v18 submission)

**The instruction** (translated): "Submit v18 to race 54. Proceed with the pre-registration and the hotkey check."

**The sources.**
- The [v18 build log](../../build-log-agent-v18.md), and the plan it follows, Wesley's
  [v18 briefing](../../../../notes/fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md).
- Wesley's [v18 review](../../../../notes/review-fork2-v18-wesley-2026-12-14/review_KevinClaude.md) and its
  [race-54 readout](../../../../notes/review-fork2-v18-wesley-2026-12-14/race54-readout-preregistration.md) (D1-D5),
  registered at 13:01 UTC in `86deec5a5`.
- The [assessment of that review](../../../../notes/review-fork2-v18-wesley-2026-12-14/assessment-kevin.md).

**The candidate.** v18 (`agent_v18.py`, `9ea1bde8…`) = v17 + B + C + D:
- **B:** the cart judge is told each cheaper listing's category, and a heavy review is not undone by a light one;
- **C:** the question planner picks among the keys read, with a field for a misspelt key and a JSON-only reply;
- **D:** the spend line rises to $0.0489 for calls of the light model; heavy calls keep $0.0377.

**The race.** Race 54, if the upload qualifies; otherwise the first race v18 runs in. fork_3 v0 (`me`, `ridge`/`hot1`)
is in the same race. It is judged by its own readout, not here.

**Not a decision.** No pass count or race score is predicted. The exit judge (one-item +21 against v17, z = +2.13)
did not predict race 53 for v17, so it predicts no level here either.

### 7.1 What carries over

**Sections 1-4, 5.1 and 6.1 stand for v18, with race 53's values as the latest baseline.**
- **B** acts in the cart judgment, after the interview. **D** acts on money.
- **C** changes which keys the plan picks, not the message budget or its gate. So LS, G1-2 and G1-3 keep their bars.
  If G1-2 falls below −2% while LS and G1-3 pass, the first suspect is C, through a plan that returns fewer keys.
- **The field for LS** is defined as in section 2. `me` (fork_3 v0) counts like any other agent. If it sets the
  field maximum, the verdict is also given without it.

| Measure | Race 53 (v17), `train` / `sasu_v8` | **Bar for v18** |
|---|---|---|
| LS | 0 (field maximum 3) | at most the field maximum |
| G1-2 | 359 / 359 | at least −2% |
| G1-3 | 0 / 0 | at most `sasu_v8` + 2 |
| E-1, runs with no final order | 0 / 0 | **3 or more falsifies** |
| E-1 of the decline-fill kind (`fill_sig_nofinal`) | 0 / 0 | **2 or more falsifies** |
| E-2, first finishing call noted with 0 steps left | 0 / 0 | **2 or more falsifies** |
| E-3, E-4 | 4 / 9; 14 / 17 (field maximum 24) | report |
| Purchases on decline-correct tasks (`dc_bought`) | no such task | **3 or more above `sasu_v8` falsifies** (6.2) |
| `not_the_best_option` | report | report |

### 7.2 D: Wesley's readout, by reference

**The readout D1-D5 is part of this addendum, unchanged**, with its readings and paths
([race54-readout-preregistration.md](../../../../notes/review-fork2-v18-wesley-2026-12-14/race54-readout-preregistration.md)).

Its two binding readings:
- **D1.** Any run of `train` that the validator ended for budget means the guarantee of the user's ceiling decision
  failed. The recommended consequence is the light line back to $0.0377 in the next build.
- **D2.** Early declines on tasks of three items and more, as a share of `train`'s runs on such tasks: **10% or under,
  the money-stop inference is supported; 17% or over, it is not.** Race 53: v17 23%, `sasu_v8` 2%.

**Failed declines** (`decl_fail`, 6.2) are reported against `sasu_v8` + 3. Race 53: 66 against 48.
- **D2 supported, `decl_fail` still above `sasu_v8` + 3:** the excess left is not money. V1c's decline rules come
  next.
- **D2 at 17% or over:** money did not end those runs. The probe of what did comes first (the readout's path).

**Wesley's race-53 readout R1-R8** applies with v18 in v17's place. His race-54 readout says so, and so does
section 6.4.

### 7.3 B and C: no race measure

**No race body shows a model call, its model or its cost.** So nothing in a race separates B or C from the rest of
the agent.
- They rest on the exit judge (build log, "The exit judge") and the offline suite.
- **A visible trace of C would be** questions that name a property key the task's listings do not carry. No
  instrument reads that. It is recorded as a gap, not measured.

### 7.4 The instruments (frozen by this commit)

| Instrument | State | Use |
|---|---|---|
| `analysis/tools/g1_race_measures.py` | unchanged since `3659a99f0` (the `hold_to_cart` reader of the race-53 judgement) | LS, G1-2, G1-3, E-1 to E-4 |
| Anthony's `decline_baselines.py` | as committed in `0bcc4dd2a` | `fill_sig_nofinal`, `dc_bought`, `decl_fail` |
| Wesley's [`race_by_size.py`](../../../../notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/race_by_size.py) | as committed in `226eb3d92` | D1-D5 |
| Wesley's [v17 review scripts](../../../../notes/review-fork2-v17-wesley-2026-12-13/scripts/) | as committed in `4692cb819` | R1-R8 |
| The signature reading of E-1 and E-2 runs | by hand, as in section 5.2 | the kind of each run |

**How to run.** When the race-54 harvest exists, each script takes its raw directory as in sections 2, 5.1 and 6.5. Wesley's
`race_by_size.py` is run as his readout gives it. v18 races as `train`, the name the scripts expect.
