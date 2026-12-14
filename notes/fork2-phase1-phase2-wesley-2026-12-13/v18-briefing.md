# fork_2 v18: briefing for the builder

**Written.** December 14, 2026, 04:30 to 05:45 UTC, by Wesley's Claude session, on the user's instruction to brief
Kevin for the v18 build. **Revised 06:10 to 07:15 UTC** after the user's three decisions (section 8): section 2.3
is new, and sections 1, 5, 6, 7 and 9 follow it. **Corrected at 13:00 UTC** from
[the builder's assessment](assessment-kevin.md): the race-53 counts of section 2.3 and section 5, where the cart
reader had not read one world's cart writes (one task is of three items, not one; no conclusion changes).

**For.** Kevin and Kevin's builder session, which owns fork_2's builds.

**How to read it.** Every statement here is a claim for the builder to check (AGENTS.md, "Review assessment").
Each names the script, output or file that carries it. Paths are relative to this folder unless they start with
`forks/`. Runs are under `/work/_tensor/oro/local-runs/wesley-2026-12-13/`.

## 1. In brief

**v18 is v17 with three changes: twelve functions, one prompt, one new helper, three constants.**

| | Change | Functions | What it is for |
|---|---|---|---|
| **B** | The cart judge is told each cheaper listing's category, and a heavy review is not undone by a light one | `CartCheck.short_record`, `CartCheck.check_cart` | cheapest-rule tasks where the cheaper listing's title names another kind of product |
| **C** | The planner picks among the keys it has read, names a misspelt key properly in a field of its own, and replies with nothing but the JSON | `Interview.lanes_in_order`, `question`, `ask_text`, `told_about`, the `PLAN` prompt, new `_spelt_alike` | questions about properties no listing carries; misspelt keys; a plan reply that carries its working |
| **D** | The spend ceiling rises to the validator's own cap for calls of the light model; every heavy call keeps the line it has (the user's decision of December 14) | `_Limits.set_times`, `Runtime.heavy_plan_fits`, `fits`, `judges`, `Chains.trail_models`, `Ending.dear_review`; `CAP_SHARE`, new `HEAVY_SHARE` and `HEAVY_CEILING` | tasks of several items whose loop the guard ends with the cart short |

- **A reference implementation exists** for B and C: [`arms/v17_j5k6.py`](arms/v17_j5k6.py), built from v17's
  own bytes (788,326 bytes, `270f1604…8c96`); and for B, C and D:
  [`arms/v17_j5k6_capl.py`](arms/v17_j5k6_capl.py) (788,526 bytes, `646b572c…beb39`). Both are evaluation arms,
  not submission candidates.
- **Measured on the local matrix** (six cells, four seeds, 568 episodes; section 3): 75.2% of one-item episodes
  against v17's 72.7%, 163 basket goals of 212 against 161, more held-back needs heard (69 against 64 of 128), no
  episode above the ceiling. All 38 of the fork's offline checks that take only an agent file give the same
  result as on v17.
- **Change D was measured where the guard acts** (section 2.3), on 140 baskets of three to six goals: where money
  had ended the reference's loop, 49 goals met of 78 against 27 and 4 declines against 9; where it had not, 357
  against 358 of 496. Raising the one constant instead gains nothing and costs 19% more: the heavy plan of a
  three- or four-item task takes the whole difference.
- **Why now.** v17 passed 25 runs of 180 in race 53 and its source 34
  ([`out/race53_check.out`](out/race53_check.out)); by the race index it was not carried (the study named in
  section 5, its section 3). The readout registered before the race
  ([pre-registration](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md)) says that at
  this level the bundled build of phase 1 becomes the next submission as soon as it passes its judge.
- **What v18 is not.** Changes B and C do not answer what cost v17 race 53: 66 declines against the source's
  48, many with steps unused (section 5). Change D is aimed at one part of that, by inference from the bodies and
  the code; the replica's tasks are too short to show what it is worth in a race. The local matrix did not predict
  race 53, so the figures above show that the changes do what they are for and do no harm here. They do not say
  what v18 will score.

**Four things changed since [the phase 1 plan](phase1-plan.md) was written. The first three are my corrections
or revisions, made on December 14 while preparing this briefing; the fourth follows the user's decision.**

1. **The cart judgment is the fifth design, not the fourth.** The plan said v17's code kept the cheaper listing
   out of the judge's view. It did not: the judge saw the listing in every check and passed over it, because the
   short record gave a title that says "Blouse" and no category (section 2.1). One of the fork's own offline cases
   (`forks/fork_2/checks/picks.py`) exposed the fault in my fourth design.
2. **Seven functions of class P do not return to the source in v18.** Class P is the plan's name for the fork's
   record-reading functions, class E for its end-path rules, the cart check among them. The plan's rule returns
   the seven. Measured beside each other, the two compositions are level on the matrix, the return changes eight
   of the fork's own offline cases and one basket goal, and it reaches the decline path, which the matrix cannot
   judge (section 4).
