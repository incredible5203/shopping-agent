# fork_2: why `train` declines after hearing a held-back requirement

**Done by.** Wesley's Claude session, December 15, 2026 (finished 21:39 UTC), in this folder, on the user's
instruction (translated: "Proceed with the analysis of the cause of declining after hearing"). Free and read only: no
paid call, no request to any outside service, nothing changed under `forks/`, in `AGENTS.md` or in another session's
folder. Agent sources were read as text. Statements are marked **MEASURED** or **INFERRED**. A context-free reader
checked a first draft against its sources; its corrections are in this text.

**The question.** My phase R record ([phase-r-results.md](../fork2-v22-phase-r-wesley-2026-12-15/phase-r-results.md))
found that `train` declines after hearing a held-back requirement more often than the race's best agents, and on tasks
with a passing order more often than its source (sections 3 and 4). It sized the gap at about 4 to 5 passes in races
50-54 and named the cause as the next question (section 6).

**The data.** As in phase R: the builder's v21 replay folders for races 50-54
(`/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-replay<RACE>/`), their reveal parse (which requirement a reply
states) and the pipeline's needs files (each task's items, and the item each listing belongs to).
- **"Heard"** is phase R's reading: a reply holds a held-back requirement the parse recognises, with `ref` reveals
  left out.
- **"Early"** is under 70% of the task's step limit, read as the largest step count of any harvested run of the task.
- **A "passing line"** is a line of a passing order of the same task in the same race.
- **The best five** are the five agents with the most passes in each race, `train` and the source left out.
- **The agent sources read** are `forks/fork_2/agent_v8.py`, `agent_v18.py` and `agent_v21.py`, and the source's
  public bytes (`winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py`).

## In brief

1. **In race 54, the only race of v18, `train` declines after hearing about as often as the others** (MEASURED). On
   tasks with a passing order, 6 of its 28 runs that heard a requirement declined (21%), the source's 5 of 23 (22%)
   and the best five's 26 of 123 (21%). Phase R's measure (a decline with a passing line seen) gives 5, 3 and 4.2 an
   agent: an excess of 2 runs over the source and 0.8 over the best five, which one race cannot tell from noise.
2. **The five-race excess is runs that stopped early, in races 51 and 53** (MEASURED). Over races 50-54 `train` has 32
   such declines and the source 24. 12 of `train`'s ended early, none of the source's. Without them, `train` has 20
   and the source 24. 11 of the 12 are in race 51 (v8, 6) and race 53 (v17, 5).
3. **Race 51's early stops come from one validator, during what the builder's record calls a credit outage**
   (MEASURED; the path INFERRED).
   - Over all tasks, `train` declined early in 19 of its 90 runs there and in 2 of 90 on the other validator.
   - Five of the 19 called the refusal right after their questions, with no search after them. `train` has no such
     ending in races 50 or 52-54.
   - **The path, as the code reads.** When the model cannot be reached, the loop ends. The search that needs no model
     is skipped while the agent's own spend is low, and `finish` declines an empty or short cart. v18 and v21 keep
     this path. The bodies carry no clock or cost, so they cannot confirm it.
4. **Race 53's five early declines after hearing came on three tasks** (MEASURED).
   - **Four runs, on two three-item tasks.** The cart held a line for the item the requirement named; another item
     had none.
   - **One run on a one-item task.**
   - **Both validators stopped alike.** Early declines over all tasks are the builder's early-decline subject, and
     their cause is still open.
5. **The late declines are shared with the source and the best five** (MEASURED): 20, 24 and 19.4 an agent, with the
   same mix:
   - a missing item's passing line shown or compared but not carted: 10, 9 and 8.0;
   - a full cart turned down: 5, 8 and 5.6;
   - a passing line never seen: 3, 5 and 4.4;
   - a passing line opened but not carted: 2, 2 and 1.4.
6. **Three other readings were tested and are not the cause** (MEASURED):
   - requirements stated as bounds ("at least 84 cm");
   - a joining word carried into the value ("showing moccasin");
   - a search row whose text disagrees with the listing's page.
