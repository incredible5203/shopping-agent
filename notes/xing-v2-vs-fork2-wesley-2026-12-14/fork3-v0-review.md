# fork_3 v0 reviewed: does anything in it lower XING v2's level?

**Written.** December 14, 2026, 15:05 to 15:35 UTC, by Wesley's Claude session, on the user's instruction
(translated): "fork_3 v0 was submitted and its qualifying score is lower than v18's. The qualifying score is not
the base, so, while the update goes on, analyse whether there is any cause that lowers XING v2's performance."

**For.** The user; Kevin's builder session, which built v0 and builds the next version; Anthony.

**What was read.** The build ([`make_f0.py`](../../forks/fork_3/analysis/v0-build/make_f0.py),
[`make_f1.py`](../../forks/fork_3/analysis/v0-build/make_f1.py), the
[build log](../../forks/fork_3/build-log-agent-v0.md)); the call logs of judges 3 and 4 (v0, 153 episodes) beside
the logs of XING v2 on the same cells, tasks and seed (M0, 153 episodes); the public qualifying records of XING
v2, fork_3 v0 and fork_2 v18 on suite 160; the source. No paid call was made for this review.

## In brief

1. **The qualifying score is XING v2's own.** On the same 30 tasks XING v2 passed 52 runs of 60, fork_3 v0 53,
   fork_2 v18 58. The three tasks behind most of v0's failures are the three XING v2 fails. Nothing the fork
   changed shows there.
2. **Where the guard does nothing, v0 is XING v2 to the letter.** Over 153 paired episodes the two agents send
   identical model requests until a model's answer differs. The one exception is the change the fork intends.
   The removals (F0, F3) left no name undefined.
3. **One real cause was found: on long requests v0 runs without its question plan.** Rule 2a hands the plan to
   the light model at four goals and more, and sometimes at three. The light model then spends its whole 8,000
   tokens on reasoning and returns nothing: 11 of 13 such calls, 36 seconds each. XING v2 never did this: in its
   153 episodes the heavy model planned every time.
4. **That rule was mine, and its premise was wrong.** The fork plan said the light model could take the plan "as
   the plan's chain already allows". The chain allows it; the call does not work. Nobody had run it, because in
   XING v2 it is only what happens when the heavy model fails.
5. **What it costs is measured on 11 baskets only:** 33 goals of 49 against XING v2's 37, one basket complete
   against three, and three of five five-goal episodes at 230 to 248 seconds, where the source stops its loop at
   255. In the races of the study a fifth of the tasks had four items or more and three in ten had three.
6. **The other costs of the guard are as the plan foresaw,** and none is a defect: the heavy decline review runs
   in 2 episodes where it ran in 7, and the heavy cart judgment on baskets of two and three goals in 5 where it
   ran in 12. One basket was visibly lost to the second. What the first is worth on tasks that end in a purchase
   is still not measured.
7. **For the next version:** the heavy model keeps the plan whenever the plan itself fits, and the light model is
   not asked for a plan in the form that fails. Which cheaper plan replaces it where the heavy one does not fit
   is a small paid test on the logged prompts, proposed in section 7.

**Terms.** *Heavy model*: sonnet. *Light model*: haiku. *Question plan*: the call that chooses, for each item,
which properties to ask the shopper about and which of them the request hints at. *Goals*: the items of a request.
*Rule 2a*: the fork plan's rule that the heavy model plans only if the loop's allowance also fits under the
ceiling ([fork plan](fork3-plan.md), section 6.2). Evidence is marked MEASURED (logs or public records), READ
(source) or INFERRED.

## 1. The qualifying score

MEASURED, from the public qualifying records ([`out/qualifying_pairs_suite160.out`](out/qualifying_pairs_suite160.out);
fetched with [`scripts/qualifying_fetch.py`](scripts/qualifying_fetch.py)). All three versions ran suite 160: the
same 30 tasks, on two validators each.