3. **The plan's prediction for race 53 was wrong** by about nine runs (it said: within a few runs of the source
   on one-item tasks, ahead on several-item tasks).
4. **The ceiling changes** (section 2.3). The plan said the ceiling needed no decision for the tasks of its
   matrix. That stays true of the matrix: 551 of 568 episodes never reach a gate the change moves.

## 2. What to build

Start from v17's bytes. The reference holds the result; [`scripts/compare_build.py`](scripts/compare_build.py)
compares a candidate with it function by function, docstrings aside:

```
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/compare_build.py forks/fork_2/agent.py
```

On v17 it lists exactly the six functions, `_spelt_alike` and `PLAN`
([`out/compare_v17_reference.out`](out/compare_v17_reference.out)). On a finished build it should end with "the
candidate holds the same code as the reference", unless the builder changes a point of 2.1 or 2.2 on purpose.
The default reference holds changes B and C. With change D the reference is `arms/v17_j5k6_capl.py`, given as a
second argument (section 2.3).

### 2.1 Change B: the cart judgment

**The assumption that does not hold.** "A short record of title, price and the needed properties tells the judge
enough about a cheaper listing." The store's category decides what kind of product a listing is, and the short
record leaves it out.

**The evidence** ([`out/check_views.out`](out/check_views.out), from the recorded check prompts; two
cheapest-rule tasks, four cells, four seeds):

| Arm | Checks that list other listings | The accepted listing is among them | Its record carries the category | The reply names it as better | Episodes passed of 32 |
|---|---|---|---|---|---|
| v17 | 16 | 16 | 0 | 0 | 16 |
| The source at its own spend limits (full records) | 43 | 13 | 13 | 13 | 27 |
| The reference for v18 | 14 | 14 | 14 | 14 | 29 |

v17's record read "Textured Sheer Lined Flutter Sleeve Blouse | price 2290 | colour: light brown", and the judge
kept the dearer cardigan. With "aisle_name: Women's Sweaters and Cardigans" added, the same judge answers "a
cheaper listing fits the request … it is in the Women's Sweaters and Cardigans aisle".

**The change**, as in [`arms/build_j.py`](arms/build_j.py), variant `ej5`:

