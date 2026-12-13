# Pre-registration for race 52: M1's shopper model, and E3 / E2 for `train` v3 (fork_2 v13)

December 12, 2026, written about 14:45 UTC and committed before race 52 started. Race 52's qualifying closes at
19:00 UTC and the race completes later. Kevin's builder session, on the user's instruction (translated): "Start."
This follows the plan's first steps: M1 rebuilt and validated, race-52 predictions fixed in advance, and the E2 replay
made reproducible.

**What is frozen.**
- The commit that adds this file freezes the code, the parameters and the criteria below.
- The E3 tools frozen earlier, at `6ce9488d1` (`field_divergence.py`, `properties_per_run.py`, `question_width.py`,
  `shopper_replies.py`), are used unchanged.
- `heard_by_shape.py` is added at this commit.
- Any later change to code, a definition or a threshold is recorded as a departure, with its commit.

## 1. M1's shopper model: development so far

**The model** ([`shopper_model.py`](shopper_model.py), variant A):
- **Subjects.** A question's listed properties are subjects of the shopper:
  - known points, i.e. properties stated as requirements to two or more other runs of the task;
  - otherwise hidden subjects, with density `q`.
- **One subject per message.** The first subject takes the reply. A known point is stated with probability 1 - `e`.
- **World types.** In a pacing world, a question of width k gets a pacing reply with probability `r[k]`. Other worlds
  never pace.
- **The pool.** A question that names no subject gets the task's pool reply.

**Development record.**

| Fit → judge | M1 mean log-likelihood per question | Shape-only baseline | Difference |
|---|---|---|---|
| race 49 → race 50 | −0.485 | −1.089 | +0.60 |
| race 50 → race 49 | −1.364 | −1.694 | +0.33 |
| races 49-50 → race 51 (first judgement) | −0.599 | −0.919 | +0.32 |

**Calibration gaps seen on race 51** (fit on 49-50):
- **Position 0.** The requirement rate when a known point is listed first, outside pacing worlds, was exact: 82.6%
  predicted, 82.6% observed.
- **Later positions.** At positions 1 and 2 it fell faster than predicted: 58% and 41% predicted, 48% and 28%
  observed.
- **Pacing worlds.** Position 0 was predicted 64% and observed 42%.
- **The decoy density rises across races,** fitted per race: 0.25, 0.30, 0.35.

**Variant B** (pacing only when two or more subjects are named) lost to variant A in both race-49/50 cross-fits
(−0.493 against −0.485; −1.409 against −1.364). It was chosen without race 51.

**Frozen for race 52** ([`m1_params_race52.json`](m1_params_race52.json), fitted on races 49-51):
- q = 0.35, e = 0.15;
- r = {2: 0.31, 3-4: 0.42, 5+: 0.67};
- the shape-only baseline table from the same races.

## 2. M1's criteria on race 52

Run on race 52's public harvest:

```bash
python3 -I shopper_model.py --params m1_params_race52.json --judge RAW52
```

| | Criterion | Pass |
|---|---|---|
| M1-1 | Mean log-likelihood per question, M1 against the shape-only baseline | M1 better by at least 0.10 |
| M1-2 | Requirement rate with a known point first, non-pacing worlds | predicted within ±10 points of observed |
| M1-3 | The same at positions 1 and 2, non-pacing worlds | each within ±15 points |
| M1-4 | Pacing rate per width in the pacing world(s) | each within ±15 points of r |
| M1-5 | Total requirement replies | predicted within ±15% of observed |
| M1-6 | World types | at least one world paces, and every other world paces below 2% of its stacked questions |

**How M1 is used.**
- **If M1-1 to M1-5 pass,** M1 is validated for judging interviewer candidates. The candidates are the capture-path
  re-ask and R5.
- **If any fails,** the failure is recorded and M1 is refitted on races 49-52 and judged on race 53 before use.
- M1's deltas are never translated into passes.

## 3. E3 and E2: predictions for `train` v3 (v13) against `sasu_v8`

The measures are from the v13 plan, section 4, with the tools frozen at `6ce9488d1`, plus `heard_by_shape.py`.
- **Pairing.** Paired by task. On the shared validator if there is one, and on all runs otherwise.
- **If `sasu_v8` does not race,** the reference is the median of the harvested agents passing at least 25%.

| | Measure (tool) | Under P-D (races 50, 51) | Prediction for v13 |
|---|---|---|---|
| E3-1 | Distinct properties asked per several-item run (`properties_per_run.py`) | −2.14, −2.28 against `sasu_v8` | within ±0.5 of `sasu_v8` |
| E3-2 | Share of several-item questions naming one property (`question_width.py`) | 89%, 89% (`sasu_v8` 11%, 9%) | at most 20% |
| E3-3 | Failed runs whose first stage is "dialogue, held-back property never asked", passable tasks (`field_divergence.py`) | +6, +7 against `sasu_v8` | at most +3 against `sasu_v8` |
| E3-4 | Share of held-back properties heard, one-item tasks (`heard_by_shape.py`) | race 51: −5.7 points | within ±8 points of `sasu_v8` |
| E3-5 | Share of held-back properties heard, several-item tasks (`heard_by_shape.py`) | race 51: −0.6 points | within ±8 points of `sasu_v8` |
| E2-1 | v13 holds or declines no checkout on a `ruled_out` ruling | (v13 has no such code) | 0, by construction; checked from the trace shapes |
| E2-2 | v12's gate replayed on race 52's placed orders ([replay pipeline](../e2-judge/replay/run_pipeline.sh)) | races 49-51: net −64 | net ≤ 0 (the veto still costs more than it rescues) |

**Reported descriptively, with no prediction:**
- the pass rate and its difference to `sasu_v8` (two agents differ on a median of 13 of 90 tasks);
- the split by world type;
- `HOLD_REPLY`, the end-path re-buy and last-step swaps (the plan's watch items).

## 4. The E2 replay, made reproducible

The replay's inputs used to live in another session's scratch. They are now rebuilt from a public harvest by
[`../e2-judge/replay/run_pipeline.sh`](../e2-judge/replay/run_pipeline.sh) `RACE RAW_DIR WORK_DIR [VERSION ...]`. It
runs `load.py`, `replies.py`, `vocab.py`, `reveals_run2.py`, `searches.py`, `needs.py` and `field_own.py`. These are
copies of the review's engine with the paths made arguments.
- **Race 51.** The rebuilt replay's summary is identical, line for line, to the earlier one (`field_own51.out`). The
  revealed requirements, replies and searches are identical. Two tasks differ in the search-inferred requirement set
  (RS2), from a tie broken by set order, which the replay does not use.
- **Races 49 and 50.** The rebuild result is recorded in [`../e2-judge/README.md`](../e2-judge/README.md).