| Task | XING v2 | fork_3 v0 | fork_2 v18 | What happened |
|---|---|---|---|---|
| `t-20fcb00ff0`, dining set with a held-back table base | 0 of 2 | 0 of 2 | 2 of 2 | XING v2 and v0 ask three questions on one property each (seats, style, shape, size) and never name the table base. v18 asks "pack size, table base or table height" and hears it |
| `t-fc0b16b797`, glasses, right ending is no purchase | 0 of 2 | 0 of 2 | 0 of 2 | all three order |
| `t-a9bf915ffc`, sweatshirt, sleeves "not short" | 0 of 2 | 1 of 2 | 2 of 2 | XING v2 and v0 buy a listing that states no sleeve length |
| `t-0040fbe66b`, router with two held-back needs | 2 of 2 | 1 of 2 | 2 of 2 | in v0's failed run the first question named one property and was answered on it; the second need never came up |
| `t-3254025544`, cola in cans | 2 of 2 | 1 of 2 | 2 of 2 | v0's failed run kept a listing that names no pack type; the light model judged it right |
| `t-6d9462687c`, `t-fa3dff6e42` | 1 of 2 each | 2 of 2 each | 2 of 2 each | single runs |
| **All 30 tasks** | **52 of 60** | **53 of 60** | **58 of 60** | |

- **v0 fails what XING v2 fails.** Five of its seven failed runs are on the three tasks XING v2 fails in both
  runs. Its other two are single runs on tasks it passed on the other validator.
- **Those two single runs are not the guard's.** Both are one-item episodes of about two cents, in which the
  guard refused nothing. On the replica's four cells the router task passed once for XING v2 and twice for v0.
  The cola task passed four times for XING v2 and three for v0: where it failed, the loop had chosen the listing
  without a pack type and the light model judged that cart right, as in the qualifying run. Two failures of six
  against none of six is inside chance (p = 0.23), and the requests of the two agents are the same until a
  model's answer differs (section 2).
- **The variation starts at an episode's first call**: XING v2's request reading, sent twice with the same words,
  returned the same answer in 20 of 153 paired episodes.
- **Why v18 stands higher here.** fork_2 was developed against a replica of these 30 tasks, and its planner rule
  asks several properties at once. That is the hearing weakness of XING v2 at a budget of three messages which
  the study named ([study](analysis.md), section 4.6) and the fork plan holds for a test (F2). It is a weakness
  of the source, not a loss of the fork.
- **What the qualifying suite cannot show.** Every one of its tasks has one item. The cause of section 3 acts
  only on requests of three goals and more.

## 2. Where the guard does nothing, is v0 still XING v2?

**Yes, as far as 153 paired episodes and a static check can show.**

- **The requests are the same** (MEASURED, [`out/pair_requests_f3v0.out`](out/pair_requests_f3v0.out),
  [`scripts/pair_requests.py`](scripts/pair_requests.py)). For each of the 153 episodes both agents ran (same
  cell, task and seed), the model requests were compared in order: model, messages, token limit, tools, reasoning
  setting.
  - In 152 episodes the first request that differs comes after a model had already answered the two runs
    differently. That is the models' variation, and it says nothing about code.
  - In one episode the requests differ with every earlier answer identical: a five-goal basket whose plan went to
    the light model. That is rule 2a.
  - So the housekeeping, the removed rule, the three rewritten assignments and the guard's own plumbing change
    nothing of what the agent sends, on every path these episodes took.
- **No name is left undefined** (MEASURED, static): no name read and never bound, and no attribute of `self` read
  that no class defines and nothing assigns, in the source or in v0.
- **How much two runs of one agent differ** matters for every paired reading below: the request reading, the first
  call of an episode, returned the same answer in only 20 of 153 pairs, though the request was the same and the
  temperature is zero. A single episode that went one way for XING v2 and the other for v0 is therefore no
  evidence by itself.
- **What this cannot show:** paths the replica never takes (the gate for a step due at the order, a sold-out
  line, a store note that changes the request). They are covered by the static check only.