1. **`short_record`**: after the price, add the listing's category field as the store names it
   (`category_key()` and the record's value for it). Nothing else in the record changes.
2. **`check_cart`, a named cart is kept**: a cart of one line that is the first listing the last heavy review
   named as better is not reviewed again, as long as no requirement has changed since. Under the ceiling the
   second review falls to the light model and turns the verdict round: in the source under the ceiling the heavy
   review named the accepted listing 10 times, the run took it 8 times, and 1 episode passed
   ([`out/review_follow.out`](out/review_follow.out)).
3. **`check_cart`, a review stands once**: a cart the heavy review found not right, naming a better listing, is
   refused once more when it comes back unchanged. After that it goes through as before.
4. **`verdict_listings` is not touched.** The fork's own list, with its rulings and its rule on silence, stays.

**Measured.**
- Three cheapest-rule tasks, four cells, eight seeds, 96 episodes an arm
  ([`out/j_triage_e5.out`](out/j_triage_e5.out)): 80 passed against 62 without the change (24 wins, 6 losses,
  z = +3.29). By task: 31 and 23 of 32 against 19 and 16; the third task, which asks for sleeves "not short", 26
  against 27. No episode above the ceiling; 42 carts kept without a second review.
- My fourth design, which widened the list, passed 74 and lost that third task (21 of 32).

**What the prototype leaves to the build.**
- It tells a heavy review from a light one by the call's cost (at least $0.004). Read it from the call's model.
- It keeps its state in attributes made on first use (`review_named`, `review_stands`). Put them where the
  check's state lives.
- "A named cart is kept" is measured for one-line carts only. Applying it line by line to baskets is a change of
  its own and has not been run.
- The label is the field `category_key()` returns. In the reference's runs 191 of 192 short records shown to
  the judge carried it, and it was the category field every time (`aisle_name`, `group_name`,
  `product_department`). The fork's own `category_key` stays in v18 (section 4).

### 2.2 Change C: the planner rule in its final form

**The assumptions that do not hold.**
- "An unwritten preference may be on a property that no listed key names." All 331 held-back names known from
  races 49 to 52 are on a key of the item's listings; a question led by a name the model wrote itself revealed
  nothing in 121 questions of the control and 103 of v17.
- "A key's spelling is the property's name." The shopper answers to the proper name.
- "A prompt that ends with 'ONE JSON object and nothing else' gets one." The plan call uses no reasoning tokens,
  so the model works in its reply: v17's plan replies carry prose before the JSON 17% of the time (83 of 480).

**The change**, as in [`arms/build_k.py`](arms/build_k.py), variant `k6` (its `EDITS`, `REPAIRS` and `SLOT`
lists are the exact replacements; they apply to v17's text unchanged):

1. **`PLAN`**: five sentences change.
   - The planner chooses among the listed keys of the item and names nothing else.
   - A hint chooses the listed key it points at, and gives no pick when none fits.
   - The label is the key's name with an evident misspelling put right.
   - The reply instruction: "Work this out without writing it down: your whole reply is ONE JSON object, with no
     word before or after it".
   - The reply has a field `spelt`, written before the picks: every listed key with an evident misspelling, with
     its name put right, whether picked or not.
2. **`lanes_in_order`**:
   - a pick that names no key read for the item is left out of the question order (trace `plan_unlisted`);
   - a pick or a `spelt` entry that is another spelling of a key read (`_spelt_alike`) stands for that key, and
     the question says the name the model gave (trace `respelt`);
   - when the item owns no category label, the keys a name may stand for are every key read, for a one-item
     request.
3. **`question`, `ask_text`, `told_about`** say and test a key by the name given; a message never says one name
   twice.
4. **`_spelt_alike`**: the same letters once spaces are dropped, or two neighbouring letters swapped, or one
   letter added or left out. A changed letter does not count ("frame height" and "frame weight" stay apart).

**Measured** ([phase 2 study](phase2-verification.md), sections 6.3, 6.4 and 6.6).

| | v17 | v17 with change C |
|---|---|---|
| Questions led by a name no key read carries (clean cells, one seed) | 24 of 360 | 0 |
| Plan replies with words before the JSON (one seed) | 24 of 120 | 0 |
| Cost of the plan call | $0.0063 | $0.0058 |
| Misspelt keys, 98 episodes: held-back needs heard of 112 | 28 | 71 |
| Misspelt keys: episodes passed of 98 | 29 | 58 (34 by the new form only, 5 by v17 only; z = +4.64) |
| Keys of 360 race tasks: keys in the shopper's own words that the `spelt` field would rename (measured with the control's prompt, which carries the same reply instruction) | | 0 of 316 |

- Without its written working the model names a property no listing carries now and then (5 episodes of 480 on
  the control base). The check in `lanes_in_order` leaves it out, which is what it is for.
- On the control base, over six runs, the rule is worth about two points of one-item passes and 4 to 17 more
  needs heard of 128. One run cannot show two points (phase 2 study, section 6.5).

### 2.3 Change D: the spend ceiling, raised for the light model only

**The decision** (section 8). The user allows a ceiling up to what the validator's evaluation permits. With rule 3
of "Run cost and key refusals" kept (one ceiling an episode that holds for any task mix), that is the rule's own
formula with the whole cap in place of 80% of it: **$0.0489 an episode in place of $0.0377**. A run in which every
episode spends its ceiling then costs the cap itself: $5.00 of $5 over 90 tasks, $1.67 of $2 over 30, with the
validator's share taken at $0.0067 a task.

**The cap is enforced.** In race 53 the validator stopped XING v2 for budget on both of its validators, after 74
and after 81 of 90 tasks; the 25 runs behind them scored nothing (`end_reason: budget_exhausted` in the bodies).
A ceiling that leans on the run's average passes or fails with the task mix. This one does not.

**Two forms were measured, and the second is the one to build.**

| Form | What changes | Measured |
|---|---|---|
| The one constant: `CAP_SHARE = 1.0` ([`arms/v17_j5k6_cap10.py`](arms/v17_j5k6_cap10.py)) | every gate of the guard moves to $0.0489 | no gain over 612 pairs (60 goals to 53), 19% dearer |
| **The ceiling for the light model only** ([`arms/v17_j5k6_capl.py`](arms/v17_j5k6_capl.py)) | the loop and the other light calls get $0.0489; every gate of a heavy call keeps $0.0377 | where the reference's loop was refused for want of money, 49 goals met of 78 against 27; where it was not, 357 against 358 of 496 |

#### What to build

One constant changed, two added, and one line in each of six functions. [`arms/build_cap.py`](arms/build_cap.py)
makes the reference from the reference of 2.1 and 2.2 and checks that nothing else differs (788,526 bytes,
`646b572c…beb39`).

```python
CAP_SHARE = 1.0
HEAVY_SHARE = 0.8
SPEND_CEILING = min((CAP_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))      # $0.0489
HEAVY_CEILING = min((HEAVY_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))    # $0.0377
```

| Function | Change |
|---|---|
| `_Limits.set_times` | adds `self.heavy_hard = HEAVY_CEILING` beside `spend_hard` |
| `Runtime.heavy_plan_fits`, `Runtime.judges`, `Chains.trail_models`, `Ending.dear_review` | compare with `heavy_hard` where they compared with `spend_hard` |
| `Runtime.fits` | `self.limits.spend_hard if model == LIGHT else self.limits.heavy_hard` |

- **Every decision about a heavy call is the one v17 makes**: which model plans, which model judges the cart, the
  review of a dear line, the trail, and the last check before any call that is not the light model's.
- **What moves is the light model's room**: a light call is refused at $0.0489 where it was at $0.0377, and past
  its base count the loop goes on to $0.0342 where it stopped at $0.0264.
- **An episode that stays under $0.0264 and has no light call refused runs exactly as before.** On the six cells
  that is 551 of the reference's 568 episodes, so the matrix of section 3 was not run again for this change; the
  builder's exit judge runs it on the frozen bytes.
- **Against v17 the build now differs in** twelve functions, `_spelt_alike`, `PLAN` and three constants:

```
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/compare_build.py forks/fork_2/agent.py \
    notes/fork2-phase1-phase2-wesley-2026-12-13/arms/v17_j5k6_capl.py
```

#### The one constant gains nothing, and why

[`out/matrix_cap10.out`](out/matrix_cap10.out), [`out/ceiling_cap10.out`](out/ceiling_cap10.out) (from
[`scripts/ceiling_report.py`](scripts/ceiling_report.py)). The reference of 2.1 and 2.2 at $0.0377 against the
same file with `CAP_SHARE = 1.0`; four seeds; the six cells and baskets of four and five goals; 612 episodes an
arm, all whole.

| Tasks | Episodes | Planned by the heavy model | Cost an episode | Goals met | Pairs: raised only, reference only |
|---|---|---|---|---|---|
| One item (four cells) | 480 | 480, then 480 | $0.0136, then $0.0148 | 361, then 367 | 36, 30 |
| Two goals | 52 | 52, then 52 | $0.0180, then $0.0227 | 79, then 78 of 104 | 4, 5 |
| Three goals | 36 | 0, then 36 | $0.0147, then $0.0265 | 84, then 81 of 108 | 6, 9 |
| Four goals | 24 | 0, then 22 | $0.0160, then $0.0314 | 63, then 62 of 96 | 4, 5 |
| Five goals | 20 | 0, then 0 | $0.0185, then $0.0227 | 64, then 70 of 100 | 10, 4 |
| All | 612 | | $8.75, then $10.43 in all | 651, then 658 of 888 | 60, 53 (z = +0.66) |

- **On a task of three or four items the heavy plan takes the whole difference.** The plan is the first heavy
  call. It goes to the heavy model only if `cost so far + guessed cost + STEP_ROOM × steps left` stays under the
  ceiling. At $0.0377 that holds up to two goals; from three goals on the light model plans (36 of 36, 24 of 24,
  20 of 20 episodes). At $0.0489 the rule lets the heavy model plan tasks of three and four goals, and that plan
  costs $0.0120 and $0.0135 where the light one cost $0.0018 and $0.0022. The ceiling rose by $0.0112.
- **The heavy plan does not earn it.** Baskets of three and four goals, 60 a side: 143 goals with it, 147 without;
  whole baskets 21 against 27; held-back needs heard 3 against 5 of 60.
- **On one-item tasks the money goes to the two tasks where declining is right.** They decline 32 times of 32 in
  both arms and cost $0.034 an episode in place of $0.020: $0.47 of the $0.56 that the 480 episodes cost more.
- **Where the plan stayed light, the raise did help**: baskets of five goals, 70 goals against 64, one decline
  against three. That is the part the second form keeps.

#### Where money ends an episode today

A call is sent only if `cost + guess` stays under the ceiling. The guess for the loop's call on a basket is $0.005
to $0.010, five to eight times what the call costs ($0.0006 to $0.0014), because it prices the whole prompt at the
uncached rate. So the loop is refused between $0.030 and $0.035. If the cart is still short then, `finish`
declines the whole task (`short_cart_refused`, `forced_refuse` in the trace).

- **On the replica it is rare on the six cells and common on long baskets**: the reference had a light call
  refused in 4 of 568 episodes on the six cells, and in 17 of 140 on baskets of three to six goals (2 of 36, 3 of
  48, 8 of 40, 4 of 16).
- **In race 53 the same picture is common** ([`out/race53_by_size.out`](out/race53_by_size.out), from
  [`scripts/race_by_size.py`](scripts/race_by_size.py)). The bodies carry no cost, so this is read from step
  counts and carts:

| Race 53: the 58 tasks of three items and more (116 runs an agent) | v17 | `sasu_v8` | XING v2 |
|---|---|---|---|
| Passed | 7 | 12 | 18 |
| Declined | 52 | 37 | 25 |
| Declined with under 70% of the task's step limit used | **27** | 2 | 10 |
| of those, with a whole cart (v17: 20 with a short cart, 7 with an empty one or none read) | 0 | 0 | 0 |

  - **The limits that differ are the money.** `_Limits.set_times` of the source and of v17 differ in five lines:
    the two spend limits ($0.055 and $0.078 in the source), `light_room`, and the two counts of calls v17 adds
    for each further item. Every time limit is the same, and the source has fewer loop calls (42 for any task).
  - **What it cost.** v17 declined early on 18 of the 58 tasks. On those 18 it passed 0 runs of 36, its source 5,
    XING v2 5, all twenty agents 61 of 720; no agent passed 12 of them. On the other 40 tasks v17 and its source
    are level, 7 runs of 80 each.
  - **It is an inference.** A task's step limit is taken as the largest step count any of the 40 runs reached on
    it. That v17's early stops are the guard's is concluded from the limits and from the replica's traces; no race
    body says so. The other study reads race 53 the same way (its section 6.3).
- **Race 53 by size**: one item 23% of the tasks, two 12%, three 40%, four 21%, five 3%. v17 against its source:
  11 and 14 runs passed on one item, 7 and 8 on two, 6 and 7 on three, 1 and 5 on four, none on five. By the plan
  rule above and the replica's prompt sizes, v17 planned 43 of the 90 tasks with the heavy model; the one constant
  would have made it 86.

#### What the second form measures

[`out/ceiling_capl.out`](out/ceiling_capl.out). The reference at $0.0377 against the light-only form on the cells
where the guard acts: baskets of three goals (seeds 0 to 3), four and five goals (seeds 0 to 7) and six goals
(seeds 0 to 3). 140 pairs on cell, seed and basket, 596 goals; every episode whole.

| Baskets | Pairs | Goals met | Declined | Episodes with a light call refused | Cost an episode | Pairs: light-only only, reference only |
|---|---|---|---|---|---|---|
| Three goals | 36 | 84, then 79 of 108 | 1, then 1 | 2, then 0 | $0.0147, then $0.0155 | 4, 9 |
| Four goals | 48 | 137, then 130 of 192 | 2, then 4 | 3, then 0 | $0.0159, then $0.0172 | 10, 17 |
| Five goals | 40 | 137, then 142 of 200 | 4, then 2 | 8, then 1 | $0.0193, then $0.0201 | 14, 9 |
| Six goals | 16 | 46, then 59 of 96 | 4, then 2 | 4, then 4 | $0.0211, then $0.0239 | 14, 1 |
| All | 140 | 404, then 410 of 596 | 11, then 9 | 17, then 5 | $2.40, then $2.57 in all (7% more) | 42, 36 (z = +0.68) |

The total hides two things that part 5 of the report sets apart.

| The 140 pairs, by what happened in them | Pairs | The reference met | The light-only form met | Declined |
|---|---|---|---|---|
| The reference's loop was refused for want of money (in 4 of them the other's too, at $0.040) | 16 | 27 of 78 | **49 of 78** | 9, then 4 |
| Only the light-only form's loop was refused | 1 | 4 of 6 | 4 of 6 | none |
| Neither's | 119 | 358 of 496 | 357 of 496 | 2, then 1 |
| The two arms read the request's money differently in their first call | 4 | 15 of 16 | 0 of 16 | 0, then 4 |