7. **What it means** (INFERRED).
   - **Not where v18 falls behind.** Declines are still `train`'s largest single loss among its heard runs in race 54
     (6 of 14), but at the others' rate. Where it falls behind is in orders that fail: 8 of 28, against 3 of 23 and
     16 of 123.
   - **The hearing gap holds.** On tasks with several held-back requirements, `train` heard all of them in 1 of 16
     runs in race 54, against 4 of 15 and 13 of 71.
   - **Phase R's section 4 overstates the decline part for v18.** A dated correction is added there.

   > **Correction, December 16** (the [failed-orders record](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md), sections 1 and 5; added by the builder session, which finished that
   > record on the user's instruction). "8 of 28, against 3 of 23 and 16 of 123" compares different tasks, because which
   > runs hear a requirement differs by agent.
   > - **Paired on the same tasks,** the source would have passed 1.0 of `train`'s eight failed orders and the best five
   >   1.4, and `train` none of the source's three.
   > - **The eight are mostly tasks every agent fails.** Four are on two tasks where 2 of 92 runs passed.
   > - **No v18-specific defect lies behind them.** The five process misses follow pacing replies, whose deferred
   >   properties the whole field drops, a candidate for question allocation (G).

## 1. Where the declines after hearing fall (MEASURED)

[`d1_shape.py`](scripts/d1_shape.py), [out](out/d1_shape.out), section "by race". Runs that heard a held-back
requirement, on tasks with a passing order; "failed otherwise" are orders the grader failed.

| Race (`train`'s version) | `train`: heard; declined (early); passed; failed otherwise | Source | Best five (totals) |
|---|---|---|---|
| 50 (v0) | 50; 2 (0); 31; 17 | 52; 3 (0); 33; 16 | 274; 9 (0); 204; 61 |
| 51 (v8) | 43; 13 (6); 18; 12 | 47; 9 (0); 26; 12 | 238; 37 (0); 148; 53 |
| 52 (v13) | 46; 0; 27; 19 | 47; 0; 38; 9 | 247; 9 (4); 181; 57 |
| 53 (v17) | 33; 11 (5); 15; 7 | 30; 7 (0); 19; 4 | 148; 23 (2); 103; 22 |
| 54 (v18) | 28; 6 (1); 14; 8 | 23; 5 (0); 15; 3 | 123; 26 (1); 81; 16 |
| All | 200; 32 (12); 105; 63 | 199; 24 (0); 131; 44 | 1,030; 104 (7); 717; 209 |

- **The excess over the source is in races 51 and 53** (+4 each), and there it is the early stops.
- **In race 54 the decline rates are level:** 21%, 22% and 21%. `train`'s heard runs fail more by ordering instead:
  8 of 28 (29%: 5 process misses, 3 orders judged `request_not_met`), against 3 of 23 and 16 of 123 (13% each).

  > **Correction, December 16** (the [failed-orders record](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md), sections 1 and 5; added by the builder session, which finished that
  > record on the user's instruction). "8 of 28, against 3 of 23 and 16 of 123" compares different tasks, because which
  > runs hear a requirement differs by agent.
  > - **Paired on the same tasks,** the source would have passed 1.0 of `train`'s eight failed orders and the best five
  >   1.4, and `train` none of the source's three.
  > - **The eight are mostly tasks every agent fails.** Four are on two tasks where 2 of 92 runs passed.
  > - **No v18-specific defect lies behind them.** The five process misses follow pacing replies, whose deferred
  >   properties the whole field drops, a candidate for question allocation (G).
- **Phase R's measure, by race** ([`d6_phase_r_by_race.py`](scripts/d6_phase_r_by_race.py),
  [out](out/d6_phase_r_by_race.out)): declines after hearing with a passing line seen anywhere in the run. For
  `train` / the source / the best five an agent, races 50-54 give 2 / 3 / 1.8, 8 / 4 / 4.8, 0 / 0 / 1.2,
  11 / 7 / 4.4 and 5 / 3 / 4.2. The five races give phase R's 26, 17 and 16.4.
  - Excess over the source by race: −1, +4, 0, +4, +2.
  - Excess over the best five: +0.2, +3.2, −1.2, +6.6, +0.8.

## 2. How far the declining runs had come (MEASURED)

[`d4_blockers.py`](scripts/d4_blockers.py), [out](out/d4_blockers.out). For each declining run, each item of the task
is read at the decline: a line of that item in the cart, or how far a passing line of that item had come (opened,
compared, shown in a search, never seen). The table gives the furthest any missing item had come.

| Declines after hearing | All | Early | Late: every item carted / opened / compared / shown / never seen |
|---|---|---|---|
| `train` | 32 | 12 (compared 2, shown 7, never seen 3) | 20: 5 / 2 / 6 / 4 / 3 |
| Source | 24 | 0 | 24: 8 / 2 / 2 / 7 / 5 |
| Best five (an agent) | 104 (20.8) | 7 (1.4) | 97 (19.4): 28 / 7 / 16 / 24 / 22 |

- **The late declines are alike in number and shape.**
- **The passing runs open a passing line of the heard item** ([`d2_rows.py`](scripts/d2_rows.py),
  [out](out/d2_rows.out)). Of the passing runs shown one after the hearing:
  - `train`'s opened one in 94 of 96;
  - the source's in 110 of 119;
  - the best five's in 630 of 650.

  The declining runs shown one mostly compared it or left it: `train`'s opened one in 3 of 18, the source's in 4 of
  14, the best five's in 18 of 68.

## 3. Race 51: early stops on one validator (MEASURED; the path INFERRED)

[`d5_after_questions.py`](scripts/d5_after_questions.py), [out](out/d5_after_questions.out).

- **The validator.** Over all tasks of race 51, `train` declined early in 19 of its 90 runs on validator `5E2LP6` and
  in 2 of 90 on `5CAQAg`.
  - The source raced on `5CAQAg` and `5Et5W6` that day and declined early in none of its 180 runs.
  - Of the 19, 7 heard a requirement and 8 were on tasks with a passing order. 6 did both: race 51's 6 early declines
    after hearing, all on this validator.
  - For 5 of the 19, another run of the same task, `train`'s or the source's, passed.
- **Ending right after the questions.** 5 of the 19 runs called the refusal at the step after their last question,
  with no search, open or cart call after the questions. 4 of the 5 had heard a requirement.
  - On that validator that day, 6 of 720 runs ended this way, 5 of them `train`'s.
  - `train` has no such ending in races 50 or 52-54.
- **What the other runs of those five tasks did.** Each task has three other runs: `train`'s run on the other
  validator and the source's two.
  - **2 tasks** (`t-059c7777b5`, `t-9136caae6f`): all three passed. In `t-9136caae6f`, `train`'s other run got the
    same three replies to its three questions, then searched on and passed ([`d7_cases.py`](scripts/d7_cases.py),
    [out](out/d7_cases.out)).
  - **2 tasks**: all three ordered and missed a process requirement.
  - **1 task**: all three declined.
- **The builder's reading.** The builder's race-51 record names that validator tao.bot. It says `train`'s run there
  fell "during the credit outage" (section 2), and puts its shorter declines down to degraded inference (section 6,
  "The outage"): [failure-mechanisms-race51](../../forks/fork_2/analysis/failure-mechanisms-race51-2026-12-12.md).

**How the code ends a run this way** (read as text; the same in v8, v18 and v21):
- **(a) The model cannot be reached.**
  - **A key-spent answer** sets `no_credit` (v8 lines 2175 and 2183), and the loop ends at once (v8 line 14051, v18
    13899, v21 14100).
  - **Other failed calls**, from the third miss on, make the loop wait 10 seconds a miss. It ends once the run's
    clock, counted from its start, has reached 150 seconds (`outage_by`; at once if a miss comes later): v8 lines
    14053-14056, v18 13901-13904, v21 14102-14105.
  - **v21 also ends the loop at once when its own money check refuses every model** (`starved`, v19's change F). This
    is the agent's estimate, not the provider.
- **(b) Then the model-free search is skipped.** `end_episode` runs `code_pass`, the search and open steps that need
  no model. `code_pass` returns at once unless the agent's own spend is within one light call of its line
  (`cost + light_room <= spend_hard`: v8 line 13992, v18 13840, v21 14041).
- **(c) `finish` declines.** It finds an empty or short cart and nothing proven, and calls `decline_now` (v8 lines
  12888-12940, v18 12781-12826, v21 12870-12938).

**The other path.** The model itself calls the refusal, and its holds have lapsed: they stop after 175 seconds of the
run's clock (the builder's [early-decline record](../../forks/fork_2/analysis/early-decline/early-decline-root-cause-2026-12-15.md),
section 4). Nothing here shows a slow validator. The same record found that validator's runs used their steps like
the others' in race 51 (its section 2).

**What the bodies can and cannot show.** They carry no clock, cost or model trace, so they cannot confirm either path.
A credit outage, as the builder's record names it, is path (a)'s first case.

**The design assumption in path (a)** (INFERRED): that the loop ends only when the agent's own budget is spent. The
fallback that searches without the model is gated on that spend. A loop that ends for another reason skips it with
money and steps left. Other reasons are:
- the model cannot be reached;
- a starved loop whose estimate runs above the real cost (the early-decline record, point 6, still open for races
  53-54).

**Whether that fallback would have found the line is not known.** Its own steps stop at a clock limit (`hunt_by`) and
when the run is short of time (`rushed()`).

## 4. Race 53: early stops on three-item tasks (MEASURED)

`train`'s 5 early declines after hearing in race 53 fall on three tasks, on both validators alike:
- `t-0edc8640b3`, both runs, at 64% and 61% of the limit;
- `t-55005d1b3c`, both runs, at 65% and 55%;
- `t-235af47e56`, one run, just under 70% (32 of 46 steps).

**The heard item had a line in the cart.** In the four runs on the three-item tasks, the cart held a line for the
item the heard requirement named, and another item had none ([out](out/d4_blockers.out); the carts in
[out](out/d7_cases.out)).
- **`t-0edc8640b3`.** The heard item was the furniture cover ("green"), and both runs had carted its passing line.
  Both had carted an accent chair too, one of them a passing line. The sofa cover was still missing: one run never saw
  a passing line for it, and the other was shown one.
- **`t-55005d1b3c`.** Both runs had carted a light fixture, the heard item, and a bulb. No passing order held either
  line. The LED item was missing, its passing line shown.
- **Long searches.** These four runs searched 22 to 40 times after hearing ([out](out/d1_shape.out) gives the
  medians; the per-run counts are in `out/d1_rows.pkl`).

**Early declines over all tasks** ([out](out/d5_after_questions.out)).
- **Race 53.** `train` declined early in 12 and 16 of its 90 runs per validator, the source in 1 and 1. For 5 of
  `train`'s 28, another run of the same task, `train`'s or the source's, passed.
- **Race 54 (v18).** These stops did not end: `train` declined early in 15 and 14 of its 90 runs, the source in 3 and
  5. But only 1 of the 29 heard a requirement on a task with a passing order, and for only 1 did another run of
  the same task, `train`'s or the source's, pass.

This is the builder's early-decline subject. There the cause stays open between a starved loop and the model's own
decline. v19-v21 carry the starved state (F), and v21 the cached-prefix estimate (F′).

## 5. Readings tested and rejected (MEASURED)

- **Bounds** (all tasks, not only those with a passing order; [out](out/d1_shape.out), last section).
  - **`train`.** When the first requirement heard is a bound ("at least 84 cm", "at most 9 size"), it declined in 11
    of 54 runs (20%); after a plain value, in 60 of 248 (24%).
  - **The others.** The source: 25% and 21%. The best five: 13% and 18%.
- **A joining word carried into the value** ([`d3_connective.py`](scripts/d3_connective.py),
  [out](out/d3_connective.out); the case in [out](out/d7_cases.out)).
  - **The case.** In race 50, `t-7ba534058f`, the shopper said "I need style showing moccasin". `train` then searched
    "green showing moccasin" and "showing moccasin" (no listings) and declined. A compare it had made after the
    hearing showed a passing line with "style=moccasin".
  - **How often.** A later search or message held the joining word before the value in 11 of `train`'s 301 heard runs
    (3.7%), 9 of the source's 303 (3.0%) and 34 of the best five's 1,539 (2.2%). 8 of `train`'s 11 passed.
- **A search row that disagrees with the page** ([out](out/d7_cases.out)).
  - **The case.** In race 53, `t-c7604a2cfb`, a passing line's search row reads "Brand :V380Color: White…", while its
    page has `color` = `cream`, the requirement heard. Both `train` runs and one source run declined, and none of the
    four runs opened a passing line. The other source run passed: it compared a passing line and carted it.
  - **What the word reading sees.** The row runs its words together ("V380Color: WhiteMaterial"), so
    [`d2_rows.py`](scripts/d2_rows.py) reads it as stating neither the value nor the property.
  - **Not a general separator** ([out](out/d2_rows.out); bounds left out, each run read by its best-reading passing
    line).
    - **The declining runs.** In every declining run of `train` and the source shown a passing line of the heard item,
      that line's page stated the value. Its row did in 8 of `train`'s 17 runs.
    - **The passing runs.** They opened or compared the line whether its row stated the value or not. `train`'s did so
      in all 41 runs whose row stated it and in all 42 whose row did not.

## 6. What it means (INFERRED)

1. **For v18, declining after hearing is not where heard runs fall behind.** In race 54 `train` declines after hearing
   about as often as the others. Its heard runs fall behind in orders that fail: process misses, and orders judged
   `request_not_met`.

   > **Correction, December 16** (the [failed-orders record](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md), sections 1 and 5; added by the builder session, which finished that
   > record on the user's instruction). "8 of 28, against 3 of 23 and 16 of 123" compares different tasks, because which
   > runs hear a requirement differs by agent.
   > - **Paired on the same tasks,** the source would have passed 1.0 of `train`'s eight failed orders and the best five
   >   1.4, and `train` none of the source's three.
   > - **The eight are mostly tasks every agent fails.** Four are on two tasks where 2 of 92 runs passed.
   > - **No v18-specific defect lies behind them.** The five process misses follow pacing replies, whose deferred
   >   properties the whole field drops, a candidate for question allocation (G).
2. **The excess in phase R's section 4 belongs to older versions.** Section 4 sized the decline gap at "about 9 to 10
   runs, about 4 to 5 passes" over races 50-54.
   - **Where it lies.** Most of it is the early stops of races 51 (v8) and 53 (v17).
   - **For v18.** It is 1 to 2 runs in race 54, under one pass.
   - **The hearing gap is different.** It holds in race 54 (1 of 16, against 4 of 15 and 13 of 71). At half a pass for
     each run lifted, it is worth about one to one and a half passes in that race.
   - A dated correction is added to phase R's record.
3. **For v22's scope.**
   - **Kept.** Question allocation (G) and the process requirement (H) remain the subjects phase R named.
   - **Not supported.** v18's race gives a rule about declining after hearing almost nothing to act on.
   - **Elsewhere.** The early stops belong to the builder's early-decline work.
4. **One design point for the builder, untested.** The model-free search could run whenever the loop ends with steps
   left, not only once the agent's own spend nears its line.
   - **Reach in these races.** It touches race 51's early stops on that validator; for 5 of those 19, another run of
     the same task passed. It also touches any starved loop with money left.
   - **Before building it:** test it on a replica fixture where the model calls fail after the questions.

## 7. Limits

- **One race of v18.** Race 54 has 28 heard runs of `train` on tasks with a passing order; an excess of a few runs
  cannot be excluded.
- **No clock, cost or model trace in the race bodies.** Race 51's path is inferred, and race 53's cause stays open.
- **Passing lines** are the lines of passing orders, mapped to items by the needs file. A line can satisfy the grader
  without being in any passing order.
- **"Heard"** rests on the pipeline's reveal parse, as in phase R.
- **The best five** are chosen by their passes in each race, so their rates are biased upward.

## 8. Scripts and outputs

All in this folder. They read the builder's replay folders and nothing else, and write only to `out/`.

| Script | What it does | Output |
|---|---|---|
| [`d1_shape.py`](scripts/d1_shape.py) | runs that heard a requirement: how they ended, where they stood, what they did after hearing; by race; bounds | `out/d1_shape.out`, `out/d1_rows.pkl` |
| [`d2_rows.py`](scripts/d2_rows.py) | the heard item's passing lines: the row and the page against the requirement; opened or compared | `out/d2_rows.out`, `out/d2_rows.pkl` |
| [`d3_connective.py`](scripts/d3_connective.py) | a joining word of the reply carried into a later search or message | `out/d3_connective.out` |
| [`d4_blockers.py`](scripts/d4_blockers.py) | each item at the decline: carted, or how far its passing line came; early and late | `out/d4_blockers.out`, `out/d4_rows.pkl` |
| [`d5_after_questions.py`](scripts/d5_after_questions.py) | early declines by validator; declines right after the last question; the other runs of those tasks | `out/d5_after_questions.out` |
| [`d6_phase_r_by_race.py`](scripts/d6_phase_r_by_race.py) | phase R's two sized gaps, race by race | `out/d6_phase_r_by_race.out` |
| [`d7_cases.py`](scripts/d7_cases.py) | the evidence for the cases quoted in sections 3-5 | `out/d7_cases.out` |

Each runs as `python3 -I -B scripts/<name>.py REPO_ROOT WORK_ROOT 50 51 52 53 54`, with `WORK_ROOT` the builder's
`/work/_tensor/oro/local-runs/anthony-2026-12-15`; `d7_cases.py` takes no race list.