## 3. The cause: on long requests the plan is handed to a call that returns nothing

### 3.1 What happens

MEASURED ([`out/plan_calls_f3v0.out`](out/plan_calls_f3v0.out), [`scripts/plan_calls.py`](scripts/plan_calls.py)).

| | Plans by the heavy model | Plans by the light model |
|---|---|---|
| XING v2, 153 episodes | 153, none cut at the token limit | none |
| fork_3 v0, 153 episodes | 140 | **13: 11 cut at the token limit, 10 of them empty, 1 with 22 characters; 2 returned a plan** |
| Seconds a call, median | 1.8 at one goal, 7.6 at two, 9.9 at three, 11.3 at four, 12.0 at five | **36** |
| Tokens out, median | 258 to 1,841, of which 0 to 1,157 thinking | **8,000, of which 8,000 thinking** |

- **Where the light model plans in v0**: all 11 baskets of four and five goals, and 2 of 9 at three goals (the
  run's first basket, which paid for writing the provider's cache, and one other).
- **No other call of either agent stopped at its token limit or came back empty**: 0 of 1,935 calls of XING v2,
  and in v0 only these 11 of 1,932.
- **When the light model does finish, its plan is close to the heavy model's.** The two plans it returned hold
  21 picks each; 20 and 21 of them are among the heavy model's 22 and 25 picks for the same basket, and the first
  pick is the same for 5 of 7 items. It can plan. At this setting it rarely finishes.

### 3.2 Why

READ.
- The interviewer sends every call to the light model with a floor of 8,000 output tokens and a reasoning effort
  of "high" (X 13775-13788). For a short reading that is harmless. For a plan over four or five items with all
  their attribute keys, the light model reasons until the 8,000 are gone and writes no answer.
- The plan's chain is "the heavy model, then the light model" (X 15693). In XING v2 the second is reached only
  when the first fails, which did not happen once in 153 episodes. Rule 2a made the second the normal case on
  long requests.
- With an empty plan the interview still runs: the lanes are filled from the table of attribute keys by how many
  listings carry each (X 15725-15780). What is lost is what the plan adds: which property the request hints at for
  each item, the order of items, and the typing of clues. Those are the things the study found in XING v2's lead
  at a budget of two messages ([study](analysis.md), section 5.4).

### 3.3 What it costs

MEASURED on few episodes; the direction is clear, the size is not.

| | XING v2 | fork_3 v0 |
|---|---|---|
| Baskets of four goals (6): goals correct, complete | 18 of 24, 1 | 16 of 24, 1 |
| Baskets of five goals (5): goals correct, complete | 19 of 25, 2 | 17 of 25, 0 |
| Five goals: seconds, median and largest; episodes over 200 | 129, 225; 2 | **230, 248; 3** |
| Five goals: loop turns, median | 7 | 8 |
| The three-goal basket whose light plan came back empty | 3 turns, 75 seconds, 3 of 3 | 12 turns, 198 seconds, 3 of 3 |

- **Time is the second cost.** The call takes 36 seconds where the heavy model's takes 12, and without a plan the
  loop needs more turns. The source winds down at 200 seconds and takes no loop turn after 255 (X 3601). Three of
  v0's five five-goal episodes ended at 230 to 248 seconds.
- **In a race** (MEASURED shares, INFERRED effect): over races 51 to 53, 54 of 270 tasks had four items or more
  (20%; 24% in race 53) and 82 had three (30%; 40% in race 53). XING v2 passed 10 of 108 runs on the first and 28
  of 164 on the second, and its lead over its source on three-item tasks was 9 runs in three races. v0 gives up
  the plan on every task of the first kind, and on those of the second whose episode has spent more than $0.0101
  when the plan starts. On the replica that was 2 of 9; a dearer request reading makes it more.
- **So the loss is a few runs a race at most, in the place where XING v2's lead over its source lies.** One race
  cannot show a few runs (the noise of a 180-run total is 2 to 4). Section 8 registers readings that can show the
  mechanism instead.