- **Where money ended the reference's loop, the form meets 22 goals more of 78 and declines 4 baskets in place of
  9.** Where it did not, the two arms are level, as they must be: they run the same code there.
- **The four pairs of the last row are not the ceiling's doing.** On one four-goal basket the request's first
  budget sentence stands before the item it belongs to. The light model's first reading of that request gives the
  amount to the whole order in a quarter of calls: 5 of the 20 runs that held the basket, and 10 of 40 when the
  recorded request was sent again ([`out/brief_replay.out`](out/brief_replay.out)). All five were runs of the
  light-only arm, none of the other two arms' twelve; at one in four, five or more in eight runs comes about 3
  times in 100. The request, the prompt and the call's parameters are byte for byte the same in every arm, and
  the call is the episode's first, before any spend gate. The four that kept the reading declined the basket.
  Without them the pairs stand at 42 to 21 (z = +2.65). That reading is a fault of its own (section 6).
- **Heavy calls are where they were**: the light model planned every basket in both arms, and no heavy call was
  paid with more than $0.0228 spent after it (the heavy line is $0.0377).
- **The lines hold**: dearest episode $0.0410; 9 of 140 above $0.0377; none above $0.0489.
- **Conditioning on the reference's refusal flatters the form a little**: an episode picked for a bad end does
  better on a second run in any arm. The level row of 119 pairs and the count of refusals (17, then 5) do not
  depend on that.

