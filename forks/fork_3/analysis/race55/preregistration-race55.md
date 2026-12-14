# Race 55 readout for fork_3 v0: definitions and readings, registered before the submission

**Registered.** December 14, 2026, about 11:40 UTC, by Kevin's builder session. That is before fork_3 v0 is
uploaded, and before race 55 exists. This is judge 5 of
[the fork plan](../../../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md) (section 7).

**The user's instruction** (translated): "Submit to race 55 on ridge/hot1. Register the readout and run the hotkey
checks."

**The candidate.** `forks/fork_3/agent_v0.py`: 894,830 bytes, SHA-256 `45b23a83…`. It is XING v2 with F0, F1 and F3
([build log](../../build-log-agent-v0.md)). Its race-55 version id is recorded from the receipt.

**Correction (December 14, 2026, about 17:40 UTC; approved by the user).** Two notes below say "where the light model
plans": "What follows from the build" and R7's expectation. They mean that the plan call goes to the light model. That
call returned a plan in only 2 of 13 cases in judge 4: 11 stopped at the light model's token limit, 10 of them with
nothing ([Wesley's v0 review](../../../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-v0-review.md), section 3;
[assessment](../../../../notes/xing-v2-vs-fork2-wesley-2026-12-14/assessment-kevin.md)). The registered measures,
readings and ranges are unchanged.

**What is predicted, and what is not.**
- **No level is predicted.** The matrix did not predict fork_2's races.
- **What follows from the build.** v0 is XING v2 except for the guard. Its measured costs are:
  - two goals at four and at five goals, where the light model plans;
  - the heavy judgments a ceiling refuses.
- **Its measured gain** is none on the replica. In a race it would come from episodes the validator no longer stops
  (25 of XING v2's in race 53).

## The control inside the race

XING v2 (`06b1adc2-…`) was carried into race 54 as the incumbent. Every measure below is v0 against XING v2 on the
same races' tasks.

If XING v2 is not in race 55's harvest:
- `sasu_v8` and the harvested median of each world stand in;
- the readings that need the paired control (R3, R5, R7) are marked weaker.

## Measures, baselines and readings

Baselines are XING v2's own, in races 51, 52 and 53.

| Measure | How it is computed | XING v2, races 51 / 52 / 53 | Reading for v0 in race 55 |
|---|---|---|---|
| R1. Carried into race 56 | the version is among race 56's qualifiers | carried in all three | carried: a window has started |
| R2. Raw passes against the anchor | `race_record.py` | +0.7 / +12.6 / +8.6 runs | at the anchor or above is safe; the lowest carried score has been 1.9 to 2.4 runs under it |
| **R3. Passes against XING v2, total** | passes of 180, the same race | — | **−6 or lower:** F1 costs more in a race than it measured; the plan's section 8.2 arms come first. **−5 to +5:** not decided by one race; hold v0. **+6 or higher:** the guard's stops are worth more than its costs; hold v0 |
| **R4. Runs the validator stopped** (`end_reason` `budget_exhausted`) | `cutoff.py` | 0 / 0 / 25 | **0. One or more falsifies "F1 keeps the run under the cap", the change's reason for being.** No further fork_3 submission until it is traced |
| R5. Worst world against XING v2 | `by_world.py` (XING v2 as the reference) | — | −5 or lower in any world: a world condition the guard hurts; trace it before the next version |
| R6. By the shopper's message budget (two, three) | `by_world.py`, worlds grouped by budget | XING v2 against `sasu_v8`: +22 runs over the budget-two worlds, −4 over the budget-three worlds (three races) | reported. v0 changes nothing of the interview, so the split should follow XING v2's |
| R7. By number of items (1, 2, 3, 4 or more) | `by_items.py` | XING v2, three races: 95/176, 29/92, 28/164, 10/108 | reported. Expected: one to three items within ±3 of XING v2; four items or more at −4 to +2 (the light model plans there; XING v2's stopped runs were also there) |
| R8. Steps left at the end, tasks of four items or more | `by_items.py` | median 33.5 steps left (three races) | reported. With a starved loop it would rise; rule 2a is meant to keep it level |

**The noise.** The noise of one 180-run total was 2 to 4 runs in races 49-52, and the thresholds of R3 and R5
follow the v17 readout's. One race decides little.

## What each outcome leads to

- **R4 at 1 or more:** stop. Trace the run's spend, and submit no further fork_3 version until the guard is
  corrected.
- **R3 at −6 or lower:** the next version tests the arms of section 8.2 first:
  - the heavy model's plan at four goals, with the light model's judgment;
  - which heavy call gives way at two and three goals.
- **R3 within ±5, and R1 carried:** hold v0. Build F2 and the other candidates offline, each with its own evidence.
- **Not carried (R1):** the readings are recorded. The plan's section 10 decides what comes next.

## How to run it

After race 55's bodies and index are public:
1. **Harvest the race.** Use the team's harvest, or `harvest_agent_race.py` for v0 and XING v2 into a raw folder
   in the harvest layout.
2. **Build the runs:** `build_runs.py OUT_DIR 55=RAW`.
3. **Run the readers** in `notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/`, each with the cache:
   - `by_world.py CACHE 55 <v0 agent name> XING`;
   - `by_items.py CACHE 55 <v0 agent name>,XING`;
   - `cutoff.py CACHE <v0 agent name> 55 55=RAW`.
4. **Read R1 and R2** with `race_record.py <v0 agent name>,XING 55 <index files>`.

**The instruments are frozen as committed in `58ff7c3a7`:** `harvest_agent_race.py`, `build_runs.py`,
`by_world.py`, `by_items.py`, `cutoff.py` and `race_record.py`, each unchanged since. The readings above do not
change after the upload.

## Addendum (December 14, 2026, 11:40 UTC): the race is 54

The user uploaded v0 at 11:34:27 UTC, while race 54's qualifying was open.
- **Status.** It qualified (`ELIGIBLE`, 0.8833) and is among race 54's qualifiers as agent `me`, version
  `06b1fd44-3a9a-706c-8000-6b115b672865`.
- **What applies to race 54.** Everything above, unchanged, with "race 55" read as "race 54" and "race 56" as
  "race 55".
- **If v0 is carried into race 55,** the same readout is run again there.
- **Nothing has been read of race 54.** Its qualifying is still open, and no result of it exists.

