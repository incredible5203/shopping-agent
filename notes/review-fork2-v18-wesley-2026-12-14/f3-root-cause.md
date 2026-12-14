# Finding F3 of the v18 review: the root cause

**Written.** December 14, 2026, 15:32 to 16:00 UTC, by Wesley's Claude session, on the user's instruction ("Analyse
the root cause of defect F3. v18 has been submitted and passed qualifying; these analyses are for the next
update."). No paid call was made; every figure comes from recorded runs, the fork's sources, records and history,
and the public bodies of race 53.

**For.** The user; Kevin's builder session, for the next fork_2 build.

**What F3 is** ([the v18 review](review_KevinClaude.md), finding F3). When the spend guard refuses the loop's call,
the pass by code that was written for that moment seldom runs. The builder's assessment set it beside the idle
wait it had noted in its assessment of the briefing, as one subject: what the agent does when money ends the loop.

Statements are marked **MEASURED** or **INFERRED**. Scripts are in [`scripts/`](scripts/), outputs in
[`out/`](out/).

## In brief

1. **The episode has no state for "the loop's call no longer fits".** The guard's refusal comes back to the loop
   as the same empty answer a provider failure gives, and the loop treats it as one: it sends the same call
   again, and from the third miss on it sleeps ten seconds a pass until the outage timer at 150 seconds. The one
   routine written for a starved episode, the pass by code, has a test of its own, "less than $0.004 of the line
   is left", which the refusal no longer implies.
2. **Three changes were never brought together.**
   - **December 10, 09:30 UTC (`e3965bbb6`)**: the check before each call enters `think`. A refusal is a new cause
     of an empty answer; the loop, which is the source's, stayed as it was.
   - **December 10, 10:28 UTC (`4639c1a3b`, package P-N, N4)**: the pass by code, for "the model budget is spent
     with steps left". Its gate is the fixed room of a light call, $0.004. The estimate of that day refused the
     loop's call with less than that left, so the gate fired when the loop starved.
   - **December 11, 06:19 UTC (`1aaac159a`, v3, package P-cost)**: after an overshoot on a heavy call the estimate
     of every call became (characters × the highest input rate seen + the highest output seen) × 1.25. The loop's
     prompt is read from the cache for 96% of its length, so for that call the estimate is six times the cost.
     The gate kept the old constant.
3. **Measured on 6,056 recorded episodes of eleven arms**: the guard refused the loop's call in 50. On baskets it
   was refused with $0.0068 of the line unspent (median), at an estimate of $0.0081, after a last paid call of
   $0.0013. In the 44 episodes of arms that hold the pass by code, it ran in the 6 with under $0.004 left and in
   none of the 38 others. Of the 40 baskets, 20 were declined and 9 met every goal.
4. **What was in reach when those 20 baskets were declined**: 11 held only accepted listings and lacked one line.
   For 9 of the 11 the accepted listing had been shown in a result and never opened. The other 9 baskets held a
   line that is not an accepted listing.
5. **What the pass by code does when it runs is almost unrecorded, and what is recorded shows no yield.** In
   21,992 recorded episodes it ran in 13. It opened 41 listings; none was put in a cart. Of three short baskets
   it ran on, none was completed.
6. **Race 53 shows the same picture as far as bodies can.** v17 declined 19 runs on tasks of three items and more
   that some agent passed, 11 of them early. In those 11 it lacked 27 lines of the nearest passing cart; 26 had
   been opened or shown to it. Races score a task 0 or 1, so the only thing that helps a starved run is to
   complete its cart.
7. **In v18 the moment is rare on the replica** (1 episode of 656, the basket of finding F2), because change D
   moved the line. How often it remains in a race is what the readout registered for change D measures (its D2).
8. **The change that removes the cause** (stated, not built): one state, set where the fact is known, when the
   guard refuses the loop's call. On it the loop ends at once and the completion runs with the steps, seconds
   and money that are left. The fork's check for this must reach the refusal through the loop; today it sets the
   spend to the line and calls the pass directly, so it cannot see the gap.
9. **That change repairs the handling; it does not promise passes** (point 5). What the unspent $0.0068 can buy
   is the larger question, and one part of it is the user's to decide: the loop's estimate (section 7).

## 1. What happens after a refusal (MEASURED)

| Step | What the code does | Where (`agent_v18.py`) |
|---|---|---|
| The call is refused | `fits` finds `cost + estimate` above the line for the light model and for the spare model; `think` returns nothing, as it does when a provider fails | `Runtime.fits`, `Runtime.think` |
| The loop counts a miss | `misses += 1`, and the pass has already been counted as a loop call. Nothing the estimate depends on changes, so the same call is refused again | `Loom.turns` |
| From the third miss on | if the clock is under `outage_by` (150 s) the loop sleeps `brief_gap` (10 s) and tries again; at 150 s it leaves | `Loom.turns` |
| The pass by code | runs only if `cost + light_room > spend_hard`, that is with less than $0.004 left | `Loom.code_pass` |
| The finish | fills a missing line only from listings already read and proven; a whole cart is ordered, a short one declined (`short_cart_refused`, `forced_refuse`). It never orders a short cart | `Ending.finish`, `whole_cart` |

[`scripts/money_stops.py`](scripts/money_stops.py) ([out](out/money_stops.out)): every episode I hold in which the
loop's call was refused, arms at their own lines.

| | One-item episodes | Baskets |
|---|---|---|
| Episodes read | 4,800 | 1,256 |
| With a refused loop call | 10 | 40 |
| The call's estimate at the first refusal (median) | $0.0046 | $0.0081 |
| What the loop's last paid call had cost; share of its prompt read from the cache | $0.0007; 98% | $0.0013; 96% |
| The estimate against that cost (median) | 5.6 times | 6.5 times |
| Room left under the line (median) | $0.0040 | $0.0068 |
| Refused attempts in the episode (median; most) | 11; 13 | 3; 10 |
| Refused before 150 seconds, and the wait that followed (median) | 10 of 10; 80 seconds | 17 of 40; 30 seconds |
| Steps left at the end (median) | 5 | 23 |
| Episodes of arms that hold the pass by code; it ran in | 6; 4 | 38; 2 |
| Ended declined; ordered | 6; 4 | 20; 20 |
| Whole tasks met | 8 of 10 | 9 of 40 |

- **The loop's call is the one that starves.** No episode had another light call refused without it. A refusal
  is recorded without the kind of call; the script tells the loop's by the spare model's refusal that follows.
- **Two of the eleven arms hold no pass by code**: the control and the arm at the source's limits are the
  source's functions with the fork's guard. Their six episodes show the same wait.
- **The estimate, cost and room medians leave out the arm at the source's limits.**
- **The six one-item declines are right**: they are on the two tasks where declining is correct.
- **The wait changes nothing by itself**, as the builder's assessment of the briefing said (its section 3). It
  uses up the seconds a completion needs: an episode refused at 105 seconds reaches its finish at 155, twenty
  seconds before the wind-down. Where the gate did fire after an early refusal (five episodes), the pass began 70
  to 90 seconds after the refusal.

## 2. Why the handler does not fire (MEASURED in the sources and the history)

| From | Estimate of a light call | Gate of the pass by code | Do they agree? |
|---|---|---|---|
| December 10: the guard (`e3965bbb6`), then N4 (`4639c1a3b`); v0 to v2 | the model's average paid cost a character so far × the call's characters × 1.25; $0.004 before the model has been paid | `cost + 0.004 > spend_hard` | yes: the average carries the cache's discount, so the loop's call was refused with $0.001 to $0.003 left |
| December 11: v3 on (P-cost, `1aaac159a`) | (characters × the highest input rate seen + the highest output seen for that kind of call) × 1.25 | unchanged | no: the loop's call is refused with $0.006 to $0.007 left as a rule |

- **The pass ran exactly when under $0.004 was left, in every record.** In the matrix arms: 6 of 6 episodes
  with less than that left, 0 of 38 with more ([out](out/money_stops.out), part 3).
- **The fork's own paid runs show the break at v3**
  ([`scripts/fork_runs_code_pass.py`](scripts/fork_runs_code_pass.py), [out](out/fork_runs_code_pass.out); 83 runs,
  1,516 episodes, 13 with a refused loop call).
  - Runs 17 and 18 (three episodes) were made before the pass existed.
  - From N4 to v2: three episodes, refused with $0.0010 to $0.0018 left, and the pass ran in all three.
  - From v3 on: the six episodes on frozen versions (v3, v4, v7, v8, v14, v17) were refused with $0.0062 to
    $0.0070 left and the pass ran in none. One on a working source had $0.0027 left and it ran.
- **P-cost answered a real overshoot** (run25: a heavy review projected at the average, paid at $0.027, the
  episode at $0.0414). Its estimate has held as a bound: none of the 6,056 episodes read here ended above its
  line ([out](out/money_stops.out), part 6).
- **For the loop the bound is far from the cost.** The loop's prompt is the whole conversation, and 96% of it is
  read from the provider's cache. The rate the estimate uses is the highest seen, which is an uncached call's,
  and it never comes down.
- **The fork's check cannot see the gap.** `checks/finish_rule.py` starves its episode by setting
  `ep.cost = ep.limits.spend_hard` and then calls `code_pass` itself. It tests the pass, not the way to it.
- **The loop's handling of an empty answer is the source's.** The source's `think` has no check of spend; its
  loop stops for money by its own condition (`cost < spend_cap`). An empty answer there means the provider, the
  call count or the clock.

**INFERRED: the invalid assumptions.**

- **(a) The guard's commit**: a refusal can be handed to every caller as an empty answer. That serves a caller
  whose fallback is to decide by code. The loop's fallback is to wait for the provider.
- **(b) N4**: "the model budget is spent" can be told by a fixed room.
- **(c) P-cost, applied to the loop**: the call may cost what its whole prompt costs uncached. That is true as a
  bound, and it is paid for with about a sixth of the line ($0.0068 of $0.0377, $0.0081 of $0.0489).

## 3. What a completion had to work with (MEASURED)

The same script, part 4: the 20 baskets declined after a refusal, against the replica's labels. They had 89 parts
and held 66 lines.

| Parts | |
|---|---|
| With an accepted listing in the cart | 56 |
| With a line that is not an accepted listing | 10 |
| With no line | 23 |

| The 33 parts without an accepted listing in the cart: where that listing was | |
|---|---|
| Shown in a result and not opened | 18 |
| Opened | 14 |
| Never shown | 1 |

- **Seventeen of the 20 baskets lacked one line, three lacked two.**
- **Eleven were one listing from a whole basket**: every line they held was an accepted listing and one line was
  missing. Its accepted listing had been shown and not opened in 9 and opened in 2. Seven of the 11 were refused
  before 150 seconds; 10 are in arms that hold the pass by code.
- **The other nine held a line that is not an accepted listing.** In a race those would fail with the missing
  line filled too.
- **So 11 of 40 starved baskets is the most that filling missing lines could have turned into a pass here.**
- **The value search had already run in 15 of the 20**, and it runs once an episode. Of the pass's three moves
  (read the cart's records, open unread listings of an item with no candidate, run the value search) the third
  was used up in those.
- **A basket was declined with 27 steps left** (median).
- **Had those 20 baskets been ordered as they stood, the replica would count up to 56 goals; a race would count
  none.** Every task scores 0 or 1 (the answer recorded with package P-N), so a short order and a decline are the
  same there. Local comparisons for this subject should count whole baskets.

**What the pass by code has done where it ran**
([`scripts/code_pass_yield.py`](scripts/code_pass_yield.py), [out](out/code_pass_yield.out)): every run folder I
can read, the fork's own runs included.

| | One-item episodes | Baskets |
|---|---|---|
| Episodes read (21,992 in all) in which the pass ran | 8 | 5 |
| It opened a listing (listings) | 4 (24) | 2 (17) |
| A listing it opened was later put in the cart or ordered | 0 | 0 |
| Ended ordered; declined | 2; 6 | 2; 3 |

- **The six one-item declines are on the tasks where declining is correct**, so there was nothing to find.
- **The two ordered baskets were whole before the pass.** The three others were short and stayed unordered: in
  two the pass opened 6 and 11 listings, in the third the value search ran after it.
- **This is thirteen runs, three of them on a short basket.** It does not show that a completion by code cannot
  work. It shows that no record supports a gain from it yet.

## 4. Race 53 (MEASURED, as far as bodies reach)

[`scripts/race_decline_reach.py`](scripts/race_decline_reach.py) ([out](out/race53_decline_reach.out)): runs that
declined a task of three items and more which some agent passed, set against the passing cart nearest to theirs.

| Race 53, tasks of three items and more | v17 | `sasu_v8` | XING v2 |
|---|---|---|---|
| Runs declined; early (under 70% of the step limit) | 52; 27 | 37; 2 | 25; 10 |
| Declined on a task some agent passed; early | 19; 11 | 8; 0 | 6; 4 |
| Lines of the nearest passing cart it held, in those | 18 of 62 | 2 of 25 | 3 of 23 |
| Lines it lacked: opened; shown and not opened; never shown | 19; 20; 5 | 14; 8; 1 | 15; 3; 2 |
| The same for the early ones | 12; 14; 1 | none | 10; 2; 0 |

- **When v17 stopped early on a task that could be passed, 26 of the 27 lines it lacked were in front of it**:
  14 shown and not opened, 12 opened.
- **It was further from a whole cart than on the replica**: it held 10 of 37 lines of the nearest passing cart,
  where the replica's starved baskets held 56 of 89. Other carts than the ones that passed may be right, so 10 is
  a lower bound.
- **INFERRED.** That these stops were the guard's is the conclusion of the briefing's section 2.3, not something
  a body shows. If they were, the run went from the refusal to a decline with 34% to 61% of its steps left.

## 5. v18, and what decides the priority

- **MEASURED.** At v18's lines the loop's call was refused in 6 baskets of 796 episodes: 1 of v18's 656 in the
  exit judge, and 5 of the 140 long baskets of the briefing's run with change D (4 of its 16 baskets of six
  goals).
  - All six came at 174 to 193 seconds, around the agent's own wind-down at 175.
  - None had the pass by code run: they stopped with $0.0079 to $0.0103 left.
  - Three were declined and none met every goal.
  - v18's one is the basket of finding F2: a budget for the whole order was in force.
- **In a race the store's calls are slower and the tasks cost more a step**, so how often v18 still starves
  cannot be said from here. The readout registered before race 54 reads it: the share of v18's runs on tasks of
  three items and more that are declined with under 70% of the step limit used (v17: 23%).
  - **At 17% or more** the starved ending is still common, and this subject comes first in the next build.
  - **At 10% or less** it is a repair to make with F1, without a claim on the score.

## 6. The change that removes the cause (stated, not built)

1. **One state, set where the fact is known.** The guard knows when it refuses the loop's call for money. That
   event, not a constant, says the loop can no longer be paid. `light_room` stops being a second definition.
2. **The loop ends there.** Retrying the same call and waiting for the outage timer belong to a provider that may
   come back. Money does not.
3. **The completion runs on that state**, with every step and second that is left, before the finish decides
   between an order and a decline. It may use whatever still fits: code moves, and model calls whose own estimate
   fits the room. The guard already decides that call by call; one record shows the pass paying a small judgment.
4. **The check drives the loop into a real refusal** (a spend at which the loop's estimate no longer fits and
   more than $0.004 is left) and asserts the three points above. That is the case the suite lacks.

**What this does and does not claim.** Points 1, 2 and 4 remove the defect: the state is seen, the seconds are
not slept away, and the check covers the path. Point 3 makes the handler run. Whether the handler then completes
baskets is not shown by any record (section 3), so it is measured before a build counts on it.

**How to judge it before it enters a build.**

| Test | What it shows | Cost |
|---|---|---|
| The check of point 4, on a scripted proxy | the state is reached through the loop; no second attempt, no sleep, the completion runs | none |
| The change on the reference at the $0.0377 line: baskets of three, five and six goals, the seeds the reference already ran (92 episodes) | whole baskets among starved episodes (2 of 14 on those cells now), and what the completion opened and filled | about $2 |
| Race 54's readout for v18 | how often the starved ending is left at $0.0489 | none |

- **The second test uses the old line on purpose.** There the loop starves often enough to count: 30 of the 40
  starved baskets on record, 14 of them before 150 seconds. At v18's lines the replica starves too seldom.
- **Fourteen starved episodes show only a large effect.** If the completion fills nothing in them, the answer is
  as clear as it needs to be; a modest gain would need more seeds.
- **A free measure may exist and I have not checked it**: the runner keeps every model reply and store reply, so
  the 38 recorded episodes where the pass did not run could be replayed up to the refusal and the completion run
  from there. The agent's path depends on the clock, so a replay may not hold.

## 7. The larger question: what the unspent room can buy (for the user)

- **MEASURED.** A starved basket stops with $0.0068 under the line of $0.0377 and with $0.0081 under $0.0489
  (medians). That is five to six loop calls at what they cost, and about a sixth of the line either way.
- **MEASURED.** Money for the loop is what moved goals in the briefing's run: where the reference's loop was
  refused, the same baskets with the light model's line raised met 49 goals of 78 against 27.
- **Three uses of that room, by what they touch.**

| Use | The guarantee | Evidence |
|---|---|---|
| Completion by code (N4's pass, made to run) | untouched | no recorded yield (section 3) |
| Model calls smaller than the loop's: the state, not the conversation, as the prompt | untouched: each is checked as now | none; one record shows a small judgment paid inside the pass ($0.0002) |
| The loop's own call at a tighter estimate: the cached rate for what the last call paid for, the full rate for what is new | touched | none for this form; phase 1's lowering of every estimate put two episodes over the line (the plan, section 4.5) |

- **What the third risks**: one call after a cache miss costs its full price. The episode could then end above
  its line by that call, about $0.006, once.
- **Why the third is not mine to propose**: with the user's decision of December 14 the worst case of a run is
  the cap itself. AGENTS.md now says the last call may carry an episode over its ceiling by no more than that
  call's own estimate. Whether a loop call estimated at the cached rate fits that sentence is a decision about
  the guarantee.

## 8. Limits

- **Fifty episodes in eleven arms**; 33 of the 40 baskets are runs of five baskets. The figures describe what
  happens after a refusal; they do not size a gain.
- **What a completion would have done in the 38 episodes where the pass did not run is not known.** Section 3
  says what was in reach, not what would have been taken, and the three short baskets on which the pass did run
  were not completed.
- **"Accepted" is the replica's label**: a single-line order judged correct. A listing with no label counts as
  not accepted.
- **Section 4 rests on an inference** about why v17's race runs stopped, and on "the nearest passing cart" as the
  measure of what was lacking. A race task's step limit is taken as the largest step count any run reached on it.
- **The replica's baskets are joined requests** ([the analysis of F2](f2-root-cause.md)). Three of the 40 starved
  baskets had a budget for the whole order in force: two on the control, whose reading is the source's, and
  v18's one. All three were declined.

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/money_stops.py`](scripts/money_stops.py) | [`out/money_stops.out`](out/money_stops.out) | every episode with a refused loop call; totals; the gate; the declined baskets part by part; by line; spend against the line |
| [`scripts/fork_runs_code_pass.py`](scripts/fork_runs_code_pass.py) | [`out/fork_runs_code_pass.out`](out/fork_runs_code_pass.out) | the fork's own paid runs: refusals and the pass by code, by version |
| [`scripts/code_pass_yield.py`](scripts/code_pass_yield.py) | [`out/code_pass_yield.out`](out/code_pass_yield.out) | every recorded episode in which the pass by code ran, and what it did |
| [`scripts/race_decline_reach.py`](scripts/race_decline_reach.py) | [`out/race53_decline_reach.out`](out/race53_decline_reach.out) | race declines on passable tasks against the nearest passing cart |