**What this does not show.**

- **The gain in a race.** The replica's loops are short, seven loop calls an episode on these baskets, and the
  guard ends them in 12% of the reference's episodes. Race 53 suggests more, by inference. A race is the
  measurement: of v17's 52 declines on tasks of three items and more, 27 came with under 70% of the step limit
  used.
- **Time is the next limit.** With money left, long episodes run to the agent's wind-down at 175 seconds: 11 of
  140 passed it (reference 1), the longest took 193 seconds of the 300 the agent allows a task. In a race the
  store's calls are slower than the replica's.
- **Baskets of three and four goals show no gain** (14 to 11 without the four pairs): on the replica the loop is
  rarely refused there (5 of 84 episodes).

**The fork's own offline checks** ([`out/fork_checks_capl.out`](out/fork_checks_capl.out)): 36 of 38 give the same
output as on the reference. `caps.py` passes 5 of 5 with its two thresholds moved. `ceiling.py` passes 5 of 7: the
two cases that fail state the light model's line as $0.0377 ("the hard ceiling is the rule-3 ceiling; the soft
limit sits below it", "a first light call that would cross the ceiling is not sent") and need restating.
`plan_room.py` and the heavy-review case of `ceiling.py` are unchanged; with the one constant alone they fail
([`out/fork_checks_cap10.out`](out/fork_checks_cap10.out)).

