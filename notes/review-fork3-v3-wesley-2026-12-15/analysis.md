# fork_3 after v3: what it still lacks, and where it is weak

**Written.** December 15, 2026, from 02:45 UTC, by Wesley's Claude session, on the user's instruction (translated):
"fork_3 has been built up to v3. Some updates show, but no clear update does. Analyse concretely what is still
lacking and which part is weak."

**For.** The user; Kevin's builder session, which builds fork_3; Anthony.

**What was read.**
- fork_3's README and the build logs of v0 to v3.
- The call logs of the judges of v0 to v3 and of XING v2 on the same cells and seed (M0).
- The public status records of all 151 versions that raced in race 54.
- The public bodies of races 51 to 53, as harvested for the XING v2 study.
- Race 54's bodies for 23 versions, harvested once public at 03:39 UTC (section 1.1, added at about 04:10 UTC
  after the first commit of this file).

No paid call was made. Evidence is marked MEASURED (logs, public records), READ (source) or INFERRED.

## In brief

1. **In race 54 fork_3 v0 kept its source's level, and the source's level was low.**
   - v0 passed 31 runs of 180, and XING v2 passed 30, on the same tasks. The anchor was 36 runs; fork_2 v18 passed
     36 and Hero 42.
   - Half of race 54's tasks asked for four items or more (17% to 24% in races 51 to 53). XING v2 failed them by
     overspending (the validator stopped 49 of its runs), and v0 by declining early (86 declines, the median long
     one with 47 steps left). v0 was never stopped.
   - v0 was eliminated and XING v2 was carried. The difference is the window, not the race:
     - a new version carries two seed races at −0.02;
     - race 54 carried every new version at the anchor less one run or better, and none below;
     - XING v2 was carried on its races 52 and 53.
   - So nothing the fork changed cost XING v2's level in that race. The level itself is the problem.
2. **v1 to v3 changed only the money guard**: which model call gives way when the ceiling is near. None of L1 to L4
   touches a part that decides whether a run passes.
3. **The judges cannot show a difference of the size those changes can make, and they partly measure what a race
   does not pay.**
   - Counted as a race counts (one-item passes and complete baskets, of 153), the replica gives XING v2 110, v0 110,
     v1 105, v2 111 and v3 107. That is inside chance at one seed.
   - Long baskets were judged by goals correct. A race pays a run 1 or 0: race 53's 3,600 episodes hold no other
     reward.
   - The bar that stopped v2 and v3, "a basket declined with an empty cart", rests on a misreading. None of their
     three declined baskets was empty: they held one of three, four of five and three of four lines. By the bar's
     own words both passed it. XING v2's own rule declines a basket it cannot complete, and in a race an incomplete
     basket fails either way.
   - The replica holds none of the race's process duties.
