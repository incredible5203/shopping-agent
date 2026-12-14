# XING v2 against fork_2: what it does better, whether the fork_2 line can pass it, and how to fork it

**Written.** December 14, 2026, 03:30 to 05:00 UTC, by Wesley's Claude session, on the user's instruction of that
morning: XING v2's code is published; find what it does better than our miner; fork_2 v18 is about to be built; if
XING v2 is better than what v18 is planned to be, and a v19 could not pass it because of the mechanism, work out
how to fork XING v2 with our better points.

**For.** The user; Kevin's builder session, which owns the fork builds; Anthony.

**What was read.** XING v2's published source, its published ancestors, fork_2 v17 and its source `sasu_v8`; the
public bodies of races 51, 52 and 53 for XING v2, `sasu_v8` and our line (race 53 was harvested for this study,
20 agents); the public race index of races 49 to 53. No downloaded source was executed or imported, and no paid
run was made.

Every number comes from a script in [`scripts/`](scripts/) with its output in [`out/`](out/), or from a record
named beside it. Statements are marked **MEASURED** (public race data, or a script over the sources), **READ** (in
code) or **INFERRED** (my reasoning from them).

## Verdict in brief

1. **XING v2 is better than v17, and better than v18 is measured to be.** One unchanged version in three races:
   49, 71 and 42 passes of 180, which is 0.7, 12.6 and 8.6 runs over the anchor. It won race 53 and stands first.
   Our source scored 50, 60 and 34. Our line scored 39, 54 and 25, and v17 was not carried (section 3).
2. **It is the same family as ours** (section 2): Ken v8's `Cairn` and interviewer with nine stacked internal
   versions, the same three models; our source is a rebuilt Cairn. What differs (section 5):
   - **what it spends on reading and thinking**: sonnet at medium effort reads the request, and haiku at high
     effort runs the loop of short tasks. A heavy judgment may start until $0.05 is spent, and the loop runs to
     $0.07 or $0.082. Our line runs every call at low effort under $0.0377;
   - **the ending**: five code paths order in place of a decline, the last on the standard that nothing
     contradicts the cart;
   - **what the cart judge is shown**: 15 other listings, cheapest first, unread rows among them, none screened
     by code;
   - **a profile of the task and the store, kept in code**, which sets page budgets, question sizes and the
     pressure to check out;
   - **the interview**: the hinted property first, and lists sized by task type and budget.
3. **Where it gains (MEASURED, section 4).** In the five worlds with a budget of two messages it is 3 to 7 runs
   above the source in each, 22 in all. In the four worlds with a budget of three it is level (−4 in all). Over the
   three races it declines 97 times, the source 138 times and our line 159 times.
4. **Its weaknesses (MEASURED).**
   - **The cost of a run.** In race 53 the validator stopped 25 of its 180 episodes for a spent run key, under
     both validators. No other harvested agent has that in races 50 to 53. The stopped runs were on long tasks
     that almost no agent passed, so the loss is about 1 pass, at most 6.
   - **The hinted property asked alone at a budget of three.** It hears fewer held-back properties than the
     source's pair on the same one-item tasks, with passes level.
   - **Large baskets.** Its runs on tasks of four or more items end with a median of 33.5 steps unused, and it
     passes those tasks no more often than the source.
   - **Read in code, not seen in these races**: no check of a call's cost before it is made; refusals of a spent
     key that its buyer engine cannot see; no schema unions; a sentence template that switches the interview off.
5. **Can the fork_2 line pass it? Not as far as evidence shows** (section 7). Three mechanisms stand between:
   - **our own rules**, the ceiling and low effort: v17's runs stop with steps unused, on the source's clocks and
     half its money (section 6.3);
   - **the line's record**: 7, 11, 6 and 9 runs under its own source in four races. v18's measured gain is 1.7
     points on the replica's one-item cells, and none of v17's race-53 losses is among what v18 changes;
   - **the race**: the source's level is 0.6 to 1.7 runs over the anchor, the cut is 2.3 under it, and XING v2 is
     public from today.
6. **Recommendation: fork XING v2 as the third fork line, and plan no v19 on fork_2.**
7. **How** (section 8). The fork keeps XING v2's behaviour wherever no change is argued, and XING v2 itself is the
   control inside each race. From our side:
   - **bring**: a ceiling for each episode with a check before each call, which answers the first weakness of
     point 4, and with it the rules that keep a heavy review's verdict; the housekeeping our rules ask (209
     docstrings and 31 KB of unreachable code out, which puts the file under 900,000 bytes); the removal of the
     sentence-template switch;
   - **test first**: a partner for the hinted property at a budget of three; money across the items of a large
     basket; schema unions; a pick rule and a budget for each item;
   - **do not bring**: our record reading and proofs by code, the planner and spelling rules, the rule for a
     refused cart write. Each was checked against race data (section 8.4).
8. **What the user has to decide** (section 9): the fork itself; the spend ceiling of the fork, since $0.0377
   leaves no room for a heavy judgment beside XING v2's sonnet reading of the request, and a paid measurement of
   XING v2's spend before the ceiling is chosen (about $25 to $35); the hotkey; whether v18 still races.

## Terms

- **Run**: one task attempt. A race gives each agent 180 runs: 3 worlds × 30 tasks × 2 validators.
- **Anchor**, **delta**: the race's reference score as the index publishes it, and a version's raw score minus it.
  One run is 0.0056 of raw score. **The cut**: versions not carried into the next race (in races 51 to 53, those
  more than about 2.3 runs under the anchor).
- **World**: one store with its own tool names, record style, cart tool and limits. **Budget**: the number of
  messages a task lets the agent send the shopper (2 or 3 in these races).
- **Held-back property**: a preference the shopper states only when asked about it by name.
- **Pacing world**, **confusion world**: a world whose shopper answers a list of properties with "one at a time"
  (17% to 40% of lists in these races), or one whose shopper answers any message with "I did not follow" (5% to
  18%). Read from the replies of every harvested agent ([`by_world.py`](scripts/by_world.py)).
- **The source**: `sasu_v8`, which fork_2 forks and which races unchanged. **Our line**: the agent `train`
  (fork_2 v8 in race 51, v13 in race 52, v17 in race 53).