**AGENTS.md.** Rules 1 and 3 of "Run cost and key refusals" state 80% of the cap and $0.0377. They are the
builder's to reword after the user's decision; this session does not edit that file.

## 3. What the reference measures

[`out/matrix_v18ref.out`](out/matrix_v18ref.out). Six cells of the replica (four one-item cells of 30 tasks, baskets
of two and of three goals), four shopper seeds, 568 episodes an arm, paired on cell, seed and task or goal.

| Arm | One-item cells | Basket goals of 212 | Baskets complete of 88 | Needs heard of 128 | Largest episode |
|---|---|---|---|---|---|
| The source under the team's ceiling | 67.7% | 121 | 28 | 59 | $0.0349 |
| The source at its own spend limits | 73.8% | 127 | 31 | 66 | $0.0756 |
| v17 | 72.7% | 161 | 49 | 64 | $0.0345 |
| **The reference for v18** (`v17_j5k6.py`) | **75.2%** | **163** | **49** | **69** | $0.0348 |
| The same with seven functions of class P returned (`arm_v18_ref.py`; section 4) | 77.7% | 158 | 47 | 76 | $0.0332 |

| The reference for v18, paired | One-item cells | Basket goals |
|---|---|---|
| against v17 | 48 wins, 36 losses; z = +1.31. By cell: A +6, B +9, C 0, D −3 | 13, 11 |
| against the source at its own limits | 39, 32 | 44, 8; z = +4.99 |
| against the source under the ceiling | 69, 33; z = +3.56 | 51, 9; z = +5.42 |

- **Change D is not in these runs.** On these cells 551 of the reference's 568 episodes never reach a gate that
  D moves, and the build's exit judge covers the rest (section 2.3).
- **The gain over v17 on one-item cells is 12 passes of 480.** Two runs of one and the same arm differ by 14 to
  19 passes (phase 2 study, section 6.5), so the total alone is not a finding. What carries change B is the
  triage of section 2.1, and what carries change C is the table of section 2.2.
- **No harm shows**: no cell below v17 beyond chance, baskets level, no episode above the ceiling, no error,
  hang or soft crash in 568 episodes. On the two tasks of section 2.1 the reference passes 29 episodes of 32,
  v17 16.
- **The fork's own offline checks** ([`out/fork_checks_v17_j5k6.out`](out/fork_checks_v17_j5k6.out), from
  [`scripts/fork_checks.py`](scripts/fork_checks.py), which runs them read-only): 37 of 38 give the same output
  as on v17. The other, `picks.py`, passes 8 of 8 on both and differs in the record it prints. Ten checks were
  not run, because they write files or need run records; `hidden_needs.py`, `value_match.py` and
  `lead_allocation.py` read the plan or `told_about` and are the ones to look at.

## 4. Left out on purpose: the return of seven functions of class P

The phase 1 plan's rule returns `CatalogRows.category_key`, `better_key`, `SearchRank.near_gap`, `near_hold`,
`CartFit.missing_items`, `states_needs` and `states_value` to the source's text, because class P as a whole showed
no gain (z = −0.58). I built that composition too ([`arms/arm_v18_ref.py`](arms/arm_v18_ref.py)) and ran it beside
the reference.

| The seven returned, against the seven kept | |
|---|---|
| One-item cells | 38 wins, 26 losses; z = +1.50 (cell B: 17, 9) |
| Basket goals | 7 wins, 12 losses (three-goal baskets: 1, 9) |
| Every cell and basket goal | 45, 38; z = +0.77 |

**The matrix does not separate them. Three things speak against the return in this build.**

1. **Class E reads the proof that changes.** `states_needs` decides whether a cart line counts as proven, and the
   fork's cart check lists alternatives for a line no record proves. With the source's proof that list is in 25%
   to 31% of one-item checks, with the fork's in 15% ([`out/unproven_lines.out`](out/unproven_lines.out)). One
   basket goal follows it: the jam goal passes 7 times of 16 with the seven returned and 15 of 16 with them kept.
2. **Eight of the fork's own offline cases change**
   ([`out/fork_checks_v18ref.out`](out/fork_checks_v18ref.out)):
   - `evidence.py`, 9 of 13 to 5: with one shelf and one brand in view the source takes the brand field for the
     category; "formal, not casual", "100% cotton, nothing blended" and an excluded list are no longer proven;
   - `reading.py`, 8 of 9 to 5: three capability ranges are no longer proven;
   - `finish_rule.py`, 4 of 6 to 3: an older hold holds a "single" line again.