4. **Races are decided in the interview, and that is fork_3's weakest part.**
   - Over races 51 to 53 (12,240 runs of 20 to 25 agents), a run that heard every held-back property passed 56% of
     the time, and a run that heard none passed 3%.
   - "Process requirement missed", the largest failure class (38% of XING v2's runs), is mostly the second case:
     73% of the runs that heard nothing end there, against 12% of those that heard everything.
   - XING v2 hears every held-back property in 33% to 50% of the runs that face one. That is the field's level,
     not better. In race 54 it was below it (35%; v0 41%, fork_2 v18 47%), and the XING family was the only one
     that led with a single property. v18's 5-run lead over v0 came where v0 heard nothing (10 of 14 runs).
   - Of the 436 held-back properties XING v2 faced, it heard 47%. It named 22% without hearing them, mostly inside
     a list that the shopper answered with "one at a time" or not at all. **It never named 31%** (136), although in
     132 of those cases the property's words stood in records it had read before its first message.
   - **The replica shows where in XING v2's pipeline that happens.** Its question plan held the held-back property
     in 135 of 140 episodes. When the plan ranked it first to third for its item, a message named it in 74 of 81.
     When the plan ranked it fourth or lower (54 episodes), a message named it in 13, and 20 passed against 54 of 81.
     - XING v2 names a median of 4 properties in a run, mostly one a message ("1-1-1", "1-1-2", "1-2-2"). fork_2
       v18 names 7 ("2-2-3").
     - So the plan finds the property, and the interview does not reach far enough down the plan to ask it.
   - No version since v0 touched the interview.
5. **Long baskets are the second weakness, and race 54 made them large.**
   - XING v2 itself gives long baskets up early (36 steps left at a decline in race 54) or overspends on them.
     fork_3's ceiling turns the overspending into more early declines.
   - By the other agents' pass rate, v0's failed declines in race 54 cost it about 5 passes, about 3 of them on
     tasks of four items or more; Hero's cost Hero about 2.
   - v1 to v3 only moved the deficit between the plan, the loop and the review.
   - A lever not yet tried: on long tasks a loop turn costs three to four times a short task's, because XING v2
     sends it with no reasoning field and the provider then thinks at its default. *Corrected December 15: thinking is
     about a third of a long turn's cost; the rest is mostly input (section 5).*
6. **The cart judgment is a third candidate, with mixed evidence.** On the replica the heavy judge approved
   carts that then failed as "request not met" in 31 of 149 cases, all on two tasks where the listing does not
   state a required property or nothing fits. In races XING v2 has the fewest "request not met" of the agents
   compared, so a change there needs its own test.
7. **What follows (section 7).**
   - Stop moving money between the guard's calls, and take v3's guard as it is.
   - First, the interview's reach: ask further down the plan while the shopper accepts a list. *This line also said
     "after a refused list ask the next unasked pick rather than the refused list's first". That is withdrawn
     (December 15, after the v4 plan's count from this file's own data): the held-back property stood first in the
     refused list 34 times and later 23, so the rule would skip the likelier one.*
   - Second, long baskets: spend less per long-task turn, so that the loop can finish a basket within the ceiling.
   - Test each on its own measure, and register a reading for the race before submitting.

**Terms.** *Held-back property*: a preference the shopper states only when asked about it by name; the race readers
infer them from the specific answers two or more harvested runs heard. *Heard*: a reply of the run answered it
specifically. *Run*: one task attempt (a race gives each version 180). *Anchor*: the race's reference score, the mean
of the 50 best raw scores less 0.011. *The guard*: fork_3's money ceiling of $0.0489 an episode, with a check before
each model call (fork plan, section 6).

## 1. Race 54

MEASURED: the public status records of the 151 versions that raced
([`out/race54_table.out`](out/race54_table.out), [`scripts/race_table.py`](scripts/race_table.py)).

| Rank by raw score | Version | Runs passed of 180 | Against the anchor (36.0) | Weighted score | Seed races in its window | Carried |
|---|---|---|---|---|---|---|
| 1 | Hero v1 | 42 | +6 | 0.2341 | 0 | yes |
| 2 | Cheer-up v57 | 42 | +6 | 0.2131 | 1 | yes |
| 20 | peanut v1 (public code) | 38 | +2 | 0.2008 | 0 | yes |
| 35 | **fork_2 v18** (`train` v5) | **36** | **0** | 0.1868 | 2 | yes |
| 53 | sasu_v8 (fork_2's source) | 34 | −2 | 0.2008 | 0 | yes |
| 86 | **fork_3 v0** (`me` v1) | **31** | **−5** | 0.1775 | 2 | **no** |
| 91 | **XING v2** | **30** | **−6** | 0.2286 | 0 | yes |

- **fork_3 v0 passed one run more than its source.** The guard, the housekeeping and the removed rule cost nothing
  that one race can see.
- **Who is carried.** Of the 104 versions with two seed races, the 33 at the anchor less one run or better were all
  carried, and the 71 at less two runs or worse were all eliminated. XING v2 (−6) was carried on its window (+12.6
  and +8.6 runs in races 52 and 53).
- **What a new fork_3 version must reach in its first race: the anchor less one run.** XING v2's own standing in
  races 51 to 54 was +0.7, +12.6, +8.6 and −6.0 runs. A version at exactly its level would have cleared that line
  in three of the four races.
- **fork_2 v18 passed 5 to 6 runs more than the XING family in race 54**, after trailing XING v2 by 10 to 17 runs
  in each of races 51 to 53 as v17 and earlier. Section 1.1 reads where, from race 54's bodies.

### 1.1 Race 54, read from its bodies

**Read** December 15, 03:39 to 04:10 UTC. The bodies were public at 03:39 UTC. 23 versions were harvested (4,140
runs): ours, XING v2, the top of the race and a spread below. MEASURED, outputs `out/race54_*.out`.

**The race was made of long baskets.** Of its 90 tasks, 46 asked for four items or more (51%). In races 51 to 53
that share was 17%, 19% and 24%, and one-item tasks fell from 31 and 36 to 21 and now 10.

| Items | Tasks | fork_3 v0 | XING v2 | fork_2 v18 | Hero |
|---|---|---|---|---|---|
| 1 | 10 | 13 of 20 | 14 of 20 | 16 of 20 | 16 of 20 |
| 2 | 14 | 5 of 28 | 6 of 28 | 6 of 28 | 8 of 28 |
| 3 | 20 | 9 of 40 | 7 of 40 | 7 of 40 | 5 of 40 |
| 4 or more | 46 | 4 of 92 | 3 of 92 | 7 of 92 | **13 of 92** |
| **All** | 90 | **31** | **30** | **36** | **42** |

([`out/race54_by_items.out`](out/race54_by_items.out); this is reading B of the v0 review.)

**How the long tasks ended** ([`out/race54_decline_cost.out`](out/race54_decline_cost.out),
[`scripts/decline_cost.py`](scripts/decline_cost.py), [`out/race54_cutoff_xing.out`](out/race54_cutoff_xing.out),
[`out/race54_declines.out`](out/race54_declines.out)).

| Tasks of four items or more (92 runs each) | Passed | Declined | Steps left at a decline, median | Stopped by the validator |
|---|---|---|---|---|
| fork_3 v0 | 4 | **63** | **47** | 0 |
| XING v2 | 3 | 26 | 36 | **32** |
| fork_2 v18 | 7 | 49 | 31 | 0 |
| Hero | 13 | 40 | 7 | 0 |

- **XING v2 overspent again.** The validator stopped 49 of its 180 runs for a spent run key: 32 on long tasks, but
  also 2 on one-item tasks late in a run. Three other versions lost 39 to 44 runs the same way.
- **fork_3 v0 was never stopped: the guard held.** Instead it declined 86 runs, 79 of them with ten steps or more
  left.
- **The guard turned validator stops into early declines, and neither passes a long basket.** By the other agents'
  pass rate on the same tasks:
  - v0's failed declines cost it about 5 passes (84 runs); the 61 on tasks of four items or more cost about 3;
  - XING v2's stops cost about 6 (about 3 on tasks of four items or more) and its declines about 2;
  - Hero's declines cost about 2, and v18's about 3.
  - *These costs count every task size unless the line says otherwise; the long-task figures were added on
    December 15, when the first version's "about 5" was found cited as a long-task figure.*
- **Declining early on a long basket is XING v2's own habit, not only the ceiling's.** XING v2 also declined with
  36 steps left; Hero declined with 7 left. The study found the same in races 51 to 53 (a median of 33.5 steps
  unused on tasks of four items or more).

**Hearing in race 54** ([`out/race54_hearing.out`](out/race54_hearing.out),
[`out/race54_held_exploration.out`](out/race54_held_exploration.out), [`out/race54_compare.out`](out/race54_compare.out)).

| | fork_3 v0 | XING v2 | fork_2 v18 | Hero | sasu_v8 |
|---|---|---|---|---|---|
| Runs facing a held-back property that heard every one (of 106) | 40.6% | 34.9% | **47.2%** | 45.3% | 42.5% |
| Held-back properties heard (of 136) | 44.1% | 39.0% | **52.2%** | 48.5% | 46.3% |
| Held-back properties never named | 34.5% | 36.7% | 26.5% | 25.7% | 27.9% |
| First message names one property: several-item / one-item tasks | 29% / 70% | 38% / 70% | 0% / 0% | 0% / 0% | 1% / 0% |

- **Every other harvested version leads with two properties** (peanut with three). Only the XING family leads
  with one, and it hears least.
- **The field's median share that heard every one was 41.5%**; v18 had the highest of the 23.

**Where the gaps come from** ([`out/race54_gap_anatomy.out`](out/race54_gap_anatomy.out),
[`scripts/gap_anatomy.py`](scripts/gap_anatomy.py)). On each task, the runs one version passed beyond the other,
by how the other's run failed:

| | Net | v0's failed runs on those tasks |
|---|---|---|
| fork_2 v18 over v0 | +5 (14 against 9) | v0 heard nothing in **10 of 14** (7 orders missing a process requirement on one- and two-item tasks); 4 v0 declines on tasks of three items or more |
| Hero over v0 | +11 (19 against 8) | v0 heard nothing in **10 of 19**; v0 declined in **9 of 19**, mostly on tasks of three items or more |
| v0 over XING v2 | +1 (6 against 5) | XING v2 was stopped in 2 of the 6 and declined in 3; v0 heard nothing in 2 of the 5 it lost |

**The registered readings of the v0 review (section 8 there).**
- **A, the first property against XING v2's own two runs**
  ([`out/race54_reading_A.out`](out/race54_reading_A.out)):
  - XING v2's two runs agreed on 50.0% of one-item tasks and 73.3% of tasks of four items or more.
  - v0 agreed with XING v2 on 55.0% and 49.5%.
  - The gap on long tasks less the gap on one-item tasks is **+28.9 points, above the registered 15**. It reads as
    v0 asking without XING v2's plan on long tasks: v0 sends those plans to the light model, which returned none in
    11 of 13 calls on the replica. The builder's assessment puts this reading's false alarms at about one in five.
- **B, passes by number of items**: the table above.
- **C, declines on one-item tasks**: v0 1, on a task other runs passed; XING v2 0, with 2 runs stopped.

**What race 54 adds.**
- **The interview is still the first weakness.** v18's lead over v0 came where v0 heard nothing (10 of 14), and
  the XING family is the only one that leads with a single property.
- **Long baskets are the second, and the races are moving towards them.** In race 54 they were half the tasks.
  XING v2 failed them by overspending, v0 by declining early. Hero passed 13 of 92.

## 2. What v1 to v3 changed, and what the judges can see

### 2.1 Every change since v0 is in the guard

| | Change | What it answers | Part of the agent |
|---|---|---|---|
| v1: L1 | The heavy model plans whenever the plan's own estimate fits | v0's empty plan by the light model | guard |
| v1, v2, v3: L2 | Where the heavy plan does not fit, the light model plans at effort "low" | the same | guard |
| v1, v2, v3: L3 | Rule 5 only where the second look would fall to the light model | a heavy verdict undone | guard |
| v3: L4 | The light decline review at effort "low" | an empty review on baskets | guard |

Each answers a fault the guard itself made (a call that returned nothing, or a verdict it overrode). None changes
what the agent searches, asks, judges or orders when money is not short. So the most these versions could do is
bring fork_3 back to XING v2's level on the episodes the guard touches. That is what race 54 shows v0 already had.

### 2.2 The replica, counted as a race counts

MEASURED ([`out/replica_arms_s0.out`](out/replica_arms_s0.out), [`scripts/replica_arms.py`](scripts/replica_arms.py)).
The same eight cells at seed 0: four one-item cells of 30 tasks, and 33 baskets of two to five goals.

| Arm | One-item passed, of 120 | Baskets complete, of 33 (K2 / K3 / K4 / K5) | Goals correct, of 129 (the judges' measure) | **One-item and complete baskets, of 153** |
|---|---|---|---|---|
| XING v2 | 95 | 15 (7 / 5 / 1 / 2) | 78 | **110** |
| fork_3 v0 | 97 | 13 (7 / 5 / 1 / 0) | 74 | **110** |
| fork_3 v1 | 94 | 11 (6 / 4 / 0 / 1) | 67 | **105** |
| fork_3 v2 | 94 | 17 (8 / 5 / 3 / 1) | 71 | **111** |
| fork_3 v3 | 92 | 15 (8 / 6 / 0 / 1) | 74 | **107** |
| fork_2 v18 reference | 90 | 13 (6 / 6 / 1 / 0) | 76 | 103 |

- **The five XING arms lie within 6 of each other.** At this size and one seed the paired noise is about ±5. The
  replica therefore cannot tell any of these versions from XING v2.
- **The race does not pay goals correct.** Race 53's 3,600 public episodes carry a reward of 0 or 1 and nothing in
  between (MEASURED). A basket of four goals with three right is a failed run. The judges of v1 to v3 ranked the
  versions by goals correct on 11 long baskets (28, 32 and 30 against v0's 33). By complete baskets, the race's
  measure, v2 stands highest of all arms (17), and none of the differences means anything.

### 2.3 The declined baskets were not empty

MEASURED: the store's own answers to every cart write in the world records.

| Arm | Cell | Goals | Lines the cart held when the agent declined | Episode cost |
|---|---|---|---|---|
| v1 | K4 | 4 | 0 | $0.0458 |
| v1 | K5 | 5 | 0 | $0.0467 |
| v2 | K3 | 3 | **1** | $0.0498 |
| v2 | K5 | 5 | **4** | $0.0442 |
| v3 | K4 | 4 | **3** | $0.0454 |
| fork_2 v18 at $0.0489 | K4 | 4 | **3** | $0.0429 |

- **The build logs of v2 and v3 call all of these "declined with an empty cart".** Three of the five fork_3 declines
  held lines. The v3 log says of its K4 decline that "no line was in the cart"; the store's answers show three
  lines, `p-10dea96f8a77`, `p-3cd39e875c73` and `p-ae500f565d07`, still in it at step 93.
- **Why they declined** (READ, X 12238-12241): XING v2's wrap-up buys a basket only when it is whole
  (`fill_short_cart`), unless the request forbids ending without a purchase. A basket with a missing line is
  declined. The money ran out before the last line was found.
- **By its own words, v2 and v3 passed the bar** "no basket declined with an empty cart after a loop turn was
  refused for money". Their declined baskets were not empty. Only v1's two were, and that bar was set after v1.
- **What such a decline costs in a race: nothing beyond the missing line.** An incomplete order and a decline both
  fail. The cost is the missing line, which is the guard's money on long tasks (section 5).
- **What then remains against v3's registered outcomes** is goals correct on K4 and K5: 30 against v0's 33. The race
  does not pay that measure. By complete baskets v3 stands with XING v2 (15 of 33 each).

## 3. Where XING v2's runs are lost

MEASURED on the public bodies of races 51 to 53 (the study's harvest; race 54 is read in section 1.1).

### 3.1 Hearing decides a run

[`out/hearing_decides_r51-53.out`](out/hearing_decides_r51-53.out), [`scripts/hearing_decides.py`](scripts/hearing_decides.py).

| Runs, races 51 to 53 | What the run heard | Runs | Passed | Process requirement missed | Request not met | Other |
|---|---|---|---|---|---|---|
| All agents | every held-back property | 3,275 | **55.6%** | 11.8% | 23.4% | 9.2% |
| All agents | some | 1,042 | 13.9% | 50.8% | 24.9% | 10.5% |
| All agents | none | 3,641 | **3.0%** | **72.8%** | 23.5% | 0.8% |
| All agents | the task holds none that anyone heard | 4,282 | 26.9% | 34.0% | 31.9% | 7.2% |
| XING v2 | every one | 148 | 60.1% | 10.1% | 15.5% | 14.2% |
| XING v2 | some | 46 | 19.6% | 54.3% | 19.6% | 6.5% |
| XING v2 | none | 154 | 5.8% | 69.5% | 18.2% | 6.5% |

- **"Process requirement missed" is mostly a need not heard.** It is the largest failure class of every agent (38%
  of XING v2's runs). The race does not say which requirement was missed, and the replica cannot model it
  (`notes/qualifying-replica/README.md`, "No race mode is built").
- **XING v2 is at the field's level, not above it.** The share of its runs that heard every held-back property was
  33.1%, 50.0% and 44.9% in races 51 to 53. The medians of all harvested agents were 36.3%, 48.4% and 42.3%.
- **The size of the lever.** In races 51 to 53 XING v2 faced a held-back property in 348 runs and missed one in 200,
  of which 18 passed. Had it heard them and then passed as often as its runs that did (60%), it would have passed
  about 100 more runs in three races. That is a ceiling on the lever, not a forecast. A tenth of it is about 3 runs
  a race, the size of race 54's line for a new version.

### 3.2 Why a held-back property goes unheard

[`out/held_exploration_r51-53.out`](out/held_exploration_r51-53.out),
[`scripts/held_exploration.py`](scripts/held_exploration.py). Each held-back property of each run is placed in one
class.

| Agent | Held-back properties | Heard | Named, not heard | **Never named, its words read before the first message** | Never named, read only later | Never seen |
|---|---|---|---|---|---|---|
| XING v2 | 436 | 47.0% | 21.8% | **30.3%** | 0.9% | 0.0% |
| sasu_v8 | 436 | 46.1% | 23.6% | 28.9% | 0.9% | 0.5% |
| fork_2 (`train`) | 436 | 43.6% | 17.9% | 36.9% | 0.9% | 0.7% |
| Hero | 102 | 38.2% | 34.3% | 25.5% | 2.0% | 0.0% |
| Cheer-up | 102 | 48.0% | 18.6% | 31.4% | 2.0% | 0.0% |
| child | 248 | 52.0% | 18.1% | 29.4% | 0.4% | 0.0% |

- **The property is almost always in front of the agent before it asks.** Every agent read the held-back
  property's name in listing records before its first message in nearly every run. The loss is in what it chose
  to ask, not in what it explored.
- **"Read" here is a weak test**: common attribute names such as "material" stand in most records. What the table
  shows is that the agent had the name available, not that it was salient.

[`out/named_not_heard_r51-53.out`](out/named_not_heard_r51-53.out),
[`scripts/named_not_heard.py`](scripts/named_not_heard.py): XING v2's held-back properties that a message named
and the shopper did not answer.

| | XING v2 | sasu_v8 | Hero |
|---|---|---|---|
| Named and not heard | 72 | 83 | 32 |
| Not first in its message | 49 | 60 | 21 |
| In a message of 2 / 3 / 4 or more properties | 40 / 12 / 16 | 39 / 44 / 0 | 9 / 1 / 22 |
| The reply asked to ask one thing at a time | 33 | 44 | 16 |
| The reply answered another property or nothing in particular | 35 | 36 | 14 |

- **Two thirds were not the first property of their message**, and nearly half drew a request to ask one thing
  at a time. A list loses its later properties to a pacing shopper.
- This count matches a property to the names a question lists, which is stricter than the table above (72 of its
  95 "named, not heard").
- **After a list is refused, the agent asks the list's first property again**
  ([`out/after_pacing_r51-53.out`](out/after_pacing_r51-53.out), [`scripts/after_pacing.py`](scripts/after_pacing.py)).
  - XING v2 did so after 78 of the 143 lists a shopper refused with "one at a time"; after 56 it had no message
    left.
  - Where the held-back property stood later in the refused list (23 lists), it was heard in the end twice.
  - The other agents do the same (sasu_v8 95 of 184; Hero 23 of 75).
- **Near names explain little** ([`out/near_names_r51-53.out`](out/near_names_r51-53.out),
  [`scripts/near_names.py`](scripts/near_names.py)). In 15 of the 136 held-back properties XING v2 never named, it
  had asked a near name instead, such as "packaging type" for "pack type". The rest are plain choices of other
  properties.

### 3.3 One race-53 task, read run by run

`t-4cb2f371ce` (pillow cases, budget 2, a pacing shopper): XING v2 failed both runs as process misses, Hero passed
both. MEASURED, from the bodies.

| Run | First message | Reply | Second message | Reply | Result |
|---|---|---|---|---|---|
| XING v2 | "recommended gender or material" | "one enquiry from you, one answer from me" | "recommended gender" | "I hold no tilt there" | failed |
| XING v2 | "age group or material" | the same request to ask one thing | "age group" | (no preference) | failed |
| Hero | "material or recommended gender" | the held-back material, stated | (eight properties) | "send just one query" | passed |
| Hero | "material or pillow shape" | "raise the most important thing first" | "material" | the held-back material, stated | passed |

- **XING v2 put the held-back property second, and after the pacing reply it kept the wrong one.** Its second
  message dropped "material" and asked the first property again alone.
- **Hero led with the right property**, or chose it when asked to narrow down.
- One task proves nothing by itself. It shows the two mechanisms of section 3.2 in one place.

### 3.4 Where in XING v2's own pipeline the need is lost (replica)

MEASURED ([`out/plan_rank_of_need.out`](out/plan_rank_of_need.out),
[`scripts/plan_rank_of_need.py`](scripts/plan_rank_of_need.py)). The replica's task data name each held-back
property, and the call logs hold every question plan. Seven one-item tasks hold one; XING v2 and v0 to v3 ran each
in four cells, 140 episodes.

| Where the plan put the held-back property | Episodes | A message named it | Passed |
|---|---|---|---|
| First for its item | 22 | 22 | 12 |
| Second | 40 | 40 | 30 |
| Third | 19 | 12 | 12 |
| **Fourth or lower** | **54** | **13** | 20 |
| Not in the plan | 5 | 0 | 3 |

- **The plan nearly always holds the property** (135 of 140). The hint marks it in 30 of those 135 cases; the
  plan puts hinted picks first.
- **Passes follow the rank**: 54 of 81 episodes passed where the plan ranked the property first to third, and 20 of
  54 where it ranked it fourth or lower.
- **Below the third place the interview seldom gets to it.** Every episode of the dining set task
  (`t-20fcb00ff0`, table base) had it fourth or lower.
- **How far the interview reaches** ([`out/coverage_replica.out`](out/coverage_replica.out),
  [`scripts/coverage.py`](scripts/coverage.py)):

  | Arms (one-item cells) | Runs | Distinct properties named in a run, median (mean) | Commonest question sizes |
  |---|---|---|---|
  | XING v2 and fork_3 v0 to v3 | 600 | **4** (4.64) | 1-1-1 (132), 1-1-2 (123), 1-2-2 (115), 1-2-1 (78) |
  | fork_2 v18 reference, 4 seeds | 480 | **7** (4.74) | 2-2-3 (244), 2-1-1 (193), 2-2-1 (39) |

  XING v2 asks one property in most of its messages at a budget of three (study, section 4.6: "1-2-2" against the
  source's "2-2-3"). v18's mean is close to XING's because it narrows to one property after a pacing reply ("2-1-1").
- **The shortfall is the interview's reach, not its exploration or its plan.** It is the mechanism F2 was meant
  to address (a partner for the hinted property at a budget of three). F2 was never built or tested.

### 3.5 The replica says the same

MEASURED ([`out/replica_tasks.out`](out/replica_tasks.out), [`scripts/replica_tasks.py`](scripts/replica_tasks.py)).
Over the four one-item cells and the five XING arms (600 runs), the failures that are not `unjudged` are:
- held-back needs not found: 55;
- request not met: 47;
- not the best option: 4.

| Task | XING arms, of 20 runs | fork_2 v18 reference, of 16 (4 seeds) | What fails |
|---|---|---|---|
| `t-20fcb00ff0` (dining set; the held-back property is the table base) | **0** | 4 | needs not found 19. In qualifying v18 asked "pack size, table base or table height" and passed both runs; XING v2 and v0 asked one property at a time and never named it |
| `t-fc0b16b797` (glasses; the right ending is no purchase) | 0 | 0 | request not met 20: every agent orders |
| `t-a9bf915ffc` (sweatshirt; "cross off anything with sleeve length short") | 7 | 13 | request not met 13: a listing that states no sleeve length is bought |
| `t-0040fbe66b`, `t-108fbf1075`, `t-4c419a2ae3`, `t-e622afe641`, `t-6fd2a792df` | 10, 10, 12, 14, 14 | 10, 12, 12, 10, 8 | needs not found |

- **Held-back needs heard on the replica**: XING v2 13 of 32, v0 17, v1 16, v2 18, v3 15, fork_2 v18 17. No
  version moved it, and none was meant to.
- **The held-back property named at all** ([`out/replica_named.out`](out/replica_named.out),
  [`scripts/replica_named.py`](scripts/replica_named.py)): XING v2 and v0 to v3 in 87 of 140 runs, fork_2 v18 in 80
  of 112.

## 4. The cart judgment

MEASURED on the replica (the five XING arms, one-item cells, the last judgment before the order).

| Who approved the ordered cart | Orders | Passed | Request not met |
|---|---|---|---|
| The heavy model, on a cheapest, most or least pick | 149 | 98 | **31 (20.8%)**: `t-fc0b16b797` 18, `t-a9bf915ffc` 13 |
| The light model, on any other pick | 387 | 317 | 14 (3.6%) |

- **The heavy judge approves a cart whose listing does not state what the request requires**: sleeve length on the
  sweatshirt; on the glasses, a listing although nothing in the store fits.
- **Its verdict on the unstated property is not stable.** On the sweatshirt listing that states no sleeve length
  (`p-eb4d46dfb609`), it rejected the listing for that reason in two cells of XING v2's run (A, C) and named it as
  the cheaper fit in a third (B). In v0's run it approved it in three cells and named it as the better listing in
  the fourth.
- **READ.** The judge's prompt names "unverified" requirements, and the source then checks out "the cart as it is"
  when no listing shows them (X 9683-9687). On the replica no judgment listed any.
- **In races the evidence points the other way.** XING v2 ended 112 of 540 runs as "request not met", the fewest of
  the agents compared (sasu_v8 151, fork_2 175, emerald 151). The study found that fork_2's proofs by code did not
  pay in races (study, section 8.4). A rule that treats an unstated property as unmet would lean on how the
  qualifying worlds judge it. **To be tested on race bodies before any change.**

## 5. The fork's own part: the ceiling on long tasks

MEASURED ([`out/loop_turn_cost.out`](out/loop_turn_cost.out), [`scripts/loop_turn_cost.py`](scripts/loop_turn_cost.py)).

| Loop turns of the light model | Turns | Thinking tokens, median / 90th | Cost, median | Seconds, median / 90th |
|---|---|---|---|---|
| Short tasks, effort "high" (XING v2) | 661 | 276 / 1,011 | $0.0006 | 2.9 / 6.2 |
| Long tasks (60 steps or more), no reasoning field (XING v2) | 132 | 1,278 / 2,893 | $0.0022 | 7.4 / 15.2 |
| Long tasks, no reasoning field (fork_3 v3) | 167 | 1,243 / 3,148; one turn cut at 8,000 | $0.0019 | 6.8 / 16.5 |

- **On long tasks the source sends the loop with no reasoning field** (READ, `V15_LONG_EFFORT`, X 2771-2776). Its
  author measured a turn at 7.1 seconds that way, against 10 to 11 at "high" (study, section 5.1). The provider
  runs a missing field as thinking at the model's default ([Claude 5.5 guide](https://openrouter.ai/docs/cookbook/evaluate-and-optimize/model-migrations/claude-5-5)).
- **So a long-task turn costs three to four times a short one**, and a long basket's loop costs $0.0083 at the
  median and up to $0.029. Under a ceiling of $0.0489 that is the money v1 to v3 kept moving between the plan, the
  loop and the review.
  - *Correction, December 15 (the v5 review, section 6).* The "so" overstates thinking's part. In these runs, with
    the provider's prompt cache, thinking is a median 32-38% of a long-task turn's cost. That is a median of about
    $0.002 of a long basket's loop ($0.0031-0.0041 on average, up to about $0.017). The rest of the gap to short
    turns is mostly the turn's input: long tasks carry longer contexts.
    ([`../review-fork3-v5-wesley-2026-12-15/out/thinking_share.out`](../review-fork3-v5-wesley-2026-12-15/out/thinking_share.out))
- **The run-cost rules name this lever** ("large tasks fit by spending less per step"). No version has tried it.
  Whether a long-task turn decides as well with less thinking is not known. A replay of logged turns, comparing the
  tool calls chosen, would show it for a few cents.
- **What it is worth in a race depends on the mix.**
  - Over races 51 to 53, a fifth of the tasks had four items or more, and XING v2 passed 10 of its 108 runs on them.
  - In race 54 they were half the tasks (section 1.1). v0 declined 63 of its 92 runs on them, with a median of 47
    steps left; by the other agents' pass rate its 61 failed declines there cost it about 3 passes (all its failed
    declines, at every task size, about 5). *This figure was first given as about 5, which counts every task size;
    corrected December 15.*
  - XING v2, with no ceiling, did no better: its long-task runs were stopped by the validator or declined with 36
    steps left. Hero passed 13 of 92.
  - So the limit is the cost of a step on a long task, not the ceiling's level. *This sentence was "little" in the
    first version of this file, written before race 54's bodies were read; corrected December 15, after 04:10 UTC.*

## 6. Why no version shows a clear update

1. **Nothing aimed at passes.** All four changes since v0 sit in the guard (2.1). Their best case was XING v2's
   level, which v0 already had in race 54 (section 1).
2. **The instrument cannot see a few runs.** One seed, 120 one-item tasks and 33 baskets give a paired noise of
   about ±5 (2.2). A change worth 3 runs a race is invisible there.
3. **It measures what the race does not pay**: goals correct on long baskets, and declines whose cart held lines
   (2.2, 2.3).
4. **It is blind where races are decided.** The replica has the qualifying tasks' held-back needs, which it calls
   "needs not found", but none of the race's process duties. The race's largest failure class is mostly needs not
   heard (3.1). So hearing is the one race-relevant thing the replica measures well, and no version has changed it.

## 7. What to do next

In order of what the evidence supports.

1. **Stop tuning the guard.**
   - v3 holds L2 and L4, which remove two faults certain in the logs: calls that returned nothing.
   - By the store's own record it passes the bar that held it back (2.3). What remains against it is a measure the
     race does not pay.
   - Freezing it as the guard's baseline is the user's decision.
   - Further allocation changes should wait for a race readout that shows the guard losing runs.
2. **Work on the interview's reach, where races are decided.**
   - **What is lost, and where.**
     - In races, 31% of the held-back properties were never named, though their names stood in records the agent
       had read (3.2).
     - On the replica the plan held the property in 135 of 140 episodes. The interview named it whenever the plan
       ranked it first or second, and seldom when the plan ranked it fourth or lower (13 of 54; 3.4).
     - XING v2 names a median of 4 properties a run, one a message, where fork_2 v18 names 7.
   - **Two candidate changes, both to be tested:**
     - **Reach further down the plan while the shopper accepts a list.** At a budget of three, ask two properties
       where XING v2 asks one. That is F2 of the fork plan, still unbuilt and untested.
     - ~~**After a refused list, ask the next unasked pick, alone.**~~ **Withdrawn December 15.** Today XING v2
       asks the refused list's first property again (78 of 143); where the held-back property stood later in that
       list, it was heard twice in 23 (3.2). But it stood first in that list 34 times, against 23 later (the v4
       plan's count from this file's data), so asking the next unasked pick would skip the likelier one. I had
       not checked where it stood before recommending this.
     - **The cost to weigh**: a list loses its later properties to a pacing shopper (3.2), which is why XING v2
       asks one at a time. The two changes pull in opposite directions on pacing worlds, so the test must hold
       pacing and confused shoppers apart.
   - **The test.**
     - The hearing cells of the phase 2 study, against XING v2 at several seeds: needs heard and passes, by kind of
       shopper.
     - A race reading registered before submission.
     - The rule must not lean on one world's wording.
3. **Long baskets: spend less per step** (section 5 and 1.1).
   - A replay of logged long-task turns at effort "low" and with thinking off, comparing the tool calls chosen with
     the source's, costs a few cents.
   - If the calls agree, judge the change on the long baskets (K4, K5) by complete baskets, and register a race
     reading on tasks of four items or more: declines and steps left at a decline.
   - Race 54's mix is the reason this comes second and not last.
4. **The cart judgment on unstated properties** (section 4): read the race bodies first. Take orders that failed as
   "request not met" where another run passed with another listing. Ask whether the failed listing left a required
   property unstated. No change before that.
5. **Judge as the race pays.** Count one-item passes and complete baskets, not goals. Add seeds where a change is
   meant to move a few runs. Keep a registered race reading for every submitted version.

## 8. Limits

- **One race of v0.** Race 54 shows v0 level with XING v2 in total. It cannot show a loss of a few runs.
- **The cost of a decline** in 1.1 is estimated by the other harvested agents' pass rate on the same task. It is
  an estimate of what an ordering run would have passed, not a measurement.
- **The held-back properties are inferred** from what two or more harvested runs heard. Tasks whose need no run
  heard count as holding none, so the hearing figures are lower bounds.
- **"Read before the first message"** shows that the name was available, not that it was prominent (3.2).
- **The replica's two tasks behind the judge's approvals** (section 4) are qualifying tasks. Race evidence on the
  same mechanism is indirect.

## Files

| | |
|---|---|
| [`scripts/race_table.py`](scripts/race_table.py), [`out/race54_table.out`](out/race54_table.out) | race 54's standing from the status records of its 151 versions |
| [`scripts/replica_arms.py`](scripts/replica_arms.py), [`out/replica_arms_s0.out`](out/replica_arms_s0.out) | the replica judges counted as a race counts, and the declined baskets with what their carts held |
| [`scripts/replica_tasks.py`](scripts/replica_tasks.py), [`out/replica_tasks.out`](out/replica_tasks.out) | the one-item tasks of the replica, the XING arms against the fork_2 v18 reference at four seeds |
| [`scripts/hearing_decides.py`](scripts/hearing_decides.py), [`out/hearing_decides_r51-53.out`](out/hearing_decides_r51-53.out) | outcomes by what a run heard, races 51 to 53 |
| [`scripts/held_exploration.py`](scripts/held_exploration.py), [`out/held_exploration_r51-53.out`](out/held_exploration_r51-53.out) | why a held-back property went unheard |
| [`scripts/named_not_heard.py`](scripts/named_not_heard.py), [`out/named_not_heard_r51-53.out`](out/named_not_heard_r51-53.out) | the held-back properties named and not heard |
| [`scripts/after_pacing.py`](scripts/after_pacing.py), [`out/after_pacing_r51-53.out`](out/after_pacing_r51-53.out) | what an agent asks after a refused list |
| [`scripts/near_names.py`](scripts/near_names.py), [`out/near_names_r51-53.out`](out/near_names_r51-53.out) | never-named held-back properties displaced by a near name |
| [`scripts/plan_rank_of_need.py`](scripts/plan_rank_of_need.py), [`out/plan_rank_of_need.out`](out/plan_rank_of_need.out) | where the question plan put the held-back property, and whether a message named it (replica) |
| [`scripts/coverage.py`](scripts/coverage.py), [`out/coverage_replica.out`](out/coverage_replica.out) | how many properties a run names, and its question sizes (replica) |
| [`scripts/replica_named.py`](scripts/replica_named.py), [`out/replica_named.out`](out/replica_named.out) | the held-back property named first and at all, task by task (replica) |
| [`scripts/loop_turn_cost.py`](scripts/loop_turn_cost.py), [`out/loop_turn_cost.out`](out/loop_turn_cost.out) | a loop turn's thinking, cost and time on short and long tasks |
| [`scripts/gap_anatomy.py`](scripts/gap_anatomy.py), `out/race54_*.out` | race 54: the run records' build, outcomes, by world and by items, the validator's stops, declines, hearing, the registered readings A to C, and the gaps between versions |
| `/work/_tensor/oro/local-runs/wesley-2026-12-15/` | race 54's status records and bodies as fetched (`race54/raw`, 23 versions) |