### 3.4 The root cause

**The assumption that failed is mine**: "when the heavy model's plan does not fit, the light model plans, as the
plan's chain already allows" ([fork plan](fork3-plan.md), section 6.2, rule 2a). The plan said that what a plan
by the light model costs in passes was not known, and left it to judge 4. It did not ask the earlier question:
does that call return a plan at all? A fallback that the source never exercises was made the main path without
one run of it.

Judge 4 then showed the cost (two goals lost at four and at five goals, no five-goal basket complete, the longest
episodes) and it was read as the predicted price of a light plan. The call logs show there was no plan.

## 4. What the guard takes as designed

None of these is a defect. Each is what a ceiling of $0.0489 does to XING v2 when calls are admitted in the order
they come.

| | XING v2, 153 episodes | fork_3 v0 | Seen effect | Not known |
|---|---|---|---|---|
| Heavy decline reviews | 7 | 2 | none: all were on the two tasks whose right ending is no purchase, and both agents declined rightly in all 7 | what the review finds on a task that should end in a purchase. The fork admits it only while the episode has spent $0.0197 or less |
| Heavy cart judgments, one-item tasks | 40 | 34 | none: every heavy rejection in v0 was admitted | |
| Heavy cart judgments, baskets of two and three goals | 12 | 5 | one basket of three goals: the wrong cart the heavy model caught in XING v2 was ordered | |
| A second judgment after the cart was changed to the listing a heavy review named | 5, each approved | none (rule 5 accepts that cart) | none: of the carts changed to the named listing, 3 of 5 passed in XING v2 and 2 of 3 in v0 | rule 5 as built skips the second look even where a heavy one would fit; a listing named from its search row alone is then bought unread |
| Loop turns refused first | 0 | 0 on short tasks | | on long baskets with the heavy model's plan: section 5 |

