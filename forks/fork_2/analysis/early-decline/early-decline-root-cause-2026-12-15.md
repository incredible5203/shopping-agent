# Early declines of fork_2 on tasks of three items and more: the root cause

**Written.** December 15, 2026, by the builder session of fork_2 (v19-v21), on the user's instruction (translated:
"I approve the record corrections. Start with the analysis of the cause of the early declines"). No paid call was
made at first. Later, with the user's approval:
- four requests were sent to ORO's public API (translated: "I approve the EVAL_PROBLEM_LOGS request. Proceed", then
  "I approve the public problem-list query"); section 8 gives their answers;
- a paid test was run ("I also approve the paid evaluation"); section 9 registers it.

Every other figure comes from:
- the recorded race bodies of races 50-54;
- the recorded local runs on the replica;
- the sources.

**For.** The user, and the fork's reviewers (Kevin's and Wesley's sessions), before a next version is planned.

**The question.** Wesley's race-54 readout ([race54-readout.md](../../../../notes/review-fork2-v18-wesley-2026-12-14/race54-readout.md),
D2) found two things:
- **The gap.** `train` declines early (with under 70% of the step limit used) in 24% of its runs on tasks of three
  items and more. Its source, `sasu_v8`, does so in 7%.
- **The line did not help.** v18's raised spend line did not move the share.

It registered the next probe: "what ends those runs: time, which the bodies do not carry, or the agent's own decline
rules".

Statements are marked **MEASURED** or **INFERRED**. Scripts and outputs are in this folder:
- [race_endings.py](race_endings.py) ([out](out/race_endings.out)): the race bodies;
- [local_endings.py](local_endings.py) ([out](out/local_endings.out)): the replica's traces;
- [code_compare.py](code_compare.py) ([out](out/code_compare.out)): the lines, rules and prompts of the source, v17,
  v18 and v21;
- [fetch_problem_logs.py](fetch_problem_logs.py) ([out](out/fetch_problem_logs.out)) and
  [fetch_problems.py](fetch_problems.py) ([out](out/fetch_problems.out)): the requests to ORO's public API
  (section 8);
- [run_cell_ed.sh](run_cell_ed.sh) and [run_wave.sh](run_wave.sh): the paid test (section 9), read by
  [kw_endings.py](kw_endings.py) ([out](out/kw_endings.out); the four-listing baselines in
  [out](out/kw_baselines.out)).

## In brief

1. **The source ends early as often as `train`; it just orders instead of declining** (MEASURED, races 50-54).
   - **Early orders:** about the same share for both (16-29% of runs).
   - **Early declines:** `train` 87 of 454 runs (19%), the source 14 (3%).
   - **When the source declines:** at 94-97% of the step limit (median), that is, when its steps run out. `train`
     declines at 64-86%.
2. **The run decides it, not the validator's clock** (MEASURED; the reading INFERRED). Each task is run on two
   validators.
   - **Twins:** in races 53 and 54, both of `train`'s runs declined early on 9 and 10 tasks. Each pair stopped within
     a median of 4 and 3.5 steps of each other.
   - **By validator:** early declines are spread evenly in four races of five. Race 51 (v8) is the exception, with 2
     of 36 against 11 of 36.
   - **Reading:** wall time differs between validators, so it does not stop two runs at the same step. What the run
     reads, spends and decides does.
3. **`train` stops at about half the length of the source's search** (MEASURED).
   - **Same start:** both agents run the same code-driven start on a task (a median of 18-24 steps that match in role
     and arguments in races 51-54; 4.5 in race 50, which raced v0).
   - **Early declines:** after that start, `train` ran a median of 20-42 more steps, the source 63-78 on the same
     tasks.
   - **Orders and late declines:** after the shared start, the two run about equally long.