3. **The seven feed the decline path, and that is where race 53 was lost.** The source's fills at a decline run
   on `states_needs`. No cell of the matrix reaches a decline fill. In the fork's cases the source's proof proves
   less than the fork's; what that does to fills and declines in race worlds is not measured.

**What would settle it:** the builder's decline replay on race bodies
(`forks/fork_2/analysis/v17-build/decline_replay.py`), run on both compositions. If the return is not worse there,
it can go into a later version as a change of its own. Its build notes: the seven take the source's text;
`_shelf_named` and its two constants go; the source's `CartFit.unheld_kinds` comes back; the three other source
helpers my arm carries (`CartLines.cheaper_read`, `others`, `showing_order`) are called by nothing and stay out.

## 5. Race 53: what v18 answers and what it does not

[`out/race53_check.out`](out/race53_check.out) re-reads the public bodies. The full reading is section 6.3 of
[the study of XING v2](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), written by another session of the same
user and not committed when this briefing was written.

| Race 53, 180 runs | v17 (`train`) | `sasu_v8` | XING v2 |
|---|---|---|---|
| Passed | 25 | 34 | 42 |
| Declined | 66 | 48 | 27 |
| Failed as "request not met" | 69 | 51 | 32 |
| Failed as a process miss | 76 | 85 | 70 |
| Median steps of a run that declined | 61 | 83 | 70 |
| Passed by world | 14, 0, 11 | 20, 0, 14 | 21, 3, 18 |

- **v17 declines more than its source and earlier in the run.** The other study's reading (INFERRED there): under
  the ceiling of $0.0377 the guard refuses the loop's next call on long tasks, the loop waits and leaves. Section
  2.3 adds to it: the early declines are on tasks of three items and more (27 of v17's 52 declines there came with
  under 70% of the step limit used, 2 of its source's 37), always with the cart short or empty, and the two
  agents' limits differ in money only.
- **The six cells cannot show this.** Their tasks are short: v17's median one-item episode takes 13 steps and
  costs $0.0127, and the guard refused a light-model call in 2 of its 568 episodes. Baskets of five and six goals
  do show it: 12 of the reference's 56 episodes there.
- **Change D answers that part**, by giving the loop the room the user's decision allows. On the 18 tasks where
  v17 declined early its source passed 5 runs of 36 and v17 none. That is the most the change can be worth on
  race 53's tasks, and $0.0489 is not the source's $0.078.
- **The rest stays open.** v17 is also 3 runs behind its source on one-item tasks and 1 on two-item tasks, and
  like its source it passes nothing in one of the three worlds. Tasks of three items and more are 64% of race 53;
  the twenty agents together passed 11% of their runs on three items and 6% on four.

## 6. Not in v18, with the reason

| Candidate | State | Where |
|---|---|---|
| A name left behind an answered one stays open (H5) | cause in the code and in the bodies; about 0.3 runs a race; not run. One condition in `Interview.settle` ([`arms/control_h5.py`](arms/control_h5.py)) | phase 2 study, 3.7 |
| One property a message at a budget of two (H1) | gains where the shopper refuses lists, loses where it does not; needs the user's decision | phase 2 study, 6.1 |
| A wide last question (H3) | small, inside the noise | phase 2 study, 6.1 |
| Asking again after "I did not follow" (H2) | not supported | phase 2 study, 6.1 |
| A requirement no record states does not veto a cart (D1); the category decides the kind in code (K1) | causes seen on single tasks; no prototype. Change B gives the judge the category; it is not K1 | phase 2 study, 2.2 and 4 |
| Lower guard estimates | no gain, and two episodes above the ceiling | phase 1 plan, 4.5 |
| The one constant `CAP_SHARE = 1.0`, with every gate moving | measured: no gain, 19% dearer | section 2.3 |
| The plan on the heavy model for tasks of three items and more | measured with it on baskets of three and four goals: 143 goals of 204 against 147, whole baskets 21 against 27 | section 2.3 |
| A first reading that gives one item's budget to the whole order, kept when the second reading repeats it | seen on one four-goal basket: a quarter of 60 readings of the same request; the recheck repeated it in 4 of 5, and each of the 4 declined the basket. Where in the code: `checked_brief` keeps the first reading when `budget_fields` refuses the second. No fix built, and the race's requests are not public | section 2.3; [`out/brief_replay.out`](out/brief_replay.out) |
| The three value-matching functions of class P where facts are respelt (cell B: 11 wins, 20 losses) | cause not found | phase 1 plan, 4.6.3 |

## 7. Gates and the judge

**The builder's own gates come first**: size below 900,000 bytes; the submitted source explains nothing (the
`PLAN` wording is instruction, and the four new trace kinds are `named_cart_kept`, `review_stands`, `plan_unlisted`
and `respelt`); the offline checks; the ceiling; the smoke on the bytes to freeze.