MEASURED from the call logs ([`out/guard_variants_m0.out`](out/guard_variants_m0.out); timings and counts by kind
in the judge's logs).

## 5. What would the heavy model's plan cost under the ceiling?

MEASURED offline ([`out/guard_variants_m0.out`](out/guard_variants_m0.out),
[`scripts/guard_variants.py`](scripts/guard_variants.py)): the guard with the fork's own figures replayed on XING
v2's 153 logged episodes, once as v0 holds it and once with the plan given to the heavy model whenever the plan's
own estimate fits. Each episode is followed to the first call not admitted.

| Goals | Episodes | As v0 holds it: first call not admitted | The heavy model plans whenever its plan fits |
|---|---|---|---|
| 1 | 120 | heavy decline review 6, heavy cart judgment 5 | the same |
| 2 | 13 | heavy cart judgment 2 | the same |
| 3 | 9 | heavy cart judgment 4, **heavy plan 1** | heavy cart judgment 5 |
| 4 | 6 | **heavy plan 6** | heavy cart judgment 3; a loop turn 2, which lose 2 turns at the median and $0.003 |
| 5 | 5 | **heavy plan 5** | a loop turn 2, which lose 6 turns at the median and $0.018; **heavy plan 1**; heavy cart judgment 1 |

- **At three and four goals the heavy model's plan fits and little else is lost.** That agrees with the measurement
  of the long baskets: with the heavy model's plan the spend before the first cart judgment stayed within the
  ceiling in six baskets of four goals of six ([fork plan](fork3-plan.md), section 3.10).
- **At five goals the ceiling still bites**: two of five loops lose most of their turns, and in the episode that
  paid for writing the cache the plan's estimate ($0.0353) does not fit at all.
- **This is a replay, not a run.** It says which calls the guard would stop first. What the episodes then do is
  not in it.

## 6. What to change in the next version

Each line gives its state: *verified* (on logs or records), *supported in direction*, or *to be tested*.

1. **The heavy model plans whenever the plan's own estimate fits.** The loop's allowance leaves rule 2a.
   - *State:* verified offline that it restores the plan at three and four goals (section 5); verified that the
     alternative in v0 returns no plan (section 3). What the run then scores is judge 4's to show, on the same 11
     baskets.
   - It returns the fork to XING v2's own order on these requests, so it adds no behaviour of ours.
2. **The light model is not asked for a plan in the form that fails.** Where the heavy plan's estimate does not
   fit (five goals and more, when the episode has already spent about $0.014), two cheaper plans are candidates,
   and neither has been run:
   - the light model without the high reasoning effort;
   - the heavy model without its thinking. One of XING v2's own five-goal plans came that way by itself: no
     thinking tokens, $0.0164 against a median of $0.0262, 4.4 seconds, a full plan.
   - *State:* to be tested (section 7). Until one of them is shown to return a plan, the call is better not made:
     it costs 36 seconds and $0.0044 and returns a plan about one time in six.
3. **Rule 5 keeps its first half only where the light model would judge.** As built it accepts the cart a heavy
   review named without any second look. The fork plan's wording was "not judged again by the light model". Where
   a heavy second judgment fits, let it run, as in XING v2.
   - *State:* supported in direction. No loss is measured either way (section 4).
4. **Nothing else changes for this cause.** The ceiling, the estimates, the reserve, the reading of key refusals
   and the housekeeping show no fault in the logs.

**What this does not settle:** five goals and more. With the heavy model's full plan the loop is cut in two of
five; with no plan the interview is poorer and the clock runs out. A plan at about half the price is the lever,
and section 7 measures whether one exists.

## 7. The test proposed (paid, about $0.4; needs the user's word)

**What.** The 20 plan prompts XING v2 sent on baskets of three, four and five goals are in M0's logs, with the
heavy model's answers. They are sent again, unchanged, in four variants:

| Variant | Model | Reasoning | Token limit | Prompts | About |
|---|---|---|---|---|---|
| L-low | light | effort "low" | 8,000 | 20 | $0.05 |
| L-none | light | no reasoning field (the source's own path when a provider refuses the field) | 3,500 | 20 | $0.03 |
| H-low | heavy | effort "low" | 3,500 | the 11 of four and five goals | $0.17 |
| H-off | heavy | reasoning off | 3,500 | the same 11 | $0.15 |

**Read** (fixed here, before any call): for each variant, how many prompts return a plan with at least one pick
for every item; seconds and cost at the median and at most; and, against the heavy model's logged plan for the
same prompt, the share of picks in common, of hinted picks in common, and of items with the same first pick.

**What it decides.** A variant *works* when it returns such a plan on at least 19 of its 20 prompts (10 of 11),
within 20 seconds at most. Among the variants that work, the next version uses, where the heavy model's full plan
does not fit, the one whose plans share most first picks with the logged ones. If none works, no plan is asked
for there.

**What it does not decide:** passes. Whichever plan is chosen, judge 4 is run again on the 11 long baskets.

**Not run without the user's word.** The key's account is read first; it must not be the account the two race
lines draw on while race 54 runs.

**Approved by the user on December 14, about 15:37 UTC** (translated: "I approve running the replay test").

**Addendum, written before any call (15:45 UTC).** After the registration the provider's documentation was read
for the two models ([Claude 5.5 guide](https://openrouter.ai/docs/cookbook/evaluate-and-optimize/model-migrations/claude-5-5),
[reasoning tokens](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens)). It says:
- thinking and the answer share the token limit, and a limit used up by thinking returns an empty answer with the
  finish reason "length", which is what section 3 measured;
- with no reasoning field the light model thinks at "medium" and the heavy model at "high";
- thinking can be turned off for the light model, and cannot be for the heavy model: such a request is refused.

So three things are fixed before the run, beside the registered reading:
1. **A fifth variant, L-off**: the light model with reasoning off, limit 3,500 tokens, all 20 prompts (about $0.03).
   L-none stays as registered, but it is read as what it is: the light model thinking at "medium" within 3,500
   tokens. L-off is the plan without thinking that L-none was meant to be.
2. **H-off is expected to be refused.** If its first call is refused for the setting, the other ten are not sent.
   If it is not refused, all eleven run as registered.
3. **The cost** stays within what was approved: about $0.4, at most $1.

Headroom read at 15:38 UTC: the key's account has $17.84 of credit left, of $395.00; the account the race lines
draw on showed $1,163.00 of credit, so it is another account. No paid run was in flight.

## 8. Readings registered for race 54, before its bodies exist

fork_3 v0 and XING v2 both run in race 54 (its qualifying closes at 19:00 UTC today, and no body of it exists
yet). The builder's readout is
[registered](../../forks/fork_3/analysis/race55/preregistration-race55.md). These are added for the cause of
section 3, on the public bodies.

**A. The first question, with XING v2's own two runs as the measure of chance.** Each task is run on two
validators. For a task, *the first property* of a run is the first property its first message to the shopper
names ("What X or Y would you like for the Z?" gives X).
- *Within XING v2*: the share of tasks on which XING v2's two runs name the same first property.
- *Between*: the share of tasks on which v0's run and XING v2's run on the same validator do.
- Both are taken apart for tasks of one item and for tasks of four items or more (items as the study counts them).
- **If section 3 describes the race**, the plan is missing from v0 on the long tasks only. So *between* should
  fall below *within* on tasks of four items or more by clearly more than it does on one-item tasks: 15 points
  or more of difference between the two gaps.
- **If the two gaps are alike**, v0's first questions on long tasks are as like XING v2's as chance allows, the
  plan was not missing, and section 3 does not describe the race. The reason is then to be found before a version
  is built on it.

**B. Passes by number of items** (one, two, three, four or more), v0 against XING v2. Reported. No threshold: on
tasks of four items or more XING v2 itself passed 2 to 5 runs a race.

**C. Declines on one-item tasks**, v0 against XING v2, and how many of them fall on tasks that other agents
passed. Reported. More such declines by v0 would point at the heavy decline review, which v0 admits far less
often (section 4).

**What is not predicted.** Steps used: on the replica v0 used fewer steps than XING v2 at four goals and more at
five.

## 9. Limits

- **One seed, 153 pairs.** The outcome differences on long baskets are 4 goals of 49. The defect itself (11 of 13
  calls return nothing) does not rest on outcomes.
- **The replica's requests may be cheaper to read than a race's.** How often a three-goal episode has spent more
  than $0.0101 when its plan starts in a race is not known.
- **No run of the proposed change exists.** Section 5 is a replay up to the first refused call.
- **The decline review** is as unmeasured as before on tasks that end in a purchase.

## Files

| | |
|---|---|
| [`scripts/pair_requests.py`](scripts/pair_requests.py), [`out/pair_requests_f3v0.out`](out/pair_requests_f3v0.out) | the first differing request of each paired episode, and why |
| [`scripts/plan_calls.py`](scripts/plan_calls.py), [`out/plan_calls_f3v0.out`](out/plan_calls_f3v0.out) | every plan call; calls cut at the token limit or empty; seconds by goals |
| [`scripts/guard_variants.py`](scripts/guard_variants.py), [`out/guard_variants_m0.out`](out/guard_variants_m0.out) | the guard replayed on XING v2's logs, as built and with the heavy model's plan kept |
| [`scripts/qualifying_fetch.py`](scripts/qualifying_fetch.py), [`scripts/qualifying_pairs.py`](scripts/qualifying_pairs.py), [`out/qualifying_pairs_suite160.out`](out/qualifying_pairs_suite160.out) | the three versions' qualifying on suite 160, task by task |
| `/work/_tensor/oro/local-runs/wesley-2026-12-14/qualifying/` | the public records as fetched |
| `/work/_tensor/oro/local-runs/kevin-2026-12-14/f3v0/`, `/work/_tensor/oro/local-runs/wesley-2026-12-14/m0`, `m0-long` | the call logs read |
