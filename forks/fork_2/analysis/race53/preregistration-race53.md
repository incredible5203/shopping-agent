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