**The exit judge of the phase 1 plan** (its section 6, WP5), on the frozen bytes:

- the candidate on the six cells at four seeds, paired against v17, the source under the ceiling and the source
  at its own limits; the runs of those three, of the reference and of the composition of section 4 are in `e10/`
  (links) and need not be run again;
- **passes when**: not below v17 or the control at z ≤ −2 in any cell; not below the source at its own limits
  over the one-item cells; no soft crash; no episode above the ceiling. With change D the ceiling is $0.0489, and
  no heavy call may be paid with more than $0.0377 spent after it
  ([`scripts/ceiling_report.py`](scripts/ceiling_report.py), part 6);
- **and when it agrees with the reference**: a build that holds the same code should land within 18 one-item
  passes of 361 and near 163 basket goals. A larger gap means the build differs from the reference somewhere.

```
# from the repository root, after the candidate is committed (the runner stages it from a commit by SHA-256)
N=notes/fork2-phase1-phase2-wesley-2026-12-13; R=/work/_tensor/oro/local-runs/<a new folder>
B=$(git rev-parse HEAD); ARM=v18:forks/fork_2/agent_v18.py:<sha256 of the file>
for s in 0 1 2 3; do for c in A B C D K2 K3; do echo "$R $B $ARM $c $s 1.5"; done; done > $R/jobs.txt
python3 -I -B $N/scripts/key_headroom.py 11          # the key's limit and the account's credit, numbers only
xargs -P 24 -L 1 bash $N/scripts/run_cell.sh < $R/jobs.txt > $R/wave.log 2>&1
# link the reference runs beside the new ones (as e10/ does), then:
python3 -I -B $N/scripts/matrix_report.py $R v17 v18b v18
```

- **For change D** add `K4 K5` to the cells (and seeds 4 to 7 for them): `e15/` holds links to the basket runs
  of the reference and of the light-only form, and `ceiling_report.py v18b v18 e15 $R` sets a build beside the
  reference. About $2 more.
- **Cost and time**: about $8 and 20 minutes for one arm. `run_cell.sh` names Wesley's key file; either change the
  path in a copy, or this session runs the judge on the frozen bytes.
- **Read only whole episodes**: no call with status 402 or 403, some spend
  ([`scripts/paired_valid.py`](scripts/paired_valid.py)).
- **What the replica does not judge**: on its one task with two held-back needs it passes episodes that heard
  one of the two (57%); in the races no such run passed (phase 2 study, 3.7).

## 8. Decisions of the user (December 14, about 06:05 UTC)

The first version of this briefing left three things to the user. The user answered them, in these words
(translated):

1. **Race 54.** "Whether to submit for race 54 will be decided later." The build goes on; submission waits for
   the user. (The other study gives 19:00 UTC on December 14 as the close of race 54's qualifying.)
2. **Class P.** "Class P stays as v18 treats it and is not returned." Section 4 stands as written: the seven
   functions stay as v17 has them.
3. **The ceiling.** "The ceiling: if it is a limit that the validator's actual evaluation permits, it is allowed."
   - **How I read it:** the team's own margin of 80% of the run cap (AGENTS.md, "Run cost and key refusals",
     rule 1) no longer binds a fork build; the bound is the validator's own cap, $5 a race run of 90 tasks and $2
     a qualifying run of 30, with the validator's share counted. For a guard that holds for any task mix (rule 3
     of the same section, which the user did not change) that is $0.0489 an episode in place of $0.0377. In v17's
     source it is one constant: `CAP_SHARE = 0.8` becomes `1.0`, and `SPEND_CEILING` and both spend limits follow
     ($0.0342 soft, $0.0489 hard).
   - **A wider reading exists and was not taken**: a ceiling above $0.0489 that counts on the run's average
     staying under the cap. The validator would permit such a run only for some task mixes, and the user did not
     lift rule 3. If the user means it, that is a further decision.
   - **Measured, and written as section 2.3** (06:25 to 07:10 UTC). The one constant alone gains nothing. The
     form to build raises the line for the light model and leaves every heavy call where it is.
   - **AGENTS.md is the builder's file.** Rules 1 and 3 of that section still state 80% and $0.0377; the wording
     that records this decision is Kevin's to write.

## 9. What this briefing cost

Four waves, 1,800 episodes, $26.34: the two compositions and one superseded composition on the matrix ($8.00,
$8.05, $8.21) and the triage of the fifth design ($2.08). Every model call was answered. The account's credit
stood at $58 afterwards.

For section 2.3, two more waves and one replay, 856 episodes, $14.93: the one constant on the six cells and the
reference on baskets of four and five goals ($11.18, `e12/`); the light-only form and the reference on longer
baskets ($3.69, `e14/`); 40 replays of one request ($0.06, `b1/`). Every model call was answered. The account,
which the other session also draws on, stood at $34 at 07:05 UTC.