4. **Only money and pace end an episode differently in the fork's code; the decline rules are the source's**
   (MEASURED, [section 4](#4-the-routes-to-an-ending-in-the-code-measured)). Shared with the source:
   - the clock rules;
   - the model's decline and its holds;
   - `finish`'s short-cart decline;
   - the loop's system prompt, word for word.

   Only the fork has:
   - the check before every model call, with an estimate that ignores the prompt cache;
   - a line of $0.0377 (v17) or $0.0489 (v18), where the source has $0.078;
   - the soft clause on loop calls past 42.
5. **On the replica, the fork's early declines are rare, and most come from the check** (MEASURED). There are 16 at
   the fork's lines in 1,456 traced baskets.
   - **Starved:** in 13, the check refused the loop's call and `finish` declined the short cart.
   - **The model's own:** 3, after the two holds.

   The replica seldom gets there. Its baskets need a median of 6 loop calls, and its observations are half the size of
   most race worlds' observations.
6. **The cause favoured before the paid test: the check starves the loop on race-sized prompts** (INFERRED; the
   paid test did not confirm it, point 10).
   - **The mechanism:** the loop's estimate is built from the highest prompt cost per character seen in the episode,
     which comes from uncached calls. The loop's prompt is 94-97% cached, so its real cost per character is about 14%
     of that rate. The estimate grows with the prompt. On race-sized prompts it refuses the loop's call while real
     money is still left. The loop then waits until 150 seconds, and `finish` declines the short cart.
   - **Why it is the most likely:** it is the only route in the fork alone that can end a run early, and it is set by
     the run's content, as the twins require.
   - **Not proven:** the race bodies carry no cost.
   - **Three measures count against it:**
     - v18's extra $0.0112 should have moved such a stop later by several loop calls, yet D2 stayed at 23% to 24%;
     - after the shared start, race 54's early declines are shorter than race 53's (32 against 42 steps), although v18
       has more money (different tasks; race 54's observations are about 12% larger);
     - race 53's world `w-3c4469` has replica-sized observations, and `train` still declined early in 20% of its runs
       there.
7. **Not excluded: the model's own decline.**
   - **Same rules and prompt:** the rules are the source's, and so is the loop's system prompt.
   - **What differs:** the fork's brief and plan prompts, and its messages to the model during the run, can still
     change the course of a search.
   - **Invisible in the bodies:** holds and refused calls use no step, so the bodies cannot tell this route from a
     starved loop.
8. **What it costs is small** (MEASURED). On the tasks where `train` declined early, the rest of the field passed 86
   of 2,498 runs (3.4%) and the source 5 of 124 (4.0%, all in race 53). Ending those runs the source's way could win
   about one pass a race at most.
9. **v21 already carries the repair for the starved loop, untested in a race.** F′ estimates the loop's call from the
   cached prefix when it is unchanged ([`agent_v21.py`](../../agent_v21.py) line 2146).
10. **The probes** ([section 8](#8-next)):
    - **Our own race-episode logs are not served.** The user approved the request. ORO answered 404, "Problem logs not
      found", for two early declines, one on each validator.
    - **The public problem lists carry no time or calls.** The user approved both requests. The endpoint now lists the
      current suite's 30 qualifying problems, with no validator results.
    - **The paid test did not confirm the starved loop** ([section 9](#9-the-paid-test-on-race-sized-prompts-registered-before-the-run);
      $2.67). On replica baskets with race-sized pages, v18 starved in 1 basket of 28 and v21 in 1 of 28, short of
      the registered expectation. The source never starved (0 of 23).
    - **Why that does not settle it:** with eight listings a page the loop still makes only 7-8 calls a basket, so
      its prompt never grows as in a long race search. The money explanation is weaker, not refuted, and the race's
      cause stays open between it and the model's own decline.
11. **A side finding of the test.** The fork plans every basket of three items or more on the light model, at its
    line, because the heavy plan's check sets aside $0.00015 for every step left. The source plans on the heavy
    model. On the replica this does not lower the fork's correct orders.
12. **The recommendation:** stop the search for the cause. Its value is small (point 8). Carry the cheap repairs that
    make the money route harmless, whatever its race frequency (section 8):
    - two are already in v19-v21: the starved state (v19's change F) and F′;
    - one is not built yet: the estimate's rate per kind of call.

## 1. Who ends early, and how (MEASURED)

[race_endings.py](race_endings.py), part 1. On tasks of three items and more:
- **Size:** the most common size of a passing cart.
- **Step limit:** the largest step count any harvested run reached.
- **Early:** under 70% of that limit.

These are Wesley's definitions; races 53 and 54 reproduce his D2 exactly.

| Race (fork version) | `train` early declines | Source early declines | `train` early orders | Source early orders | Median share of the limit at a decline, `train` / source |
|---|---|---|---|---|---|
| 50 (v0) | 10 of 62 (16%) | 3 (5%) | 13 (21%) | 13 (21%) | 0.84 / 0.95 |
| 51 (v8) | 13 of 72 (18%) | 0 | 20 (28%) | 17 (24%) | 0.64 / 0.96 |
| 52 (v13) | 8 of 82 (10%) | 1 (1%) | 19 (23%) | 18 (22%) | 0.86 / 0.97 |
| 53 (v17) | 27 of 116 (23%) | 2 (2%) | 19 (16%) | 22 (19%) | 0.68 / 0.95 |
| 54 (v18) | 29 of 122 (24%) | 8 (7%) | 31 (25%) | 35 (29%) | 0.70 / 0.94 |

**In the field `train` is not unusual** (part 2).
- **Above `train`:** in race 54, seven agents decline early more often (27-50%).
- **The strongest agents:** those with 15-18 passes do so in 3-9% of their runs.

## 2. Not the clock (MEASURED; the reading INFERRED)

[race_endings.py](race_endings.py), part 3.

| Race | `train`: tasks where both runs declined early | Step gaps between the two runs | `train`'s early declines by validator |
|---|---|---|---|
| 50 | 2 | 0, 0 | 5 of 31, 5 of 31 |
| 51 | 2 | 5, 23 | **2 of 36, 11 of 36** |
| 52 | 2 | 2, 19 | 4 of 41, 4 of 41 |
| 53 | 9 | 1, 2, 3, 3, 4, 4, 8, 10, 11 | 11 of 58, 16 of 58 |
| 54 | 10 | 0, 1, 2, 2, 3, 4, 4, 6, 7, 7 | 15 of 61, 14 of 61 |

**What decides it.** A run's own content decides it: what it reads, the prompt that results, the money that prompt
costs and what the model concludes. The two runs of one task usually follow the same code-driven start, and the
model behaves alike on both. A stop set by wall time would fall at different steps on two machines.

**Race 51.** Its 2 against 11 is not a slow validator: across the whole field, that validator's runs used their
steps like the others (median share 0.89) and declined early in 6% against 2-5%. It stays unexplained.

**Time is not excluded as a contributor.**
- **Pace:** on the replica, v18 takes 1.34 seconds a step against the source's 0.85-1.01
  ([local_endings.py](local_endings.py), part 5). Its `plan` call takes about 15 seconds an episode against 4.
- **Holds:** after 175 seconds the model's decline is no longer held.

## 3. Where the stop falls (MEASURED)

[race_endings.py](race_endings.py), part 4. For each `train` run, the longest prefix equal in role and arguments to a
source run on the same task (questions to the shopper left out), and the steps each takes after it:

| Race | `train`'s early declines: `train` after the prefix / the source after it | `train`'s orders | `train`'s other declines |
|---|---|---|---|
| 50 | 37.5 / 77.5 | 23 / 27.5 | 72 / 62.5 |
| 51 | 20 / 67 | 26 / 26 | 38 / 41 |
| 52 | 32.5 / 63.5 | 45 / 54 | 78 / 77 |
| 53 | 42 / 76 | 52 / 54.5 | 48 / 59 |
| 54 | 32 / 74 | 36 / 38 | 54 / 49 |

**An example.** Race 54, task `t-2ee4084af7`, four items. Both agents ran the same first 30 steps on both
validators:
- searches for each item;
- five compares;
- the questions;
- searches by brand over several pages.

After that start:
- **`train`** made four more searches and declined at step 35 of 114, on both validators.
- **The source** searched on for 27 to 29 more steps and declined at steps 59 and 61.

## 4. The routes to an ending in the code (MEASURED)

`agent_v18.py` against the source, [`sasu_v8`](../../../../winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py).
The lines, rules and prompt comparisons are read from the files by [code_compare.py](code_compare.py)
([out](out/code_compare.out)).

| Route | v18 | Source | Only in the fork? |
|---|---|---|---|
| The loop stops when steps run out, at 240 seconds on long tasks (`last_turn`), or at its call cap | `turns`, line 13885 | `turns`, line 12590 | No |
| **The money line in the loop's condition** | `cost < spend_cap`: $0.0489 (v18), $0.0377 (v13-v17), from the run caps (lines 26-31) | $0.078 (line 1352) | The value is the fork's (rule 3, December 10) |
| **Soft clause:** loop calls past the base 42 only while the cost is under 70% of the line | line 13887 | none (the cap is a fixed 42) | Yes (package P-E, `4c3d85911`) |
| **Check before every model call** (`fits`) | When cost + estimate exceeds the line, the call is not sent. For the loop that is a miss: the same call is tried again, with 10-second sleeps from the third miss, and the loop leaves at 150 seconds (lines 2150, 13897-13906) | none | Yes (`e3965bbb6`; Wesley's F3) |
| **The estimate** (`call_guess`) | (prompt characters × the highest prompt cost per character seen in the episode + the highest output seen) × 1.25 (lines 2136, 2252) | none | Yes (v3, P-cost, `1aaac159a`) |
| After the loop: `finish` orders a whole cart and declines a short one | lines 12781-12836, `decline_now` 13042 | lines 11732-11783 | No |
| **The model's own decline:** blocked on a confirmed lead, claim notes, open hits, then two holds, which stop after 175 seconds (`can_search_on`) | lines 13655-13672, 4645, 4782 | lines 12384-12401, 4119, 4256 | No (v18 adds one condition to the cart check) |
| **Clock messages to the model:** "Half the time is used" at 130 seconds, "TIME IS NEARLY UP" at 175 | `pace_text`, line 2949 | line 2421 | No |

**After v18.** From v19 on, a loop call refused for every model sets a `starved` state and the loop ends at once,
with no 10-second waits (v19's change F, from Wesley's F3; `agent_v21.py` lines 2228 and 14100). The raced versions
(v0-v18) do not have it.

**The soft clause rarely binds.** It needs 42 loop calls. `train`'s early declines end 20-42 steps after the shared
start, and on the replica its early declines came after 7-24 loop calls (INFERRED).

**The prompts.** The loop's system prompts (`GUIDE`, and `SEVERAL` for several items) are the source's, word for
word. Of the long prompt texts, only `BRIEF` and `PLAN` differ, and neither changed sentence is about ending without a
purchase. Three are new (`CHECK_OTHERS`, `HOLD_REPLY`, `REACH`).

**The other fork-only hold.** `silent_hold` acts at checkout. It searches for a value that a cart line's record leaves
unstated and may swap the line. It does not end a run.

**The heavy-model gate did not change.** A judge may use the heavy model only while cost + $0.02 stays under about
$0.0377, in v17 and v18 alike. So v18's extra money was not spent on heavier judges.

## 5. The replica's traces (MEASURED)

[local_endings.py](local_endings.py) reads every traced basket of three items and more, 1,528 in all, each trace
once.

| Line and rules | Baskets | Early declines | Starved (check refused, then `finish`) | The model's own (after holds) | Other |
|---|---|---|---|---|---|
| $0.0377, fork rules | 888 | 12 (1.4%) | 11 | 1 | 0 |
| $0.0489, fork rules (v18-v21) | 568 | 4 (0.7%) | 2 | 2 | 0 |
| $0.078, fork rules (Wesley's `wide`/`v17w` arms) | 72 | 2 (2.8%) | 0 | 0 | 2, not examined (ended at 14 and 74 seconds) |

**A replica basket.**
- **Median:** 6 loop calls, 79-89 seconds and $0.017.
- **At step 60:** 80-84 seconds and $0.016.

**A starved basket.** The check refused when the real spend was $0.027-0.039 (at v18's line: $0.039), after 7-23
loop calls. The run ended at 117-179 seconds.

**Prices.** Fitted on 24,599 light-model calls: uncached input $0.121, cached input $0.011 and output $0.463 per
million tokens (part 3).
- **The loop's real cost:** a loop call of 45-70k prompt tokens is 95% cached and costs $0.0012 (median; part 2).
- **What the estimate assumes:** its rate is set by uncached calls. Wesley's F3 measured the estimate at the first
  refusal at 6.5 times the loop's last paid call ($0.0081 against $0.0013).

**Observations.**
- **The replica:** a median of 1,750 characters per step (part 4).
- **The races:** 1.5-4.5k per world ([race_endings.py](race_endings.py), part 5). Most worlds are 3.0-4.5k.

## 6. The explanations, weighed (INFERRED)

| Explanation | For | Against or open |
|---|---|---|
| **The clock** | `train` is slower per step on the replica; after 175 seconds a decline is no longer held | Twin runs on two validators stop within a few steps; validators are even in four races; the source has the same clock rules and declines at its step limit |
| **The soft clause** | Only in the fork | It needs 42 loop calls; the early declines come too soon for that |
| **The check starves the loop** (the most likely) | Only in the fork, and the only fork-only route that can end a run early. Set by content, which fits the twins. The main cause of the replica's early declines (13 of 16). Its estimate grows with the prompt, and race prompts grow about twice as fast as the replica's. The source has no check and searches about twice as long after the shared start | No race trace carries cost. v18's extra $0.0112 should have bought several more loop calls, yet D2 stayed at 23-24%, and race 54's early declines are shorter after the shared start than race 53's (different tasks). Race 53's `w-3c4469` (replica-sized observations) still has 20% early declines |
| **The model's own decline** | 3 of the replica's 16. The fork's brief, plan and messages during the run differ from the source's | Its decline rules and the loop's system prompt are the source's. The bodies cannot tell it from a starved loop |

**Conclusion before the paid test.**
- **The most likely cause:** the check before calls, with its cache-blind estimate, starves the loop on race-sized
  prompts before the run's steps are used. `finish` then declines the short cart.
- **What remains possible:** the measures against it are real, so the model's own declines may account for part of
  the gap.
- **What would settle it:** a race trace with cost (section 8).

**After the paid test (section 9).** Its registered prediction failed: on race-sized pages the check starved v18's
loop in 1 basket of 28. That one ending also began with the model's own attempt to decline. The test reproduced
race-sized pages, not race-length searches, so the starved loop is weakened but not refuted.

**The cause of the race's extra early declines stays open,** between:
- a loop starved in long searches;
- the model's own decline.

No public source and no affordable test separates them.

## 7. What it costs (MEASURED)

[race_endings.py](race_endings.py), part 6.

| Race | `train`'s early declines (tasks) | Rest of the field passed on those tasks | Source passed | `train` passed |
|---|---|---|---|---|
| 50 | 10 (8) | 0 of 208 | 0 of 16 | 0 of 16 |
| 51 | 13 (11) | 1 of 506 | 0 of 22 | 0 of 22 |
| 52 | 8 (6) | 2 of 264 | 0 of 12 | 0 of 12 |
| 53 | 27 (18) | 61 of 684 (8.9%) | 5 of 36 | 0 of 36 |
| 54 | 29 (19) | 22 of 836 (2.6%) | 0 of 38 | 1 of 38 |

**Most of these tasks are lost by everyone.** Searching on as the source does won it 5 runs in five races, all in
race 53.

**Where the larger gains lie.** The declines on tasks others pass, where the lacking listing had been shown or
opened (Wesley's race-53 decline-reach readout).

## 8. Next

**Probes (the user's decision):**
1. **Done (December 15, 16:39 UTC, approved by the user): our own episode logs are not served.**
   - **The request:** `POST /v1/public/artifacts/download-url` with `artifact_type` `EVAL_PROBLEM_LOGS`, `train`'s
     agent version, the run id and the problem id ([fetch_problem_logs.py](fetch_problem_logs.py),
     [out](out/fetch_problem_logs.out)). No key was used, and no download URL was stored.
   - **Why it was tried:** the validator stores the agent's returned output with each episode
     (`subnet/validator/episode_emitter.py`). Our output is our trace: refused calls, loop calls, the clock and the
     cost.
   - **The pairing of task and problem:** the harvest does not pair a task with its problem id. In race 54, the
     worlds of the 90 problems sorted by problem id equal the worlds of the 90 tasks sorted by task id, position
     by position, so the k-th task was paired with the k-th problem (INFERRED).
   - **The answer:** 404, `ARTIFACT_NOT_FOUND`, "Problem logs not found", for `t-2ee4084af7` (validator
     `5DZsey`) and `t-24f12f5001` (validator `5E2LP6`). Two further episodes planned were not sent.
   - **What it means:** the endpoint withholds race artifacts with 403 `RACE_IN_FLIGHT` until the race and its
     reveal window are over, so race 54's are no longer withheld. No problem log is stored for these episodes.
     A wrong pairing would return the same 404, so the pairing stays unconfirmed.
   - **Not tried, outside the approval:** the endpoint says qualifying-phase logs are available at once, but those
     are other tasks.
2. **Done (December 15, 16:42 UTC, approved by the user): the public problem lists carry no time or calls.**
   - **The request:** `GET /v1/public/agent-versions/{id}/problems`, once for `train` (v18) and once for the source
     ([fetch_problems.py](fetch_problems.py), [out](out/fetch_problems.out)).
   - **Why it was tried:** each problem's `validator_results` has fields for the sandbox execution time in seconds
     and the number of model calls.
   - **The answer:** HTTP 200 for both, but the list now holds the current suite's 30 qualifying problems (category
     `world`), not race 54's 90. No problem has validator results.
   - **No other source:** the run items carry the task, the episode, the steps and the verdict, but no time, cost
     or call count.
3. **Paid, running (approved by the user):** replica baskets with race-sized observations
   ([section 9](#9-the-paid-test-on-race-sized-prompts-registered-before-the-run)). No shared file is changed.

**Repair directions for a next version, whatever the probes show.** Each is cheap, and each makes the money route
harmless whatever its race frequency:
- **Keep v21's F′** (the cached-prefix estimate of the loop's call).
- **One state for a starved loop** (Wesley's F3, point 8): when the check refuses the loop's call, the loop ends at
  once and the completion runs with the steps and money left, with no 10-second waits. **Corrected while the v22 plan
  was drafted: this is already built.** v19's change F made it (`starved`, [`agent_v21.py`](../../agent_v21.py)
  lines 2228 and 14100; [build log v19](../../build-log-agent-v19.md)), and v20 and v21 carry it. Only v18, the raced
  version, lacks it. In the paid test v21's starved basket ended at once (section 9).
- **The estimate's rate per kind of call,** not the highest rate the episode has seen.
- **The priority stays low** (section 7). The clock rules and decline holds are the source's and are not the subject.

**Recommendation after the paid test (section 9).**
- **Stop the search for the cause here.** Neither the public API nor an affordable test separates the two remaining
  explanations, and the most it could win is about one pass a race.
- **The light plan is a measured difference, not a repair to make blind.** The fork plans every basket on the light
  model at its line. Whether the heavy plan helps in races is not known, and on the replica it does not.

## 9. The paid test on race-sized prompts (registered before the run)

**Approved.** By the user (translated: "I approve the public problem-list query. Proceed. I also approve the paid
evaluation"). Registered here and committed before the first paid call.

**Why.** Section 6's most likely cause makes three predictions on race-sized prompts:
- v18's check starves the loop;
- v21's F′ does so less;
- the source, which has no check, never does.

The replica's baskets have about half the race's observation size (section 5), which would explain why the check
seldom starves the loop there.

**The design.**
- **Race-sized prompts:** add the replica's existing opt-in variant `page_size_8` (eight listings a page, as in race
  33) to the basket cells' `race48_contract,subject_shopper`. On the replica's recorded cells this makes a search step
  4.0-4.4k characters instead of 2.1-2.3k, the size of race 54's. No shared file is changed. The cells are defined in
  [run_cell_ed.sh](run_cell_ed.sh) and the wave in [run_wave.sh](run_wave.sh).
- **Checked without a model call:** a run with the runner's `--dry` built the six-item world with page size 8 and the
  race-48 contract, and v18's episodes ran without an error.
- **The arms:**
  - v18, `9ea1bde8…`, the version that raced in race 54;
  - v21, `68b81645…`, with F′;
  - the source, `5f958d10…`, the public bytes.
- **The cells:**
  - KW6, six-item baskets, seeds 0-3: 16 baskets an arm;
  - KW4, four-item baskets, seeds 0-1: 12 baskets an arm;
  - 84 baskets in all.
- **The limits:** each run is capped at $0.28 (the fork's arms, KW6), $0.30 (the fork's arms, KW4) or $0.36 (the
  source). The caps add up to $5.60, inside the $5.64 left in ledger D-F2-1.
- **The measures,** read from the agent's traces by [local_endings.py](local_endings.py)'s rules, for each arm:
  - early declines by cause (starved, the model's own, other);
  - refused loop calls;
  - loop calls, cost, the clock at the end and goals met.

**Registered expectations.** The most likely cause holds if all three are met:
- **E1:** v18 has at least 2 starved endings in its 28 baskets. A starved ending is a refused call, then `finish`
  declines.
- **E2:** v21 has fewer starved endings than v18.
- **E3:** the source has no starved ending, since it has no check. Any early decline of the source is the model's own.

**The reading, registered.**
- **If v18 has no starved ending (0 of 28):** the money explanation loses its support on race-sized prompts, and the
  model's own decline becomes the likelier cause.
- **If E1 holds and E2 fails:** F′ does not repair it, and the starved state of section 8's repair directions comes
  first.

### The results (added after the run)

**The run.** December 15, 16:57-17:41 UTC, on build `7e3301b33`. All 18 runs exited 0, giving 84 baskets.
- **The cost:** $2.6738 (the source $1.5127, v18 $0.5902, v21 $0.5708).
- **The ledger:** D-F2-1 now stands at **$40.0311 of $43**.
- **Readers:** [kw_endings.py](kw_endings.py) ([out](out/kw_endings.out)), with the same reader on the four-listing
  baskets of the same arms ([out](out/kw_baselines.out)).

**A fault of the test, set apart.** In 5 of the source's 28 baskets the runner refused 96 calls, because the run's cap
could not reserve them; the agent saw them as failed calls.
- **Why:** the source spends 3-4 times what the fork spends on a basket ($0.049-0.061 against $0.013-0.021, medians),
  so its run cap of $0.36 was too low.
- **What it affected:** its 3 early declines were all in those baskets, and say nothing about the source.
- **What was done:** they are left out below.

| Cell, arm | Baskets | Correct | Declined | Early declines (starved / model's / other) | Starved at any step | Baskets with a refused loop call | Baskets where the model tried to decline | Light plans | Median loop calls, cost, end clock |
|---|---|---|---|---|---|---|---|---|---|
| KW4, v18 | 12 | 3 | 0 | 0 | 0 | 0 | 2 | 12 | 5, $0.0135, 76 s |
| KW4, v21 | 12 | 3 | 0 | 0 | 0 | 0 | 2 | 12 | 6.5, $0.0134, 78 s |
| KW4, source | 9 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 5, $0.0492, 87 s |
| KW6, v18 | 16 | 1 | 1 | 1 (1 / 0 / 0) | 1 | 4 | 3 | 16 | 8, $0.0210, 110 s |
| KW6, v21 | 16 | 1 | 1 | 1 (1 / 0 / 0) | 1 | 2 | 2 | 16 | 7, $0.0199, 111 s |
| KW6, source | 14 | 0 | 2 | 0 | 0 | 0 | 2 | 0 | 7.5, $0.0612, 100 s |

**The expectations.**
- **E1 not met:** v18 starved in 1 basket of 28.
- **E2 not met:** v21 starved in 1, as v18 did.
- **E3 met:** the source never starved (0 of 23).

**The two starved endings.**
- **v18, KW6 seed 2.**
  - At 102 seconds the model itself called the refusal ("Items 3 and 6 have no fitting listing…"). The code did not
    let it through.
  - From about 130 seconds the check refused the loop's calls, with $0.0396 spent.
  - `finish` declined at 160 seconds, at step 125 of 188.
- **v21, KW6 seed 3.**
  - At 135 seconds, with $0.0427 spent, the check refused the loop's call on F′'s estimate of $0.0065.
  - The money had run out; the estimate was not inflated (the old one would have been $0.0104).
  - `finish` declined at step 71 of 188.

**The reading, as registered.** The starved loop's prediction fails on the replica with race-sized pages.
- **Why it is not refuted:** even with eight listings a page the loop makes only 7-8 calls a basket (median), so its
  prompt never grows as in a long race search. The test reproduced race-sized pages, not race-length searches.
- **The baseline:** eight-listing pages did not make starving more common
  ([out](out/kw_baselines.out)). On four-listing six-item baskets v19 starved in 2 of 16 and v21 in 1 of 16, and on
  baskets of 3-5 items v18 starved in 1 of 124.

**Side findings.**
- **The light plan.** Every arm at the fork's line planned nearly every basket on the light model, on four-listing
  pages too. `wide`, the fork's rules at the source's line, never did.
  - **Why:** `heavy_plan_fits` sets aside $0.00015 for every step left. On a basket of 98-188 steps that alone takes
    $0.015-0.028 of the $0.0377 heavy ceiling.
  - **Effect on the replica:** none on correct orders. On K3, v18 ordered correctly in 19 of 36, `wide` in 12 of 36.
- **The money gap.** The source spends 3-4 times what the fork spends on a basket.
- **The model's own decline attempts are close.** The model tried to decline in 5 of 28 baskets for v18, 4 of 28 for
  v21 and 2 of 23 for the source.

## Limits

- **The step limit** is read from the harvested runs, so it can be read too low. "Early" is relative to it.
- **The replica's baskets** are made of single-item tasks, and their loops run few calls. Its measures show the
  mechanism, not its race frequency.
- **The versions differ by race:** races 50-54 raced v0, v8, v13, v17 and v18. Every one of them has the check
  before calls, the run-cap line and the soft clause.