- **Clue task** (XING's own term): a task in which its question planner tied a property to a sentence of the
  request (a "hint").
- **X n**, **F n**: line n of XING v2's source and of `forks/fork_2/agent_v17.py`.

## 1. What was done, and what was not

| Checked | How | Where |
|---|---|---|
| XING v2's provenance and lineage | public status API; syntax-tree comparison with the 350 other archived agents | section 2; [`lineage.out`](out/lineage.out), [`unit_trace.out`](out/unit_trace.out) |
| Its structure, dead code and duplicated code | static call graph by names; twin functions | section 2.4; [`reach_static_xing_v2.out`](out/reach_static_xing_v2.out), [`twin_code_xing_v2.out`](out/twin_code_xing_v2.out) |
| Its code, by area | four delegated static readings (search, interview, end path, runtime), each against fork_2 v17; their reports are kept whole in [`reads/`](reads/) | section 5 |
| The parts the conclusions rest on | re-read by me: models, effort and spend gates (X 9-20, 2771-2776, 3471-3485, 5487-5590, 5682-5712), the loop (X 12339-12468), the cart judge and its view (X 3393-3419, 9653-9696), the code orders at a decline (X 1198-1291, 1991-2067), the interview's driver and sizes (X 744-751, 1293-1311, 14659-15039, 15451-15482), the profile (X 4682-4865), the interview switch (X 8029-8037); in fork_2 v17 the call registry, the guard's path in the loop and the time limits (F 1664-1694, 1787-1816, 2147-2160, 13826-13840), and its decline rules (F 12068-12086, 12626-12645, 13575-13604) | sections 5, 6 |
| Race record | the public index of races 49 to 53 | section 3; [`race_record.out`](out/race_record.out) |
| Where XING v2 gains and loses | the bodies of races 51 to 53: by world, budget, item count, step limit, outcome, stage, question form | section 4 |
| Race 53's registered readout of v17 | readings R1 to R5 and R7 of [the pre-registration](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md) | section 3.2 |

**Not done.**
- **XING v2 was not run.** Its spend per call is an estimate from its own rate table and our lineage's token logs
  (section 5.1); what is measured is that the validator stopped 25 of its episodes for a spent run key in race 53.
  - *Corrected on December 14, 07:10 UTC:* XING v2 has since been run on the replica, 142 episodes with every call
    logged ([`fork3-plan.md`](fork3-plan.md), section 3). **The estimates of spend in this study were two to
    three times too high**: a one-item episode costs $0.017 at the median (estimated here at $0.03 to $0.07) and
    the request reading $0.0045 (estimated at $0.014 to $0.026). The dearest calls are the question plan, which
    grows with the number of goals, and the cart judgment, not the request reading. Where sections 5.1 and 8.1
    reason from the estimate, the plan's section 3 replaces them.
- **Race request texts are not public** (decision D44), so nothing here reads a race request.
- **Readings R6 and R8 of the registered readout** (hearing where the plan stays on the heavy model; the stage of
  loss on tasks with nothing hidden) were not run; they need the registered scripts moved to the race-53 harvest.
- **The team's race-53 harvest did not exist yet.** The bodies used are in
  `/work/_tensor/oro/local-runs/wesley-2026-12-14/` (`race53/raw`: 20 agents; `harvest-xing/race51/raw`: XING's
  race 51, which the team's harvest of that race does not hold), in the harvest's own layout.

## 2. XING v2: where it comes from

### 2.1 Provenance (MEASURED)

| | |
|---|---|
| Agent version | `06b1adc2-b034-7c57-8000-8e1f4caa8b0e`, agent `XING`, version 2, miner hotkey `5EsaB2mh…` |
| Submitted | 2026-12-10 17:06:51 UTC |
| Released | 2026-12-14 01:18:06 UTC, the moment race 53 completed. A version that never led is released five days after its submission (A v4: submitted December 8, 18:58 UTC; released December 13, 18:58 UTC); XING v2 was released early because it took first place. XING v1 (submitted December 9) is not released yet |
| Bytes, SHA-256 | 954,481; `85dc68342e607b389f90685a5d3fa10a155f230eadfd0094b2455f639269ca4e` |
| Kept, unexecuted | [`winners/research/xing-lineage-2026-12-14/sources/06b1adc2-…/agent.py`](../../winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py) with its metadata, beside A v1 to v4, Ken v9 and v10, and Lecoo v9 ([`fetch_published.py`](scripts/fetch_published.py)) |

### 2.2 Lineage (MEASURED)

- **The hotkey raced as agent `A`** (v1 to v4, December 1 to 8) before it raced as `XING` (v1 December 9, v2
  December 10). A v3 was ranked 5th and 6th in races 47 and 48.
- **The code is Ken v8** (November 27) **with nine stacked internal versions.** Of XING v2's 824 functions and
  methods, 408 are unchanged since Ken v8, 160 since A v2 to v4, 115 were changed after A v4 (4,025 lines) and
  141 are new since A v4 (1,980 lines): two days of work between December 8 and 10
  ([`unit_trace.out`](out/unit_trace.out)). The new code sits in helpers named `_v14_…` to `_v22_…`, one prefix
  per internal version, each behind a switch constant.
- **Two classes.** `Cairn` (290 methods) drives the episode; `KmAsk` (165 methods) is Ken's interviewer, which
  shares the episode's state. `agent_main` builds a `Cairn`.
- **It is the family our source comes from.** `sasu_v8` shares 83 identical function bodies with XING v2, and most
  method names: both descend from the public agent Cairn (November 7). The source's author rebuilt Cairn into the
  38 classes of `Loom`; XING's author kept Cairn whole and stacked on it. Same three models, same skeleton: a
  light-model loop, a planner for the questions, a heavy-model cart judgment, code holds around the checkout.

### 2.3 How its author works (READ)

A v4 carries 88 comment lines and full docstrings; XING v2 keeps one truncated line of each docstring (209 of
them, [`xing_v2_docstrings.out`](out/xing_v2_docstrings.out)). Together they show the method: build orders from an
"owner"; builds made by script with a switch per change and the previous version's hash beside it; numbered review
rounds; a root-cause analysis of 56 failed tasks from five races; stored race runs of other racers ("across 57
racers"); replica stores, offline gates and held-out tasks; and a task profile stamped into the returned dialogue
as a log (X 2307-2332, 16955-16956). It is the method this team uses. Its next version will come the same way, and
its author can see the same race-53 bodies we can.

### 2.4 Size and dead weight (MEASURED)

| | Bytes |
|---|---|
| XING v2 | 954,481 (the official limit is 1 MB; the team's own first check for a fork is 900,000) |
| Docstrings | 24,144 |
| Units no reachable code mentions: 26, the interview `Cairn` held before `KmAsk` took it over (`Cairn.interview`, `plan_lanes`, `ask_group`, `value_search`, `settle`, `hear` and others) | 31,440 |
| Left after both | 898,897 |
| Further: 44 `_km_…` helpers whose text equals their twin without the prefix | 23,900 (to be merged only where the constants they read are equal) |

[`reach_static.py`](scripts/reach_static.py) gives an upper bound on what is reached, so the 26 units are dead for
certain; branches behind switches that are off (`V14_UNKNOWN_OK`, `V14_REFUSAL_ROOM`, `V14_TOTAL_SPARE`,
`V14_WORD_CAP`, `V14_QUERY_NOUN`, `V15_OLD_PRICE`, `V18_GROUP_ASK`, `V18_CLUE_ALONE`, `V18_TRAIL_CAP`,
`V21_FIT_VERBS`, `KM_STORY_HINTS_ON`, `KM_PAIR_FIRST`) are dead as well and were not sized.

## 3. The race record (MEASURED)

### 3.1 Races 50 to 53

[`race_record.out`](out/race_record.out), from the public index. Passes of 180, and the delta in runs.

| Agent | Race 50 | Race 51 | Race 52 | Race 53 |
|---|---|---|---|---|
| **XING** | v1: 55 (−12.9), not carried | **v2: 49 (+0.7)** | **71 (+12.6)** | **42 (+8.6)**, first place |
| `sasu_v8` v1, our source | 68 (+0.1) | 50 (+1.7) | 60 (+1.6) | 34 (+0.6) |
| `train`, our line | v1: 61 (−6.9) | v2: 39 (−9.3) | v3: 54 (−4.4) | v4, fork_2 v17: 25 (−8.4) |
| `emerald` v8 | | 54 (+5.7) | 63 (+4.6) | 34 (+0.6) |
| `Pinnacle` v4 | | 53 (+4.7) | 63 (+4.6) | 31 (−2.3), not carried |
| `Hero` v1 | | | 60 (+1.6) | 44 (+10.7) |

- **XING v2 is first after race 53**: three races run, a mean of 7.3 runs over the anchor. It had the highest raw
  score of race 52 and the second highest of race 53.
- **XING v2 against our source**: −1, +11, +8 runs. **Against our line**: +10, +17, +17.
- **No version of our line was carried**: four raced, four under the cut.
- **The two agents the v17 review called steady did not hold**: `emerald` v8 fell to +0.6, and `Pinnacle` v4 to
  −2.3 and was not carried.
- **The cut** sat 2.3, 2.4 and 2.3 runs under the anchor in races 51 to 53. Race 53 carried 53 versions of 145.

### 3.2 Race 53: the readout registered for v17

The readings were fixed on December 13, before the race
([pre-registration](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md)).

| Reading | Registered meaning | v17 in race 53 |
|---|---|---|
| R1. Carried into race 54 | carried: a window has started | **not carried** |
| R2. Passes against the anchor | the lowest carried score was −1.9 to −2.4 | **−8.4** |
| R3. Passes against `sasu_v8` | −6 or lower: the fork-only rules still cost | **−9** (25 against 34) |
| R4. Worst world against `sasu_v8` | −5 or lower in any world: the inconsistency is still there | **−6** (14 against 20 in w-0ce5e4); the others 0 and −3 |
| R5. By number of items | reported | one item: 11 of 42 against 14; two: 7 of 22 against 8; three: 6 of 72 against 7; four or more: 1 of 44 against 5 |
| R7. Runs ending with no order | 0 or 1 | 0 |
| R6, R8 | | not run (section 1) |

The registered consequence of R1, R3 or R4 at those values, each of which holds: *"the bundled parity build of
phase 1 becomes the next submission as soon as it passes its judge. A version at that level is not worth
holding."* That build is what is being called v18. The registration did not foresee a public XING v2.

## 4. Where XING v2 gains and where it does not (MEASURED)

Races 51 to 53: one unchanged XING v2, against the source in the same runs, with our line beside them. The tables
are printed by [`tables.py`](scripts/tables.py) into [`tables.md`](out/tables.md); the outputs named beside each
part hold more.

### 4.1 By world: the edge is in the worlds with a budget of two messages

*The nine worlds.*

| Race | World | Budget | Shopper | Price-cap search | Tasks of one item | Harvested agents | XING | `sasu_v8` | `train` | XING − source | `train` − source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 51 | w-4b2b46 | 2 | pacing (22% of lists) | yes | 9 of 30 | 25 | 19 | 15 | 10 | +4 | -5 |
| 51 | w-6000c8 | 3 | confusion (15% of messages) | no | 9 of 30 | 25 | 13 | 17 | 15 | -4 | -2 |
| 51 | w-796213 | 3 | confusion (5% of messages) | no | 13 of 30 | 25 | 17 | 18 | 14 | -1 | -4 |
| 52 | w-0a1d70 | 2 | pacing (35% of lists) | yes | 16 of 30 | 23 | 26 | 22 | 22 | +4 | +0 |
| 52 | w-8e8aeb | 3 | pacing (40% of lists) | yes | 11 of 30 | 23 | 24 | 24 | 15 | +0 | -9 |
| 52 | w-b8a5cf | 2 | pacing (30% of lists) | yes | 9 of 30 | 23 | 21 | 14 | 17 | +7 | +3 |
| 53 | w-0ce5e4 | 3 | confusion (18% of messages) | no | 9 of 30 | 20 | 21 | 20 | 14 | +1 | -6 |
| 53 | w-3c4469 | 2 | pacing (19% of lists) | no | 4 of 30 | 20 | 3 | 0 | 0 | +3 | +0 |
| 53 | w-ee5000 | 2 | pacing (17% of lists) | yes | 8 of 30 | 20 | 18 | 14 | 11 | +4 | -3 |
| | **budget 2: 5 worlds** | | | | | | | | | **+22** | **-5** |
| | **budget 3: 4 worlds** | | | | | | | | | **-4** | **-21** |

[`by_world.out`](out/by_world.out), [`calls_by_world.out`](out/calls_by_world.out).

- **In the five worlds with a budget of two, XING v2 is 3 to 7 runs above the source in every one: 22 in all.**
  In the four worlds with a budget of three it stands at −4, −1, 0 and +1.
- **What chance allows.** One world's difference between two agents has a standard deviation of 2 to 3 runs
  (from the validators' halves, as in the v17 review). The sum over five worlds is far beyond it; the sum over
  four is level.
- **Three things are tied together in these nine worlds.** Every world with a budget of two has a pacing shopper,
  and four of the five have a price-cap search. Which of the three carries the edge cannot be separated here.
- **Our line** is 21 runs under the source over the four worlds with a budget of three, and 5 under over the five
  with a budget of two.

### 4.2 By shape and step limit

*Passes by budget, shape and step limit.*

| | XING | `sasu_v8` | `train` | XING − source | `train` − source |
|---|---|---|---|---|---|
| All runs | 162 of 540 | 144 of 540 | 118 of 540 | +18 | -26 |
| Budget of two | 87 of 300 | 65 of 300 | 60 of 300 | +22 | -5 |
| Budget of three | 75 of 240 | 79 of 240 | 58 of 240 | -4 | -21 |
| One item, budget of two | 48 of 92 | 40 of 92 | 36 of 92 | +8 | -4 |
| One item, budget of three | 47 of 84 | 47 of 84 | 38 of 84 | +0 | -9 |
| Several items, budget of two | 39 of 208 | 25 of 208 | 24 of 208 | +14 | -1 |
| Several items, budget of three | 28 of 156 | 32 of 156 | 20 of 156 | -4 | -12 |
| Step limit under 60, budget of two | 73 of 172 | 56 of 172 | 51 of 172 | +17 | -5 |
| Step limit under 60, budget of three | 60 of 160 | 65 of 160 | 52 of 160 | -5 | -13 |
| Step limit 60 or more, budget of two | 14 of 128 | 9 of 128 | 9 of 128 | +5 | +0 |
| Step limit 60 or more, budget of three | 15 of 80 | 14 of 80 | 6 of 80 | +1 | -8 |

[`by_limit.out`](out/by_limit.out).

- **At a budget of two XING v2 is ahead on both shapes** (one item +8, several +14). **At a budget of three it is
  level on one-item tasks and 4 behind on several-item tasks.**
- **The loop that thinks is not what separates them by itself.** XING v2's loop runs at high effort on tasks under
  60 steps at either budget; there it is +17 at a budget of two and −5 at a budget of three.

### 4.3 By number of items

*By number of items: passes, and steps left at the end (median; share of endings with 10 or more left).*

**all worlds**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 88 | 95 of 176; 5.0 left, 28% | 87 of 176; 3.0 left, 29% | 74 of 176; 5.0 left, 38% |
| 2 | 46 | 29 of 92; 3.0 left, 23% | 28 of 92; 3.0 left, 23% | 25 of 92; 4.0 left, 28% |
| 3 | 82 | 28 of 164; 9.0 left, 47% | 19 of 164; 3.0 left, 30% | 14 of 164; 6.0 left, 47% |
| 4 or more | 54 | 10 of 108; 33.5 left, 87% | 10 of 108; 3.0 left, 30% | 5 of 108; 29.0 left, 73% |

**budget of two**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 46 | 48 of 92; 4.0 left, 21% | 40 of 92; 2.0 left, 21% | 36 of 92; 3.0 left, 25% |
| 2 | 21 | 16 of 42; 6.0 left, 36% | 14 of 42; 2.5 left, 29% | 11 of 42; 4.0 left, 33% |
| 3 | 50 | 16 of 100; 8.0 left, 43% | 9 of 100; 3.0 left, 30% | 10 of 100; 4.0 left, 39% |
| 4 or more | 33 | 7 of 66; 27.0 left, 81% | 2 of 66; 2.0 left, 20% | 3 of 66; 23.5 left, 70% |

**budget of three**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 42 | 47 of 84; 5.0 left, 35% | 47 of 84; 5.0 left, 38% | 38 of 84; 10.0 left, 51% |
| 2 | 25 | 13 of 50; 3.0 left, 12% | 14 of 50; 3.5 left, 18% | 14 of 50; 5.0 left, 24% |
| 3 | 32 | 12 of 64; 11.0 left, 54% | 10 of 64; 4.0 left, 30% | 4 of 64; 15.0 left, 59% |
| 4 or more | 21 | 3 of 42; 49.5 left, 97% | 8 of 42; 5.5 left, 45% | 2 of 42; 46.5 left, 79% |

[`by_items.out`](out/by_items.out).

- **Three items is XING v2's best class against the source**; on four or more it is level overall, ahead at a
  budget of two and behind at a budget of three.
- **XING v2 and our line both end large baskets with steps unused; the source does not.** For our line the cause
  can be named (section 6.3). For XING v2 it is its money or its clock; public bodies show neither.

### 4.4 Outcomes and endings

*Outcomes and endings, per race.*

| Race | Agent | Passed | Declined | Stopped by the validator | Request not met | Not the best option | Process requirement missed |
|---|---|---|---|---|---|---|---|
| 51 | XING | 49 | 46 | 0 | 48 | 12 | 69 |
| 51 | sasu_v8 | 50 | 60 | 0 | 59 | 9 | 62 |
| 51 | train | 39 | 60 | 0 | 64 | 5 | 70 |
| 52 | XING | 71 | 24 | 0 | 32 | 8 | 69 |
| 52 | sasu_v8 | 60 | 30 | 0 | 41 | 13 | 65 |
| 52 | train | 54 | 33 | 4 | 42 | 11 | 67 |
| 53 | XING | 42 | 27 | 25 | 32 | 11 | 70 |
| 53 | sasu_v8 | 34 | 48 | 0 | 51 | 10 | 85 |
| 53 | train | 25 | 66 | 0 | 69 | 10 | 76 |
| 51 to 53 | XING | 162 | 97 | 25 | 112 | 31 | 208 |
| 51 to 53 | sasu_v8 | 144 | 138 | 0 | 151 | 32 | 212 |
| 51 to 53 | train | 118 | 159 | 4 | 175 | 26 | 213 |

*Declines by what the cart held, and steps left.*

| Races | Agent | Declines | Cart empty / short / complete | Declines on a task another run passed by ordering | Declines with 10 or more steps left | Steps left at a decline with a short cart (median) |
|---|---|---|---|---|---|---|
| 53 | XING | 27 | 13 / 12 / 2 | 8 | 18 (67%) | 11.5 |
| 53 | sasu_v8 | 48 | 14 / 27 / 7 | 13 | 8 (17%) | 4.0 |
| 53 | train | 66 | 26 / 39 / 1 | 26 | 40 (61%) | 31.0 |
| 51 to 53 | XING | 97 | 47 / 41 / 9 | 30 | 44 (45%) | 9.0 |
| 51 to 53 | sasu_v8 | 138 | 51 / 68 / 19 | 44 | 11 (8%) | 3.0 |
| 51 to 53 | train | 159 | 71 / 68 / 20 | 52 | 83 (52%) | 27.0 |

[`compare.out`](out/compare.out), [`declines.out`](out/declines.out).

- **XING v2 declines less, and more of its runs pass**: 41 fewer declines than the source over three races and
  39 fewer runs ending as "request not met", for 18 more passes.
- **"Not the best option" and "process requirement missed" are level** over the three races. XING v2 was better
  on the first in race 52 only.
- **XING v2 and our line decline with steps unused; the source does not** (the last two columns of the second
  table).

### 4.5 The stage at which the differing runs were lost

[`paired_anatomy_xing_sasu.out`](out/paired_anatomy_xing_sasu.out): the tasks on which one of the two passed more
runs than the other, and where the loser's failed runs stopped short of the listing that passing runs ordered.

| One-item tasks | Tasks, net runs | Accepted listing never shown | Shown, not opened | Opened, not carted | Carted, then dropped | Ordered it, failed otherwise |
|---|---|---|---|---|---|---|
| XING v2 passed more often: the source's failed runs | 18, +20 | 9 | 7 | 6 | 2 | 1 |
| The source passed more often: XING v2's failed runs | 11, +12 | 9 | 0 | 1 | 4 | 2 |

| Several-item tasks | Tasks, net runs | Declined | Ordered: process requirement missed | Ordered: not the best option | Ordered: request not met | Stopped |
|---|---|---|---|---|---|---|
| XING v2 passed more often: the source's failed runs | 23, +29 | 13 | 18 | 5 | 2 | 0 |
| The source passed more often: XING v2's failed runs | 11, +19 | 4 | 10 | 2 | 2 | 2 |

- **On one-item tasks both lose the same number of runs to a listing that was never shown** (9 each). The source
  loses 13 more with the accepted listing on the screen or opened and not taken; XING v2 loses 1 that way, and 4
  by dropping a listing it had carted.
- **On several-item tasks** XING v2 is ahead on 23 tasks and behind on 11. Where it is ahead, the source had
  declined (13 runs) or ordered with a process requirement missed (18).

### 4.6 The interview

*The interview.*

| Budget, shape | Agent | Commonest question sizes of a run | Held-back properties heard | Its first listing: first place of message 1 / later in message 1 / message 2 / message 3 / never | Heard when first listed in message 2 / message 3 |
|---|---|---|---|---|---|
| 2, one item | XING | 2-2 (58), 2-1 (22), 2-3 (6) | 63% of 70 | 44% / 27% / 10% / 0% / 19% | 71% of 7 / - of 0 |
| 2, one item | sasu_v8 | 2-3 (69), 2-1 (21), 3-0 (2) | 56% of 70 | 39% / 31% / 13% / 0% / 17% | 22% of 9 / - of 0 |
| 2, one item | train | 2-3 (53), 2-1 (24), 3-0 (6) | 59% of 70 | 41% / 14% / 24% / 0% / 20% | 29% of 17 / - of 0 |
| 2, several | XING | 2-2 (90), 2-1 (46), 3-1 (36) | 37% of 120 | 32% / 17% / 18% / 0% / 34% | 24% of 21 / - of 0 |
| 2, several | sasu_v8 | 2-3 (127), 2-1 (75), 3-0 (4) | 29% of 120 | 26% / 13% / 19% / 0% / 42% | 22% of 23 / - of 0 |
| 2, several | train | 2-3 (102), 2-1 (48), 1-1 (33) | 36% of 120 | 28% / 11% / 18% / 0% / 42% | 50% of 22 / - of 0 |
| 3, one item | XING | 1-2-2 (23), 1-1-2 (13), 1-1-0 (12) | 59% of 70 | 37% / 3% / 24% / 11% / 24% | 53% of 17 / 50% of 8 |
| 3, one item | sasu_v8 | 2-2-3 (51), 2-3-0 (14), 2-1-1 (7) | 67% of 70 | 36% / 7% / 20% / 19% / 19% | 57% of 14 / 85% of 13 |
| 3, one item | train | 2-2-3 (49), 2-3-0 (14), 2-3 (7) | 61% of 70 | 31% / 14% / 21% / 9% / 24% | 67% of 15 / 50% of 6 |
| 3, several | XING | 1-2-2 (38), 1-2-0 (19), 3-3-3 (16) | 43% of 176 | 25% / 5% / 24% / 9% / 37% | 65% of 43 / 40% of 15 |
| 3, several | sasu_v8 | 2-2-3 (76), 2-3-0 (31), 2-3 (16) | 45% of 176 | 20% / 7% / 24% / 16% / 32% | 69% of 42 / 46% of 28 |
| 3, several | train | 1-1-1 (34), 1-1-3 (30), 2-3-0 (26) | 36% of 176 | 20% / 4% / 16% / 11% / 49% | 71% of 28 / 55% of 20 |

*The same tasks, where XING led with one property in every run (tasks that hold back a property).*

| Budget, shopper, shape | Tasks | XING: heard | XING: passed | `sasu_v8`: heard | `sasu_v8`: passed |
|---|---|---|---|---|---|
| 3, all, one item | 22 | 61% of 54 | 25 of 44 | 70% of 54 | 24 of 44 |
| 3, all, several | 38 | 37% of 112 | 9 of 76 | 38% of 112 | 12 of 76 |
| 3, confusion, one item | 15 | 55% of 40 | 14 of 30 | 65% of 40 | 12 of 30 |
| 3, confusion, several | 27 | 35% of 78 | 9 of 54 | 36% of 78 | 8 of 54 |
| 3, pacing, one item | 7 | 79% of 14 | 11 of 14 | 86% of 14 | 12 of 14 |
| 3, pacing, several | 11 | 41% of 34 | 0 of 22 | 44% of 34 | 4 of 22 |

[`first_question.out`](out/first_question.out), [`held_position.out`](out/held_position.out),
[`question_sizes.out`](out/question_sizes.out), [`order_messages.out`](out/order_messages.out).

- **At a budget of two** both agents lead with two properties; XING v2 follows with two where the source follows
  with three. XING v2 hears more of the held-back properties on both shapes. A held-back property first named in
  the second message was heard far more often in XING v2's pair than in the source's list of three (small counts).
- **At a budget of three** XING v2 leads with one property in most runs, the hinted one (section 5.4): "1-2-2"
  where the source sends "2-2-3". **The hint does not find the held-back property more often than the source's
  first place does** (37% against 36%, the first figure of the fifth column), and asking it alone spends a message
  on one property. XING v2 hears fewer held-back properties on one-item tasks than the source (59% against 67%).
- **On the same tasks** (second table): where XING v2 led with one property in every run, it heard fewer
  held-back properties on one-item tasks than the source's pair, and passed as many. The hearing difference is a
  handful of properties and within chance.
- **A total nobody owed.** XING v2's net for a "tell the total" duty fired in 13 runs of race 52, all in one
  world. Six were on tasks whose passing runs sent no such message; four of those six failed as process misses,
  on tasks other harvested agents passed 98 times. In race 53 the duty was real: 18 tasks owed an order-stage
  message, and of the 36 runs on them XING v2 sent it in 30, the source in 30 and our line in 23.
- **No run of XING v2 went without a message** (540 runs), so the switch of section 5.4 never fired.

### 4.7 The validator stopped 25 of its episodes in race 53

[`cutoff.out`](out/cutoff.out).

- **What the bodies say.** `end_reason` is `budget_exhausted` for 25 of XING v2's 180 episodes: 16 under one
  validator, 9 under the other, in all three worlds. The public validator gives that reason to an episode it had
  to stop because the run's key was spent (`episode_end_reason` in `subnet/validator/episode_emitter.py`); only
  episodes finished before that point are scored. The cutoff is on by default since validator `6b63d70`.
- **Nobody else.** No other harvested agent has that reason in races 50 to 53.
- **It is the run's limit, not the miner's account.** The two validators' runs ended 54 minutes apart, and each
  lost only episodes still running at its own end: every stopped episode had made 27 steps or more. So each run
  reached its $5 near its end.
- **The stopped runs were the long ones**: 22 of the 25 were on several-item tasks, and the median step limit of
  their tasks is 93 against 76 for all tasks.
- **What it cost**: little. 21 of the 25 were on tasks that no other harvested agent passed in 38 runs. By the
  other agents' pass rate on the same tasks the loss is 0.9 passes; by XING v2's own pass rate on its finished
  runs of the same shape it is 6.3; of the 7 stopped runs whose twin under the other validator finished, none
  passed. **About 1 pass, at most 6.** Had the key run out a little earlier, shorter and easier tasks would have
  been among them.
- **Why race 53 and not 51 or 52.** The median step limit of a world was 35 to 50 in races 51 and 52 and 46 to 80
  in race 53.

### 4.8 What the measurements say together (INFERRED)

1. **The gain is real and it is not uniform.** Over nine worlds XING v2 is 18 runs above the source: 22 above in
   the worlds with a budget of two, level in those with a budget of three.
2. **Where it gains, it gains at the end of the run**: an order that passes where the source declines.
3. **Its interview helps at a budget of two and does not at three**, where the hinted property alone hears less.
4. **It pays for its level in money**: the run cap in a race of long tasks, and large baskets left unfinished.
5. **What cannot be told apart with public data**: how much of the gain comes from what it spends on reading and
   thinking, and how much from its rules.

## 5. How it works: the mechanisms behind section 4 (READ)

The four readings in [`reads/`](reads/) give each area in full with line numbers. This section keeps what bears
on the results.

### 5.1 Money and thinking

| | XING v2 | fork_2 v17 | `sasu_v8` |
|---|---|---|---|
| Models | haiku-5.5, sonnet-5.5, gpt-6-luna as a spare | the same | the same |
| Reading the request (the brief) | **sonnet at reasoning effort medium**, 4,000 tokens; read again on sonnet when invalid or when two items share a shelf (X 5682-5708) | haiku at effort low; a second reading on haiku when its money figures conflict | haiku at effort low |
| Loop turns | haiku, 8,000 tokens; **effort high on tasks under 60 steps**, no reasoning setting on tasks of 60 or more (X 2771-2776, 5544-5545, 12407) | haiku, 6,000 tokens, effort low | as v17 |
| Other haiku calls (reply reader, note reader, light check, decline review) | effort high, 8,000 tokens (X 5528-5529, 13787) | effort low or none | as v17 |
| Question plan | sonnet first, 3,500 tokens (X 15693) | sonnet first at effort low, when the guard admits it | sonnet first at effort low |
| Cart judgment | sonnet first on cheapest, most and least picks; on other picks haiku first and sonnet when haiku objects (X 9672-9679) | a haiku check and heavy judges on a smaller prompt of its own | the same skeleton as XING's |
| A heavy judgment may start while the episode has spent | at most $0.05 (X 5487-5490) | at most $0.0177, and its own guess must fit under $0.0377 | at most $0.055 |
| The loop runs while it has spent | under $0.07; under $0.082 while an item has no cart line; $0.01 more after a refused wrap-up (X 12365-12370, 12394) | under $0.0377, the next call's guess included | under $0.078 |
| A check before a call with the call's own expected cost | **none** | every call | none |
| Model calls and loop turns an episode | 60 and 42, whatever the item count | 60 + 16 and 42 + 12 for each item after the first | 60 and 42 |
| Clock | 300 s; wind-down at 200 s, last turn at 255 s | 200 and 255 s; 175 and 240 s on tasks of 60 steps or more | as v17 |

- **XING v2 buys reading and thinking.** The request, the tool schemas and the roles of the tools are read by
  sonnet at medium effort; every loop turn of a short task thinks at high effort. Our line and its source run
  every call at effort low.
- **What that costs is estimated, not measured.** From the file's own rate table (sonnet $2 and $10 a million
  tokens in and out; haiku $0.126 and $0.457) and our lineage's logged token counts, the runtime reading puts a
  one-item episode at $0.03 to $0.05 on an "any" pick and $0.05 to $0.07 on a cheapest pick, a four-item episode at
  $0.055 to $0.085, and the sonnet brief alone at $0.014 to $0.026 ([`reads/runtime.md`](reads/runtime.md),
  section 2). The realistic worst case of one episode is $0.08 to $0.10; nothing in the code guarantees a ceiling.
  - *Corrected on December 14, 07:10 UTC, by measurement* ([`fork3-plan.md`](fork3-plan.md), section 3): a
    one-item episode costs $0.017 at the median ($0.021 mean, $0.063 at most in 120), a basket of three goals
    $0.053, the request reading $0.0045. The largest episode of 142 cost $0.071.
- **What is measured**: in race 53 the run key was spent on both validators (section 4.7).
- **The effort switch on long tasks is about time**: A v4's comment gives 10 to 11 seconds a turn at high, 7.7 at
  medium and 7.1 with none.

### 5.2 A profile of the task, the store and the shopper, in code

`_v22_start`, `_v22_seen`, `_v22_reply`, `_v22_derive` (X 4682-4865). No model call. Facts are kept with their
source, and a fact seen, heard or learned replaces one said by the request or the tool schemas. From them the code
derives: pace (long from 60 steps), basket (single, pair, many), interview (by message budget), search type (lone
store, price-sorted, capped, sweep, plain), whether the store has shown an event, and from those the page budgets
of automatic reads, the size of list questions, the step counts at which the status urges the checkout, and when a
decline is pushed back. A second type comes from the question planner's answer: clue or no clue (X 1293-1311).

**Nothing is known about the shopper before the first message.** The phase 2 study asked whether XING knew the
shopper's kind in advance (it led with one property in one pacing world of race 52). It does not: a one-property
first message comes from a clue task at a budget of three or more.

### 5.3 Search and the pick rule

The skeleton is the one our line has: the same opening gate, the same price-cap template, the same 24-step hunt
at the checkout, mostly the same constants ([`reads/search.md`](reads/search.md), section 7). What XING v2 adds:

- **Whole-set reads** of a small search that names a requirement value, at any search of the model; **value
  probes** in code for every item after the first interview; a price-capped listing of the category when a search
  after a reply is too long to page.
- **A descending price-cap walk at the checkout call** (`_v17_walk`, X 1610-1774): one capped listing a step,
  each cap one below the lowest price the last call showed, up to five calls a department, with a probe that can
  prove an unnamed numeric argument to be a price cap (at most three probe calls a task).
- **Re-picks after a store note**: after a moved price, a raised budget, a dropped requirement (the item's earlier
  searches run again without the dropped words).
- **A lighter enforcement of the pick rule than ours.** At the checkout XING opens the two cheapest unread rows
  below each cart line and shows the judge the others; it never holds the checkout until the model has opened
  every cheaper row, as fork_2 does (F 13554-13560).

### 5.4 The interview

[`reads/interview.md`](reads/interview.md), sections 2 and 3; sizes re-read at X 744-751, 14890-15006, 15454-15470.

| Task | Budget of two | Budget of three or four |
|---|---|---|
| Clue, one item | the hinted property with one partner; then two more | **the hinted property alone**; the next hint alone; then pairs. Never more than two properties a message |
| Clue, several items | hint and partner for one item, then for the next | hints alone, item by item; alternates for unanswered hints as pairs |
| No clue, one item | two; then three, or eight after a "don't mind" | two; then twelve once a list was answered and two or fewer messages are left, else three |
| No clue, several items | three for the first item, five for the next | three; then up to twelve once a list was answered |

- **After a reply**: a reading of "too many at once" (by the reply model only) turns lists off and asks the first
  property again alone, as in the source. "I did not follow" has no rule in either agent.
- **A heard value** must match an asked label or a key of the listings read, is searched at once, and is thrown
  out when no listing states any word of it.
- **Names**: a planner label is asked in the store's own spelling of the key; names no key carries go last. A
  question of XING v2's led with a name no key carried in 5 of 415 cases in race 52 (1.2%); the source's did in
  3.9% of its questions over races 49 to 52 (`own_named_race.py` of the phase 2 study, run for XING).
- **`stated_switch`** (X 8029-8037): a request holding a sentence "The X of the Y is Z." for a requested item
  gets no interview at all.

### 5.5 The cart judge

Re-read at X 3393-3419 and 9653-9696.

- **What the judge is shown**: the request, the requirements in force, the cart's full records, and on a cheapest
  pick **15 other listings seen inside the budget, cheapest first, up to five of them rows whose page was never
  read and marked so**. No code decides which of them fits. fork_2 v17 shows up to five opened listings a line that
  its own code has not ruled out, as short records. This is the difference [the phase 1 plan](../fork2-phase1-phase2-wesley-2026-12-13/phase1-plan.md)
  measured in section 4.3 ("the code decides what the judge may see, and here it removes the answer") and that its
  fourth prototype put right.
- **A verdict holds once.** "Not right, X looks better" is given to the loop as text; nothing is swapped in code;
  the same cart sent again is not judged again.
- **A second judgment can undo the first**, as in the source: a swapped cart is a new cart and is judged
  independently. The difference is where that second judgment falls to the light model: at $0.05 spent, against
  $0.0177 under our ceiling.

### 5.6 The ending

[`reads/end-path.md`](reads/end-path.md), section 3; `_v16_rescue` and `_v18_complete` re-read.

Before a decline goes out, XING v2 tries, in this order, to order in code instead:

1. `complete_cart`: a lead the judge confirmed, completed into a plan that a planned-cart judgment passes.
2. `review_buy`: the decline review's plan, after one planned-cart judgment.
3. `last_chance`: the review's plan without that judgment.
4. `_v16_rescue` (X 1198-1291), no model: for every item the best opened listing of its kind whose page meets
   every requirement by a strict reading, inside the budget.
5. `_v18_complete` (X 1991-2067), no model: the cart holds one opened, buyable line for every item at the right
   count, no page breaks a requirement, no judge rejected this cart, the budget holds: it is checked out. **The
   standard is that nothing contradicts the cart, not that every requirement is proven.**

A decline the store refuses with a changed requirement is answered by a plan made in code (`_v21_replan`). At the
wrap-up the default is to buy whatever the cart holds, behind three guards (a line gone out of stock, the store's
own total over the budget, wrong counts on a list cart). fork_2 v17 has the nearest rule in `sound_end` (F
12626-12645: a complete cart that no record contradicts is bought at a decline) and asks proof for the rest.

### 5.7 Faults found in reading

| Fault | Where | Seen in races 51 to 53? |
|---|---|---|
| No ceiling for a run, and no check of a call's cost before it is made | X 5487-5525 | **yes**: race 53, section 4.7 |
| The hinted property alone at a budget of three | X 14890-14917, 14967-14971 | **in part**: it hears less than the source's pair on the same tasks; its passes there are level (section 4.6) |
| The net that adds a "tell the total" duty from the request's wording also fires where none is owed, and the total then takes a message | X 729-796 | **yes, small**: race 52, section 4.6 |
| HTTP 402 and 403 are invisible to the buyer engine (read as 502 and retried); a "can only afford" refusal seen by the interviewer ends all model use | X 5559-5569, 13816-13827 | not readable from public bodies |
| No handling of `anyOf`, `oneOf`, `allOf`, `$ref`; `const` is not checked | zero occurrences in the file | no world of these races broke it, as far as its results show |
| Cart writes are never verified before a code order checks out | X 11333-11365, 12123 | no: 1 of the 3,746 cart writes of the three agents was not accepted ([`cart_refusals.out`](out/cart_refusals.out)) |
| `stated_switch`: no interview on a sentence template | X 8029-8037 | **never fired**: none of XING's 540 runs sent no message |
| One pick rule and one budget for the whole order; no limit per item | X 3650, 5699 | not readable (requests are not public) |
| The wrap-up ignores a shopper's hold at the order gate; `last_chance` can order a plan the judge rejected | X 12279-12280, 11541 | not sized |
| The interviewer's chain walk has no round cap and shares the 60 model calls with the loop | X 2279-2285 | not sized |

## 6. Our miner against it

### 6.1 What fork_2 v17 has that XING v2 lacks, and whether the races say it matters

| Ours | What the data say | For a fork of XING v2 |
|---|---|---|
| A check of every call's cost before it is made, under a ceiling that holds for any task mix | XING v2 lost 25 of 180 episodes of race 53 to the validator's cutoff; our line lost none in four races | **bring** (F1); the level is to be measured |
| Key refusals read as the validator reads them, and a retry on "can only afford" | not readable from public bodies; XING's buyer engine cannot see a 402 or 403 (READ) | bring with F1 |
| Two properties in the first message at every budget (the source's rule, which fork_2 keeps) | at a budget of three it hears more than XING's single question on the same one-item tasks; passes there are level (section 4.6) | **test** (F2) |
| A heavy review's verdict that a light review cannot undo (j2, j3 of the phase 1 plan) | measured locally: 30 passes of 32 on the two tasks the ceiling loses | bring with a ceiling: XING v2 has no such rule (section 5.5) |
| Unions and references in tool schemas | not readable; no world of races 51 to 53 broke XING v2 | candidate (F4) |
| A pick rule and a budget for each item | not readable (requests are not public) | candidate (F4) |
| Model calls and loop turns that grow with the number of items | XING v2 ends tasks of four or more items with a median of 33.5 steps unused | candidate (F4), together with the money |
| Record reading by code and code proofs (classes P and E) | negative in the cell with respelt facts; in races our line declines more than its source | no |
| The planner rule H4 and the spelling rule S1 | XING v2 already at 1.2% of questions led by a name no key carries; S1 worth close to nothing in races | no |
| A refused cart write read from a false flag | 1 of 3,746 cart writes of the three agents in races 51 to 53 | no |
| The order-stage total | race 53: of 36 runs that owed a total XING v2 told it in 30, the source in 30, our line in 23 | nothing to bring: here v17 is the one behind |

### 6.2 What XING v2 has that our line lacks, by what the races show

1. **Orders made in code where our line and its source decline** (section 5.6): the largest measured difference
   (section 4.4).
2. **The judge's view of the other listings** (section 5.5): the phase 1 plan found the same gap from our side.
3. **Sonnet reading the request, and a loop that thinks**: read in code; its share of the results cannot be
   separated from the rest with public data (section 4.2 shows the high-effort loop is not sufficient alone).
4. **The interview at a budget of two** (section 4.6): a second message of two properties, the hinted one first.
5. **The walk under the cart line at the checkout, re-picks after store notes, whole-set reads** (section 5.3):
   not visible as a difference in "not the best option" over three races.
6. **A profile of the task and the store that sets the budgets of the rest** (section 5.2).

### 6.3 Where v17 itself lost race 53 (for the builder of v18)

- **Declines.** 66 against the source's 48; with an empty or a short cart 65 against 41; on tasks another run
  passed by ordering 26 against 13 (section 4.4).
- **It stops with steps unused.** 61% of its declines came with ten or more steps left (the source's 17%); a short
  cart was declined with a median of 31 steps left (the source's 4). On tasks of four or more items over the
  three races its median run ends with 29 steps left and passes 5 of 108; the source's ends with 3 left and passes
  10 (section 4.3).
- **The cause can be named (INFERRED, with READ support).** The two agents' clocks are the same line for line
  (`_Limits.set_times`: wind-down 200 s and last turn 255 s, 175 s and 240 s from 60 steps); their money is not:
  $0.0264 and $0.0377 against the source's $0.055 and $0.078. When the guard refuses the loop's next call, the
  loop treats it as a provider miss and, after two, waits ten seconds a pass until 150 seconds and leaves (F
  2147-2160, 13826-13840). The phase 1 matrix measured the other half: at its own limits the source spends more
  than $0.0377 in 100 of 568 episodes.
- **The order-stage total.** Told in 23 of the 36 runs that owed it, against the source's 30.
- **By budget, over three races.** The line is 21 runs under the source in the four worlds with a budget of
  three and 5 under in the five with a budget of two (section 4.1).

**None of these is among what v18 changes.** v18 is v17 with seven functions of class P returned to the source,
the cart judgment in its fourth design, and the planner and spelling rules. One of the seven is `states_needs`,
which puts the source's proof of a need back under the fills at a decline; that may lower the declines with a
short cart (INFERRED; no cell of the local matrix reaches a decline fill, so it is not measured).

## 7. Can the fork_2 line pass XING v2?

### 7.1 What v18 is measured to be

From [the phase 1 plan](../fork2-phase1-phase2-wesley-2026-12-13/phase1-plan.md) and
[the phase 2 study](../fork2-phase1-phase2-wesley-2026-12-13/phase2-verification.md): on the local matrix the
build stands at 74.4% of one-item episodes against v17's 72.7%, and 163 basket goals against 161; the planner rule
raises hearing by 7 needs of 128 on v17 and leaves its passes level. On that same matrix v17 was level with the
source at its own limits (72.7% against 73.8%) and far ahead of it on baskets. In race 53 it was 9 runs under the
source. **The matrix does not carry the difference the race shows**, so v18's local gains say little about its race.

### 7.2 Three mechanisms between the line and XING v2

1. **The rules the line lives under.** Every call at effort low and $0.0377 an episode. XING v2's reading of the
   request alone is estimated at $0.014 to $0.026 (section 5.1). Under the ceiling our own runs stop early on
   large baskets (section 6.3). This is not a difference of design; it is a rule of ours, and only the user can
   change it.
2. **The line's own record.** Four raced versions stood 7, 11, 6 and 9 runs under their source. In that time
   seven fork-only rules went back to the source and two were loosened (the v17 review, M1). The best single
   improvement the phase 2 study found is worth about one run a race.
3. **The race.** Scores are counted against the mean of the 50 best raw scores. The source stands 0.6 to 1.7 runs
   over that anchor and the cut 2.3 under it. XING v2 is public since 01:18 UTC on December 14; every miner can
   race it or a fork of it from race 54 or 55 on (how fast that happens was not measured). A line that reaches the
   source's level then has reached a level that may no longer be carried.

### 7.3 Answer

The distance to XING v2 was 10, 17 and 17 runs. To pass it a v19 would first need the source's level (9 runs
above v17 in race 53), then XING v2's lead over the source (8 and 11 runs in the last two races), then more. No
measured change of ours is of that size, and the two largest levers XING v2 pulls, what it spends on reading and
thinking and an ending that orders unless something contradicts the cart, are the ones our rules and our last ten
versions pulled the other way.

**So the second condition of the user's question holds, as far as evidence can show it.** Not because the two
designs differ in kind: they are one family, and nothing XING v2 does is closed to `Loom`. Because of the ceiling
and the effort rule the line carries, because of the line's record, and because of the pace the race now sets.

## 8. Forking XING v2

### 8.1 What the fork rules ask, applied to this source

From AGENTS.md, "Public-winner fork submissions".

| Rule | State for XING v2 |
|---|---|
| Source public before the fork (binding check 1) | `code_available_at` 2026-12-14 01:18:06 UTC |
| Original kept byte for byte under `winners/`, unexecuted (rule 1) | done (section 2.1). An unmodified copy may be run for comparison |
| Strengths and weaknesses recorded before the work (rule 2) | sections 4 to 6 here; the selector's record and the fork's README are the author's to write |
| Up to three forks, different from each other (rule 10) | this would be the third. Its source is not fork_1's (VENUS) nor fork_2's (`sasu_v8`), though all three descend from Cairn |
| Size below 900,000 bytes, checked first | 954,481 now; 898,897 once the docstrings and the 26 unreachable units are gone, with more room in the duplicated helpers (section 2.4). Removal alone meets it |
| Substantive reachable change (binding check 3) | F1 below is decision logic that runs in every episode, and F2 is if its test supports it. Removals and renames do not count |
| No code or prompt from an agent that is not public (binding check 2) | fork_2's own additions stay unpublished until five days after each submission. What comes from our side is written anew in XING's structure, never copied |
| Submitted source explains nothing | all 209 docstrings go. Prompts stay as instructions; the names "KEN" and "Cairn" in the texts handed to the loop model state the lineage and are to be reworded |
| No task, race or validator identity (rule 6) | to be scanned by the builder. One id-like token sits in a docstring (X 5185) and goes with it |
| Inference (rule 7) against the run-cost rules | rule 7 lets a fork keep its source's models and reasoning settings; the run-cost rules hold every line to $0.0377 an episode. For this source the two collide (section 5.1). Decision 2 of section 9 |

### 8.2 The principle

What a fork of XING v2 buys is its measured level, and that level is carried by several hundred small rules whose
interplay nobody on our side has measured. So:

- **the fork keeps XING v2's behaviour wherever no change is argued;**
- **a change answers one measured weakness, names the assumption that fails, and has a judge of its own;**
- **XING v2 itself, which keeps racing, is the control inside every race.**

This is fork_2's lesson turned round. fork_2 took a source that stood 1 to 2 runs over the anchor, added 94
functions on the evidence of one world, and has been 6 to 11 runs under that source in each of four races.

### 8.3 The changes, in order

**F0. Housekeeping, with no change of behaviour.** Docstrings out; the 26 unreachable units out; the branches
behind switches that are off out; the profile stamp in the returned dialogue out (it is the source author's log).
*Judge:* every function left equals the source's by syntax tree, except those edited by name.

**F1. The cost of a run.**
- *The assumption that fails:* "an episode's own cap keeps the run under the validator's cap". The run total
  depends on the mix of tasks, which an episode cannot see. In race 53 the validator stopped 25 of XING v2's 180
  episodes (section 4.7).
- *The change:* one ceiling an episode that holds for any mix, and a check before each call with the call's
  expected cost. This is the team's rule 3, and the team has built it once.
- *What comes with it,* from the phase 1 and phase 2 studies: the guard's estimate must cover the heavy judgment's
  tail (it can think for 2,000 tokens); under a ceiling the second judgment of a swapped cart falls to the light
  model and undoes the first, so a cart that the heavy review named is not judged again on the light model (rules
  j2 and j3 of the phase 1 plan, section 4.6.1); key refusals are read as the validator reads them (rule 4), which
  XING's buyer engine cannot do (section 5.7).
- *What is not known:* XING v2's spend by kind of call, and so what each level of the ceiling takes away. By the
  estimate of section 5.1, at $0.0377 the sonnet brief leaves $0.012 to $0.02 for the loop, the plan and every
  judgment, which admits no heavy judgment at all. At $0.0433 (90% of the cap) or $0.0489 (the cap itself, about
  where XING v2 ran in race 53) more is left. **The level is to be measured before it is decided**: XING v2
  unmodified on the six cells of the phase 1 matrix at four seeds, every call logged (decision 2 of section 9).
- *The one saving that could keep the rule as it stands:* the reading of the request is the dearest single call.
  Whether haiku at high effort reads a request as well as sonnet at medium is a paired test of one arm; if it
  does, about a third of an episode's estimated spend is gone and $0.0377 comes within reach.
  - *Corrected on December 14, 07:10 UTC, by measurement:* the request reading is not the dearest call. It costs
    $0.0045 at the median; the question plan ($0.005, $0.013 and $0.019 at one, two and three goals) and the
    heavy cart judgment ($0.014) cost more. The level was decided by the registered rule: $0.0489
    ([`fork3-plan.md`](fork3-plan.md), sections 3.4 and 6).
- *Judge:* no episode above the ceiling; the projected run total with the validator's share; passes paired
  against XING v2 unmodified, cell by cell.

**F2. The interview at a budget of three or four: to be tested before it enters.**
- *The assumption that may fail:* "the sentence the planner took as a hint names the property the shopper holds
  back, so that property deserves a message of its own". In the bodies the first property XING v2 names is the
  held-back one in about a third of the cases, and a message that names one property covers one (section 4.6).
- *The change to test:* the hinted property goes out with a partner at every budget, as XING v2 itself sends it
  at a budget of two. It goes alone only where the request tells the agent to ask about it, and after a reply
  that asks for one question at a time. The scope is one test in `KmAsk.scarce_partner`; the cap of two
  properties a message on a clue task stays.
- *State of the evidence:* **supported in direction, not verified.** On one-item tasks XING v2 hears fewer
  held-back properties than the source in all four worlds with a budget of three (59% against 67% of 70
  together). On the tasks where it led with one property in every run, its passes are level with the source's (25
  and 24 of 44; section 4.6). The hearing difference alone is within chance.
- *Does it lean on one world?* It leans on the shopper answering for the first subject it holds, which the
  practice world's code states (decision D44). In a pacing world a pair is refused part of the time; the source's
  pair pays that too.
- *Judge:* locally, the hearing cells of the phase 2 study at a budget of three, paired against XING v2
  unmodified (about 70 episodes a cell and arm). In the race: held-back properties heard on the tasks of
  budget-three worlds, against XING v2.

**F3. Two rules that read the request's wording.**
- `stated_switch` goes. It never fired in 540 runs (section 5.7), and where it fires the agent asks nothing.
- The total net (`_v21_total_net`) is studied before it is touched. It is part of how the real duty of race 53
  was met, and in race 52 it told a total that no task owed (section 4.6).

**F4. Candidates, each to be verified before it enters.** None belongs in the first build.
- **Money and time across the items of a large basket.** XING v2 ends tasks of four or more items with about 30
  steps unused and passes them as rarely as the field (section 4.3). Whether its money or its clock ends them
  cannot be read from public bodies; the measurement of F1 will show it.
- **Unions and references in tool schemas** (`anyOf`, `$ref`, `const`). Ours handles them; XING v2 has no code for
  them. To be written anew when a world shows one. Whether a race world has is not readable from public bodies.
- **A pick rule and a budget for each item.** Ours reads them; XING v2 reads one of each for the whole order.
  Whether race requests state them per item is not readable.
- **The interviewer's chain walk without a round cap**, which shares the 60 model calls with the loop.

### 8.4 What not to bring from our side

| Ours | Why not |
|---|---|
| Record reading by code (class P) and the code proofs of the end path (class E) | P lost where facts are spelt differently (7 wins, 19 losses in that cell) and E's gain was on replica baskets. In races our line declines more than its source, not less (section 6.3). XING v2's end path decides the other way: by the absence of a contradiction |
| The planner rule H4 (keys read only) | XING v2 already leads a question with a name no key carries in 1.2% of cases; the source in 3.9% |
| The spelling rule S1 | worth close to nothing in the races seen (2 of 331 held-back properties have a spelling twin) |
| A refused cart write read from a false success flag | 1 of the 3,746 cart writes of the three agents in races 51 to 53 was not accepted |
| v17's shorter check prompt | XING v2's judge already has the view our fourth prototype arrived at |
| Lower guard estimates | bought nothing and broke the ceiling twice (phase 2 study, 6.2) |

### 8.5 Judges

1. **Static.** Untouched functions equal the source's by syntax tree; the binding checks of the fork rules.
2. **Local and paired, with XING v2 unmodified as the control arm**, on the matrix of the phase 1 plan. That
   matrix did not predict fork_2's race results, so it is used for what it can show: spend by kind of call, and
   whether a rule does what it is meant to do on the episodes it touches.
3. **In the race, registered before it.** The fork against XING v2 in the same race: in total, in the worst
   world, by budget, by number of items, and in episodes the validator stopped.

### 8.6 What the ranking asks of a fork (INFERRED from section 3)

- **A new version starts with two seeds** of 3.6 runs under the anchor. At XING v2's own three-race mean (+7.3) a
  fork would stand near the anchor in its first race and near +3.7 in its second. It cannot lead before its third
  race unless it is far above XING v2.
- **Its first job is the cut**, 2.3 runs under the anchor. XING v2 cleared it in three races of three (its lowest
  race was +0.7).
- **To pass XING v2's own window** the fork has to beat XING v2 in the same races. What the changes can be worth,
  from section 4: F1 about 1 to 6 runs in a race like race 53 and nothing in races like 51 and 52; F2 at most
  about a run for each world with a budget of three, if its test supports it; the large baskets of F4 a few runs
  where the budget is three. That is a few runs a race if they work, and XING's author can make the same repairs
  from the same public bodies.
- **Time.** Race 54's qualifying closes on December 14 at 19:00 UTC. F0 and F3 are small but are not a
  substantive change by the fork rules; F1 is, and it cannot be calibrated by then. No fork can be submitted
  without a ceiling the user has decided. The first race a measured build can enter is race 55 (qualifying closes
  December 15, 19:00 UTC).

### 8.7 Risks

- **XING's author releases a v3** with the cost and the interview repaired.
- **Many forks of XING v2 enter.** The anchor is the mean of the 50 highest raw scores less 0.011; if it rises
  towards XING v2's level, a fork at that level stands near the anchor, with the cut 2.3 runs below. How fast
  forks of a released winner arrive was not measured.
- **ORO's originality check.** The team's forks at a structural Jaccard of 0.80 to 0.89 were accepted, and two
  earlier attempts were rejected for a cause that stays unresolved. A rejection costs 18 hours.
- **The ceiling takes away what makes XING v2 good.** Hence the measurement before the decision.
- **The matrix may not show XING v2's race level** (it did not show fork_2's deficit). Then only the race judges.

## 9. Decisions that are the user's

**Taken on December 14, about 06:20 UTC** (after this document was written): XING v2 becomes the third fork; the
ceiling follows the recommendation of point 2; whether v18 races stays the user's decision; the hotkey is decided
after the build, with ridge/hot1 foreseen. They are recorded, with the plan that follows from them, in
[fork3-plan.md](fork3-plan.md). The points below are kept as they were put to the user.

1. **Whether XING v2 is forked as the third fork line.** Recommended. By the fork rules a team member records the
   selection, and the builds are Kevin's.
2. **The spend ceiling of that fork, and a measurement before it is chosen.**
   - The levels: $0.0377 (the rule as it stands, 80% of the cap), $0.0433 (90%), $0.0489 (the cap itself).
   - The measurement: XING v2 unmodified on the six cells of the phase 1 matrix at four seeds, 568 episodes with
     every call logged. By the estimate of section 5.1 it costs $25 to $35. It is a paid run and needs the user's
     instruction; the key's and the account's headroom are read first.
   - Arms worth a run each after it, about $20 to $25 an arm: the request read by haiku at high effort (the
     largest single saving, and the one that could keep $0.0377); the guard at each ceiling level.
   - A smaller run tests F2: the hearing cells at a budget of three, XING v2 with and without the change, about
     $20.
   - Recommended: measure, then take the lowest ceiling that keeps the sonnet reading of the request and one heavy
     cart judgment.
3. **fork_2 v18.** The readout registered before race 53 makes the bundled parity build the next submission as
   soon as it passes its judge (section 3.2). Recommended: it may race as a measurement if it is ready; no v19 is
   planned on that line; the builder's time goes to the fork first.
4. **The hotkey** the fork is submitted on: a third one, or `train`'s.
5. **Race 54** (qualifying closes December 14, 19:00 UTC): nothing new, or v18, or a first build of the fork with
   F0, F1 and F3 under a ceiling chosen without the measurement. Recommended: nothing unmeasured; the fork enters
   race 55 at the earliest.

## 10. Limits

- **Three races and nine worlds.** Budget, kind of shopper and price cap are tied together in them: all five
  worlds with a budget of two are pacing worlds, and four of the five have a price-cap tool. The split by budget
  is what the data show; which of the three carries it cannot be separated.
- **One world's difference between two agents is noisy** (a standard deviation of 2 to 3 runs, from the two
  validators' halves). The statements by budget rest on sums over four and five worlds.
- **XING v2's spend is an estimate.** The stopped episodes of race 53 are measured; what the run key held at the
  start and what each call cost are not public.
- **A task's step limit** is the largest step count any harvested run of it reached; **its number of items** is
  read from the carts of the runs that passed it.
- **The delegated readings** were re-read where the conclusions rest on them (section 1), not line by line
  elsewhere. Their own lists of what they did not read are at the head of each report.
- **`Hero` v1**, not public before about December 17, had the highest raw score of race 53 (44) with question forms
  and step use like the source's. If it is a fork of the source, that design holds more than our line has shown.
- **No paid run was made**, so nothing here measures a change of ours on XING v2.

## Files

| Path | What it is |
|---|---|
| [`scripts/fetch_published.py`](scripts/fetch_published.py), [`scripts/harvest_agent_race.py`](scripts/harvest_agent_race.py) | downloads of published sources and of one agent's public race bodies (public routes only; the feedback route serves only clients that accept gzip) |
| [`scripts/readers.py`](scripts/readers.py), [`scripts/build_runs.py`](scripts/build_runs.py) | run records from several harvest folders a race; one more cart-write form (a call answered with only `{"worked": true}`, first seen in race 53), added without editing fork_2's tools |
| [`scripts/race_record.py`](scripts/race_record.py), [`compare.py`](scripts/compare.py), [`by_world.py`](scripts/by_world.py), [`by_limit.py`](scripts/by_limit.py), [`by_items.py`](scripts/by_items.py), [`declines.py`](scripts/declines.py), [`paired_anatomy.py`](scripts/paired_anatomy.py), [`first_question.py`](scripts/first_question.py), [`held_position.py`](scripts/held_position.py), [`question_sizes.py`](scripts/question_sizes.py), [`order_messages.py`](scripts/order_messages.py), [`calls_by_world.py`](scripts/calls_by_world.py), [`cart_refusals.py`](scripts/cart_refusals.py), [`cutoff.py`](scripts/cutoff.py), [`tables.py`](scripts/tables.py) | the race readings of sections 3, 4 and 6; their outputs are in [`out/`](out/) under the same names (`paired_anatomy.py` once for XING v2 and once for our line, each against the source) |
| [`scripts/lineage.py`](scripts/lineage.py), [`unit_trace.py`](scripts/unit_trace.py), [`outline.py`](scripts/outline.py), [`docstrings.py`](scripts/docstrings.py), [`reach_static.py`](scripts/reach_static.py), [`twin_code.py`](scripts/twin_code.py) | the source readings of section 2 (syntax trees only; nothing is imported or run) |
| [`reads/`](reads/) | the four delegated readings of XING v2 against fork_2 v17: `search.md`, `interview.md`, `end-path.md`, `runtime.md` |
| `/work/_tensor/oro/local-runs/wesley-2026-12-14/` | the race bodies harvested for this study (outside the repository): `race53/raw` (20 agents), `harvest-xing/race51/raw` (XING v2), `race53-index.json` |
| [`../../winners/research/xing-lineage-2026-12-14/sources/`](../../winners/research/xing-lineage-2026-12-14/sources/) | the published originals, byte for byte, with their metadata |
