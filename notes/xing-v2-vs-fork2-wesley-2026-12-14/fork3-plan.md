# fork_3, a fork of XING v2: plan of the first version

**Written.** December 14, 2026, from 06:30 UTC, by Wesley's Claude session, on the user's instruction ("make the
plan of the XING v2 fork version"). It follows [the study of XING v2](analysis.md), whose sections it cites as
"study, section n".

**For.** The user; Kevin's builder session, which builds every fork line; Anthony.

**State of this file.** Section 2 (the measurement and the rule for the ceiling) was written and committed before
any paid call of that measurement was made. Section 3 holds its result, and sections 4 to 10 were written with it
(December 14, about 07:10 UTC). The measurement on baskets of four and five goals (3.10) was added at about 07:30
UTC; its reading was fixed and committed before its run.

**Correction (December 14, 15:30 UTC).** Rule 2a of section 6.2 rests on a premise that the build's judge runs
show to be false: the light model, as the source calls it, does not return a question plan. See
[`fork3-v0-review.md`](fork3-v0-review.md).

**In brief.**
1. **fork_3 v0 is XING v2 with three changes**: housekeeping (F0), one ceiling for an episode with a check before
   each model call (F1), and one rule removed (F3). Nothing of fork_2 goes in.
2. **The ceiling is $0.0489 an episode**, by the rule registered before the measurement (153 episodes and a
   two-task smoke in all, $4.18).
3. **The ceiling alone is not the design.** 78% of XING v2's spend is four kinds of call to the heavy model, and
   the question plan among them grows with the number of goals and is paid first. F1 therefore carries a rule for
   what the plan may take, so that the loop keeps its room.
4. **Measured up to five goals**: the plan costs $0.005, $0.013, $0.019, $0.024 and $0.026 at one to five goals.
   By the rule the heavy model plans at one and two goals and in all but a run's first episode at three; the
   light model plans from four goals on. Four goals is at the margin; five is not (3.10).
5. **On the replica XING v2 is not far above our line** (95 of 120 one-item passes against 88 to 90, one seed,
   inside chance) and spends 1.5 to 2.5 times as much. Its measured lead is in the race.

## 1. The user's decisions (December 14, about 06:20 UTC)

In the user's words, translated:

1. "XING v2 becomes the third fork."
2. "The cost ceiling: as recommended." The recommendation was: measure XING v2's spend, then take the lowest
   ceiling that keeps the sonnet reading of the request and one heavy cart judgment (study, section 9).
3. "Whether v18 races is my decision."
4. "The hotkey is decided after the fork version is built. For now ridge/hot1 is foreseen."

And about the measurement:

5. "Running XING v2 on the replica matrix, paid: approved."
6. "Check that it does not overlap with the paid tests of Wesley's other session, and do not waste cost."

Earlier the same day, in the other session, the user allowed a fork build a ceiling up to what the validator's
own evaluation permits ([v18 briefing](../fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md), section 8).

## 2. M0: XING v2's spend, measured before the ceiling is chosen

### 2.1 Overlap with the other session's paid runs (checked at 06:27 UTC)

- **No arm is run twice.** The other session's wave in flight (`e12`, 40 runs) holds fork_2 arms only: the v18
  reference with its ceiling at $0.0489 (`v17_j5k6_cap10.py`) on cells A to D and K2 to K5 at four seeds, and the
  v18 reference itself (`v17_j5k6.py`) on K4 and K5. No run of XING v2 exists under
  `/work/_tensor/oro/local-runs/`.
- **No comparison arm is run here.** v17, the source under the ceiling and at its own limits, and the v18
  reference were measured by that session on the same cells and seeds; their runs are read, not repeated.
- **Headroom (06:29 UTC, `key_headroom.py`).** The account's credit is the bound: $52.92 left, from which the
  other session's wave is still to be paid.

### 2.2 Design: staged, so that no more is spent than the rule needs

The approval covered the whole matrix: six cells at four seeds, 568 episodes, estimated at $25 to $35. The rule of
2.4 reads spend, which varies with the task far more than with the shopper's seed, so it is run in stages:

| Stage | Runs | Episodes | Estimated cost | Runs when |
|---|---|---|---|---|
| 0, smoke | cell A, seed 0, two tasks | 2 | $0.10 | first. It checks only that the unmodified source runs under the runner: the episodes end by themselves, a message reaches the shopper, every call is logged with its cost |
| 1 | cells A, B, C, D, K2, K3 at seed 0 | 142 | $7 (range $5 to $10) | after the smoke |
| 2 | the same cells at seed 1 | 142 | the same | only if the rule of 2.4 is undecided after stage 1 |

Not run: seeds 2 and 3, and baskets of four to six goals. Each would need a question of its own.

**The instrument.** [`scripts/run_xing_cell.sh`](scripts/run_xing_cell.sh) over
[`scripts/run_xing.py`](scripts/run_xing.py): the logged runner of the phase 1 plan, unchanged. The source is
staged by the runner from the commit that archived it, by SHA-256 (`85dc6834…ca4e`), so it runs byte for byte.
XING v2 creates two module-level proxy clients more than the fork runner replaces (`_km_llm` and `_km_env`, for
its interviewer); the wrapper makes those two names forward to the clients the runner does replace. Neither the
source nor the runner is edited. Outputs go to `/work/_tensor/oro/local-runs/wesley-2026-12-14/m0/`.

### 2.3 What is read (fixed before the run)

1. **Spend of each episode, and spend by kind of call.** A call's kind is read from its prompt: the head of its
   system message or of its first message, matched against XING v2's own prompt constants (taken from the source
   by syntax tree). Kinds: the request reading, the loop, the question plan, the reply reader, the note reader,
   the cart judgment (heavy, light), the decline review, the gate, the chain reader, the alternates, the shape
   reader, others.
2. **For every episode with a heavy cart judgment**: c1, the spend before the first one starts, and h, its cost.
   H90 is the 90th percentile of h over all heavy cart judgments of the stage.
3. **Passes by cell**, beside the arms already measured on the same cells and seed. Reported, and no part of the
   rule: the matrix did not predict race 53 (study, section 7.1).
4. **Whether an episode was whole**: no call refused for the key's limit or the account's credit (status 402 or
   403), some spend. Only whole episodes are read.

### 2.4 The rule for the ceiling (fixed before the run)

The user's decision: the lowest ceiling that keeps the sonnet reading of the request and one heavy cart judgment.

- **The levels.** $0.0377, $0.0433 and $0.0489 an episode: 80%, 90% and 100% of the race cap by the formula of the
  run-cost rules for a ceiling that holds for any task mix, `(share × $5 − $0.0067 × 90) / 90`.
- **The sonnet reading of the request** is the first call of an episode and is kept at every level: the fork does
  not move it to the light model. What a level changes is what is left after it.
- **A heavy cart judgment is kept at level L** in an episode when c1 + H90 ≤ L. A guard that checks a call before
  it is made has to assume a dear judgment, so the 90th percentile stands for the call's cost.
- **kept(L)** is the share of the episodes with a heavy cart judgment in which it is kept at L, one-item cells and
  baskets together. It is reported for the two apart as well.
- **The level taken** is the lowest L with kept(L) of 90% or more. If no level reaches 90%: $0.0489 when
  kept($0.0489) is 75% or more; otherwise no level is taken, and the request read by the light model at high
  effort is measured before a ceiling is set (a new paid run, which needs its own approval).
- **Undecided**, and stage 2 runs: when kept(L) of the level that decides lies within 5 points of its threshold,
  or fewer than 40 episodes of the stage carry a heavy cart judgment.
- **Mine, not the user's:** the 90%, the 75% and the use of H90 are my operational reading of the user's sentence.
  They are fixed here before any result exists, and they are the user's to change.

**What the rule does not decide:** what a ceiling costs in passes. That is the judge of the build, the fork
against XING v2 unmodified (section 6). *[The judges stand in section 7 since the later sections were written.]*

## 3. M0's result (December 14, 06:32 to 06:55 UTC)

**In brief.** The registered rule takes **$0.0489**. On one-item tasks each of the three levels admits every
heavy cart judgment that rejected a cart. On baskets none does, because the heavy model's question plan grows with
the number of goals and is paid first. So the level alone is not the design: the ceiling also needs a rule for
what the plan may take (3.9).

### 3.1 What ran

- **Stage 0 and stage 1**: XING v2 unmodified on cells A, B, C, D, K2 and K3 at seed 0: **142 episodes, $3.45**
  ($3.50 with the smoke), of the $25 to $35 the approval covered.
- **Every episode is whole.** No call was refused: no status 402 or 403, none by the runner's own limits. No
  episode hung or ended in an error.
- **Stage 2 was not run**: the rule is decided (3.4).
- **Outputs**: [`out/spend_by_kind_m0_s0.out`](out/spend_by_kind_m0_s0.out) (parts 1 to 4 are the registered
  reading, parts 5 to 8 serve the guard), [`out/late_heavy_m0_s0.out`](out/late_heavy_m0_s0.out),
  [`out/arm_table_m0_s0.out`](out/arm_table_m0_s0.out), [`out/matrix_m0_s0.out`](out/matrix_m0_s0.out).
- **Headroom after it** (07:08 UTC): the account's credit is the bound, $33.88 left. The other session's wave of
  40 runs had ended by then.

### 3.2 Spend of an episode

| Cell | Episodes | Mean | Median | 90th percentile | Largest | Above $0.0377 | Above $0.0433 | Above $0.0489 |
|---|---|---|---|---|---|---|---|---|
| A | 30 | $0.0197 | $0.0152 | $0.0397 | $0.0545 | 10% | 7% | 7% |
| B | 30 | $0.0209 | $0.0188 | $0.0345 | $0.0633 | 7% | 3% | 3% |
| C | 30 | $0.0216 | $0.0176 | $0.0383 | $0.0531 | 10% | 7% | 3% |
| D | 30 | $0.0227 | $0.0171 | $0.0484 | $0.0582 | 17% | 17% | 7% |
| K2, baskets of two goals | 13 | $0.0357 | $0.0391 | $0.0488 | $0.0555 | 54% | 31% | 8% |
| K3, baskets of three goals | 9 | $0.0483 | $0.0526 | $0.0710 | $0.0710 | 67% | 67% | 56% |
| **One-item cells** | **120** | **$0.0212** | $0.0174 | $0.0389 | $0.0633 | 11% | 8% | 5% |
| **Baskets** | **22** | **$0.0408** | $0.0406 | $0.0555 | $0.0710 | 59% | 45% | 27% |

- **The study's static estimate was two to three times too high** (its section 5.1: $0.03 to $0.07 for a one-item
  episode, $0.014 to $0.026 for the request reading alone). A one-item episode costs $0.017 at the median and the
  request reading $0.0045. The study is corrected where it gives those figures.

### 3.3 Where the money goes

Mean per episode, and the share of all spend.

| Kind of call | Model | One-item cells | | Baskets | |
|---|---|---|---|---|---|
| Question plan | heavy | $0.0063 | 30% | $0.0157 | 39% |
| Request reading | heavy | $0.0048 | 22% | $0.0063 | 15% |
| Cart judgment | heavy | $0.0042 (0.33 calls) | 20% | $0.0093 (0.55 calls) | 23% |
| Loop turns | light | $0.0035 (5.5 calls) | 17% | $0.0077 (3.8 calls) | 19% |
| Decline review | light first, then heavy | $0.0016 (0.06 heavy calls) | 8% | none | |
| Every other call (reply reader, light cart judgment, shape reader, open-requirement check, note reader, alternates) | light, but the alternates | $0.0009 | 4% | $0.0018 | 4% |

- **The heavy model takes 78% of the spend** in about 2.4 calls an episode. The loop takes under a fifth.
- **The question plan grows with the number of goals**: median $0.0049 at one goal, $0.0133 at two, $0.0194 at
  three. 70% of it is output. At four and five goals it was measured afterwards: $0.0244 and $0.0262 (3.10). The
  call's own limit is 3,500 output tokens, $0.035 of output.
- **The cart judgment is the heavy model's in two cases only** (READ, X 9672-9679): at once when the request names
  an objective (cheapest, most, least), and otherwise only to confirm a rejection by the light model, which judges
  first.
- **The provider's cache carries much of it**: 84 to 91% of a loop prompt and of the request reading is read from
  the cache. The first episode of a run pays for writing it: the request reading cost $0.0126 once against a
  median of $0.0045.

### 3.4 The rule

H90, the 90th percentile of a heavy cart judgment's cost, is **$0.0188** (52 judgments; median $0.0138, largest
$0.0240). A judgment is kept at a level when the spend before it plus H90 is within the level.

| kept(L) | Episodes with a heavy cart judgment | $0.0377 | $0.0433 | $0.0489 |
|---|---|---|---|---|
| One-item cells | 35 of 120 | 86% | 94% | 97% |
| Baskets | 12 of 22 | 0% | 8% | 42% |
| **All** | **47** | **63.8%** | **72.3%** | **83.0%** |

- **No level reaches 90%. kept($0.0489) is 83.0%, above the 75% of the second clause: the level taken is
  $0.0489.**
- **Not undecided**: 83.0% lies 8 points from its threshold, and 47 episodes carry a heavy cart judgment (the rule
  asks for 40).
- **Why the baskets fall out**: the spend before the first heavy judgment has a median of $0.0136 on one-item
  tasks and of $0.0323 on baskets ($0.0268 at two goals, $0.0356 at three). The plan has been paid by then.

### 3.5 What a level would have done to these episodes (read on the logs)

An episode is *touched* at a level when one of its calls would not have been admitted. Each episode is followed
only up to that call, because it would go on differently after it. "By real cost" uses what the call did cost,
which no guard knows beforehand; "by the guard's estimate" uses the estimate of 3.6.

| Level | Touched, by real cost | Touched, by the guard's estimate | The first call not admitted (by the estimate) |
|---|---|---|---|
| $0.0377 | 26 of 142 (13 one-item, 13 baskets) | 30 (17, 13) | heavy cart judgment 18, heavy decline review 7, loop turn 5 |
| $0.0433 | 20 (10, 10) | 27 (14, 13) | heavy cart judgment 17, heavy decline review 7, loop turn 3 |
| **$0.0489** | **12 (6, 6)** | **18 (11, 7)** | **heavy cart judgment 12, heavy decline review 6** |

- **At $0.0489 no loop turn is the first call refused**; at the two lower levels the loop of a basket is.
- **What the refused calls had done in M0** ([`out/late_heavy_m0_s0.out`](out/late_heavy_m0_s0.out)):
  - **The heavy decline review: 7 calls, and none changed an outcome.** All seven fell on the matrix's two tasks
    whose right ending is no purchase. The light model had named no listing; the heavy model named none either
    (it named rows to open in three, and they changed nothing), and all seven episodes ended in the right
    decline. Each cost $0.017 to $0.029. At $0.0489, four to six of the seven are not admitted, and the log gives
    no reason to think an outcome would differ.
  - **The heavy cart judgment: 52 calls.** 49 judged a cart no light verdict stood on: 42 said it was right, 7
    said it was not (5 of those 7 episodes passed). 3 overturned a rejection by the light model (1 of the 3
    passed). The six rejections on one-item tasks came at a spend of $0.012 to $0.019 and are admitted at every
    level. The seventh, in a basket of three goals ("not the cheapest listing that fits", and the episode passed),
    is admitted at none.
  - **So one pass of 107 visibly rested on a heavy call that $0.0489 refuses.** What the log cannot show: a cart
    the heavy model would have caught and the light model lets through. The light model called 88 of the 92
    carts it judged right.
- **Second heavy judgments: 5 episodes**, all one-item. In each the first judgment rejected the cart and named a
  better listing, the cart was changed to it, and the second judgment approved it. Three of the five passed. In
  one of the two that failed the first cart was the one that passes in another cell: the heavy model's advice was
  wrong there. At $0.0489 the second judgment is admitted in one of the five.

### 3.6 Numbers for the guard

**The cost of a call, by kind and model** (the priors of rule 2):

| Kind | Model | Calls | Median | 90th percentile | Largest |
|---|---|---|---|---|---|
| Request reading | heavy | 142 | $0.0045 | $0.0058 | $0.0126 |
| Question plan, one goal | heavy | 120 | $0.0049 | $0.0108 | $0.0121 |
| Question plan, two goals | heavy | 13 | $0.0133 | $0.0158 | $0.0192 |
| Question plan, three goals | heavy | 9 | $0.0194 | $0.0202 | $0.0202 |
| Question plan, four goals (3.10) | heavy | 6 | $0.0244 | $0.0268 | $0.0268 |
| Question plan, five goals (3.10) | heavy | 5 | $0.0262 | $0.0353 | $0.0353 |
| Cart judgment | heavy | 52 | $0.0138 | $0.0188 | $0.0240 |
| Decline review | heavy | 7 | $0.0275 | $0.0292 | $0.0292 |
| Alternates | heavy | 2 | $0.0058 | $0.0065 | $0.0065 |
| Loop turn | light | 744 | $0.0006 | $0.0015 | $0.0053 |
| Decline review | light | 10 | $0.0025 | $0.0033 | $0.0033 |
| Cart judgment | light | 92 | $0.0003 | $0.0007 | $0.0033 |
| Reply reader, shape reader, open-requirement check | light | 614 | $0.0001 to $0.0002 | $0.0002 to $0.0003 | $0.0004 |
| Note reader | light | 2 | $0.0003 | $0.0005 | $0.0005 |
| Gate | | none in 142 episodes | | | |

- **The loop of an episode**: median $0.0026 at one goal (90th percentile $0.0068, largest $0.0176), $0.0050 at
  two goals, $0.0090 at three (largest $0.0179), $0.0104 at four (largest $0.0148), $0.0170 at five (largest
  $0.0290).
- **Four estimates were tested, each call against its own estimate** (part 8 of the output):

  | Estimate | Calls it covered | Worst shortfall | Mean excess over a heavy call |
  |---|---|---|---|
  | The stage's 90th percentile for the kind | 90% | $0.0068 (the first request reading of a run) | $0.001 to $0.007 |
  | The dearest call of the kind seen in the episode, else that percentile | 64% of loop turns | $0.0068 | the same |
  | **The larger of the two** | **90 to 94%** | $0.0068 | the same |
  | The prompt's size at the model's rate, plus the 90th percentile of the output side | 96 to 100% | under $0.002 | **$0.005 to $0.009**; for a plan, more than the plan costs |

  The estimate by size is the safest and the worst: it would refuse heavy calls that fit. **With the larger of
  seen and prior, no episode of M0 was carried past a level before its first refused call.**
- **The reserve of rule 4 cannot be measured here**: no episode called the gate, and two read a store note
  ($0.0005 at most).

### 3.7 Passes, beside the arms already measured on the same cells and seed

Reported for context; no part of the rule. The other arms are the other session's runs, read and not repeated.

| Arm | One-item passes of 120 | A / B / C / D of 30 | Basket goals of 53 | Baskets complete of 22 | Mean cost, one-item / basket | Largest episode |
|---|---|---|---|---|---|---|
| The source under $0.0377 (`ctl`) | 83 | 24 / 18 / 25 / 16 | 31 | 7 | $0.0141 / $0.0165 | $0.0349 |
| The source at its own limits (`wide`) | 89 | 27 / 17 / 26 / 19 | 28 | 6 | $0.0192 / $0.0339 | $0.0739 |
| fork_2 v17 | 88 | 25 / 16 / 25 / 22 | 42 | 13 | $0.0141 / $0.0181 | $0.0345 |
| The v18 reference (`v18b`) | 90 | 27 / 18 / 25 / 20 | 41 | 12 | $0.0138 / $0.0164 | $0.0333 |
| The v18 reference at $0.0489 (`cap10`) | 93 | 27 / 18 / 28 / 20 | 40 | 11 | $0.0148 / $0.0246 | $0.0428 |
| **XING v2** | **95** | 26 / 22 / 26 / 21 | 41 | 12 | **$0.0212 / $0.0408** | $0.0710 |

- **One seed, so nothing here is a finding.** Paired on tasks, XING v2 stands 7 passes above v17 (z = +1.3) and 5
  above the v18 reference (z = +0.9), and level with both on basket goals. Its lead is in cell B.
- **It spends 1.5 times what they spend on a one-item task and 2.3 to 2.5 times on a basket**, for the same
  basket result.
- **It finds the right listing more often**: the accepted listing was never shown in 0.2 failures per 30 against
  2.2 for the v18 reference, and it leaves fewer orders unjudged (0.8 per 30 against 3.5).
- **It hears fewer of the needs a shopper holds back at a budget of three**: 13 of 32, against 15 for v17 and 17
  for the v18 reference. Inside chance at this size, and in the direction of the race reading (study, 4.6).
- **It takes more steps on baskets**: 65 a basket of three goals against 36.

### 3.8 What M0 does not show

- More than a few long baskets: 3.10 rests on six baskets of four goals and five of five, and on nothing
  longer.
- A world whose requests carry steps due at the order stage: the gate was never called.
- A decline review that finds a listing. None of the seven did, so its worth is not measured in either direction.
- What the light model answers where the heavy model is refused. That needs the build, or an arm.
- More than one shopper seed.

### 3.9 What follows for the build

1. **The ceiling is $0.0489 an episode.**
2. **A ceiling with first come, first served is not enough.** The plan is paid first and grows with the goals.
   At three goals it leaves the heavy cart judgment no room. On the 11 baskets of four and five goals a guard
   would have refused a loop turn first in 3 of them by real cost and in 5 to 7 by its estimate (3.10). An
   episode whose loop is starved ends with a basket half filled. So the guard also needs a rule for what the
   plan may take: section 6.2, rule 2a.
3. **The estimate** is the larger of the dearest call of the kind seen in the episode and the prior of 3.6.
4. **The reserve** is not held in every episode: rule 4 is rewritten.
5. **Rule 5 enters**: second judgments exist (5 of 142 episodes), and at $0.0489 four of the five would fall to
   the light model.
6. **Rule 2a's figures for four and five goals** were measured the same day: 3.10.

### 3.10 Baskets of four and five goals (December 14, 07:13 to 07:25 UTC; the measurement of 8.1)

XING v2 unmodified on cells K4 and K5 at seed 0: **11 baskets, $0.68**, every episode whole (every call answered
with status 200; none refused, hung or in error). Outputs: [`out/by_goals_m0.out`](out/by_goals_m0.out),
[`out/spend_by_kind_m0_long.out`](out/spend_by_kind_m0_long.out),
[`out/arm_table_long_s0.out`](out/arm_table_long_s0.out).

**Cost by the number of goals** (both stages; median / 90th percentile / largest):

| Goals | Episodes | Request reading, median | Question plan | Plan's output tokens, median | Loop's spend | Loop turns, median | Spent before the first cart judgment, median | Episode, median / largest |
|---|---|---|---|---|---|---|---|---|
| 1 | 120 | $0.0045 | $0.0049 / $0.0108 / $0.0121 | 258 | $0.0026 / $0.0068 / $0.0176 | 5 | $0.0136 | $0.0174 / $0.0633 |
| 2 | 13 | $0.0055 | $0.0133 / $0.0158 / $0.0192 | 1,000 | $0.0050 / $0.0071 / $0.0113 | 2 | $0.0262 | $0.0391 / $0.0555 |
| 3 | 9 | $0.0062 | $0.0194 / $0.0202 / $0.0202 | 1,383 | $0.0090 / $0.0179 / $0.0179 | 4 | $0.0351 | $0.0526 / $0.0710 |
| **4** | 6 | $0.0071 | **$0.0244 / $0.0268 / $0.0268** | 1,673 | $0.0104 / $0.0148 / $0.0148 | 4 | $0.0458 | $0.0632 / $0.0708 |
| **5** | 5 | $0.0080 | **$0.0262 / $0.0353 / $0.0353** | 1,841 | $0.0170 / $0.0290 / $0.0290 | 7 | $0.0470 | $0.0663 / $0.0724 |

- **The plan flattens above three goals.** The slope of the first three would have put it at $0.027 and $0.034;
  the medians are $0.0244 and $0.0262. One plan of five goals did cost $0.0353.
- **On these 11 baskets the plan is 41% of the spend**, the loop 22%, the heavy cart judgment 20%, the request
  reading 15%. Every one of the 11 cost more than $0.0377, and 9 more than $0.0489.

**The sum of rule 2a, as fixed before the run** (the 90th percentiles of the request reading, the plan and the
loop at n goals, and $0.0007):

| Goals | Sum | The check as an episode meets it: the heavy model plans while the episode has spent at most | Episodes of the measurement in which it would have planned |
|---|---|---|---|
| 1 | $0.0233 | $0.0306 | 120 of 120 |
| 2 | $0.0293 | $0.0253 | 13 of 13 |
| 3 | $0.0514 | $0.0101 | 8 of 9: not in the run's first episode, which paid $0.0126 for a request reading that wrote the cache |
| **4** | **$0.0562** | $0.0066 | **0 of 6**: an episode has spent $0.0073 at least when its plan starts |
| **5** | **$0.0792** | none | **0 of 5** |

- **By the rule fixed before the run the light model plans at four and at five goals.**
- **Four goals is at the margin.** The registration took the largest value but one for the 90th percentile of six;
  the script takes the largest, as it did in M0. With the largest but one the sum is $0.0510, still above the
  ceiling, but an episode that reads its request from the cache would meet the check at $0.0454 and the heavy
  model would plan. Six baskets cannot place the line better than that.
- **Five goals is not at the margin**: with medians throughout the sum is $0.0519.
- **The three-goal line of M0 is corrected by the same reading**: the heavy model plans there except in an
  episode that pays for writing the provider's cache.

**How the long baskets ended** (XING v2 at its own limits):

| Goals | Baskets complete | Goals correct | Steps used of the limit, median | Fewest steps left | Seconds, median and largest | Last loop turn within half a cent of the source's $0.07 |
|---|---|---|---|---|---|---|
| 3 | 5 of 9 | 22 of 27 | 70 of 98 | 4 | 75, 167 | 1 |
| 4 | 1 of 6 | 18 of 24 | 87 of 128 | 32 | 97, 133 | 1 |
| 5 | 2 of 5 | 19 of 25 | 101 of 158 | 52 | 129, 225 | 2 |

- **Every long basket ended in an order of its own, with steps left.** Steps did not end one. In 3 of 11 the
  last loop turn started within half a cent of the source's own limit of $0.07, and two baskets of five goals ran
  past the source's 200 seconds.
- **What a ceiling with first come, first served would have done to them**: 9 of 11 touched at $0.0489. By real
  cost the first call refused is the heavy cart judgment in 6 and a loop turn in 3; by the guard's estimate a
  loop turn in 5 to 7. With the heavy model's plan the spend before the first cart judgment stayed within
  $0.0489 in all six baskets of four goals (by $0.001 to $0.009) and in two of five at five goals.
- **What a plan by the light model would cost is not measured.** The 17 calls to the light model with an answer
  of 1,500 tokens or more cost $0.0024 at the median and $0.0034 at most, so a light plan would free about two
  cents at four and five goals: enough for the loop at five goals, and for a heavy cart judgment at four.
- **Beside the other session's runs on the same baskets and seed** (context, 11 baskets):

  | Arm | Goals correct of 49 | Baskets complete of 11 | Mean cost of a basket |
  |---|---|---|---|
  | The v18 reference under $0.0377 | 35 | 1 | $0.0169 |
  | The v18 reference at $0.0489 | 32 | 2 | $0.0289 |
  | **XING v2** | 37 | 3 | **$0.0621** |

  XING v2 spends 3.7 times what the v18 reference spends for two goals more of 49. That reference plans with the
  light model on every one of these baskets. Raised to $0.0489 it planned with the heavy model in five of the six
  baskets of four goals and reached 13 goals of 24 there against 17 (p = 0.12): in that line a heavy plan under
  this ceiling bought nothing at four goals. It is another agent and six baskets.

## 4. What the first version is

**fork_3 v0 = XING v2's bytes, with three changes and nothing else.**

| | Change | Answers | Counts as a substantive change? | In v0 |
|---|---|---|---|---|
| **F0** | Housekeeping: docstrings, unreachable units, unused constants and the profile stamp removed | the size check and the rule that submitted source explains nothing | no (removal) | yes |
| **F1** | One ceiling for an episode, $0.0489, checked before every model call, with a rule for what the plan may take (section 6) | the cost of a run (study, section 4.7): 25 of 180 episodes of race 53 stopped by the validator | **yes**: decision logic that runs on every call | yes |
| **F3** | `stated_switch` removed | a rule that leans on one wording of the request (study, section 5.7) | no (removal) | yes |
| F2 | A partner for the hinted property at a budget of three or four | hearing at a budget of three (study, section 4.6) | yes | **no: tested first** (section 8.2) |
| F4 | Schema unions; a pick rule and a budget for each item; a round cap on the interviewer's chain walk | study, section 8.3 | yes | **no: each needs its own evidence** |

**Why so little.** What the fork buys is XING v2's measured level, which is carried by several hundred small
rules whose interplay nobody on our side has measured. fork_2 added 94 functions to a source on the evidence of
one world and stood 6 to 11 runs under that source in each of four races. So the first version changes what a
rule of ours requires (F0, F1) and what a principle of ours forbids (F3), and every other idea waits for a test.

**What v0 must not contain** (each checked against race data in the study, section 8.4): the record reading and
proofs by code of fork_2 (classes P and E), the planner rule H4, the spelling rule S1, the rule for a refused cart
write, fork_2's shorter check prompt.

## 5. F0: the housekeeping

Removed in this order, by line range, and the result parsed
([`scripts/f0_size.py`](scripts/f0_size.py), [`out/f0_size_xing_v2.out`](out/f0_size_xing_v2.out)):

| Removed | Bytes | How it is known to be safe |
|---|---|---|
| 26 units that no reachable code mentions: the interview `Cairn` held before `KmAsk` took it over (23 methods, among them `interview`, `late_question`, `plan_lanes`, `ask_group`, `value_search`, `settle`, `hear`) and three helpers (`_says`, `_v17_mark`, `_v16_measure`) | 31,458 | [`out/reach_static_xing_v2.out`](out/reach_static_xing_v2.out): an upper bound on what is reached, so these are dead for certain |
| 15 module-level statements whose constants no reached code mentions, the prompts `PLAN` and `HEAR` of that interview among them | 5,813 | [`out/dead_constants_xing_v2.out`](out/dead_constants_xing_v2.out). 48 names are unmentioned; 33 of them are bound in 13 statements beside a live name and stay as they are |
| The 213 docstrings of what is left | 24,658 | syntax trees equal once docstrings are set aside |
| The profile stamp in the returned dialogue (`_v16_profile`, `_v16_stamp_profile`, `_v22_facts` and the call in `agent_main`), and `stated_switch` with its call in `run` (F3) | 2,358 | the stamp writes after the episode has ended; the profile itself (`_v22_*`) stays, since every stage reads it. For F3 see section 4 |
| **Left of 954,481** | **890,194** | **9,806 bytes under the team's 900,000**; the text parses and holds `agent_main` |

- **More room if F1 needs it**: the branches behind switches that are off (study, section 2.4), and the 44 `_km_…`
  helpers whose text equals their twin's (23,900 bytes, to be merged only where the constants they read are equal).
- **Method.** A build script removes by name and then checks three things: every unit left equals the source's by
  syntax tree, except those F1 and F3 name; [`reach_static.py`](scripts/reach_static.py) on the result finds no
  unit unreached; the file parses and holds `agent_main`. [`f0_size.py`](scripts/f0_size.py) does these removals
  in memory and writes the result when asked (`--write`); it is an instrument for the size, not the build.
- **Names.** "Cairn" stands in 96 strings handed to the loop model and "KEN" in 8. They are the source's own
  names, as "Aura" and `Loom` are in fork_2; renaming them is the builder's choice and changes no behaviour.
- **The rule on unreachable code** (fork rule 2) is met by the removal itself; nothing F1 adds may stay behind a
  switch that is off.

## 6. F1: the ceiling and the check before each call

### 6.1 The assumption that fails, and the design that follows

*The assumption:* "an episode's own cap keeps the run under the validator's cap." XING v2 has five different
limits ($0.05 for starting a heavy judgment, $0.07 and $0.082 for the loop, $0.082 for the interviewer, $0.01 more
after a refused wrap-up) and no call is checked against any of them with its own cost. The run total depends on the
mix of tasks, which an episode cannot see.

*The design:* one ceiling for an episode that holds for any mix, $0.0489 (section 3.4), and one check before
each model call. It is written anew in XING v2's structure. Nothing is copied from fork_2, whose guard is
unpublished code of another hotkey of ours (fork rules 9 and 10).

*A second assumption, found by M0:* "what an episode pays first is what it needs most." XING v2 pays the heavy
model's question plan before the loop starts, and the plan grows with the number of goals ($0.005, $0.013 and
$0.019 at one, two and three). Under a ceiling the loop, the only stage that fills a cart, would get what is left.
The run-cost rules leave the split inside an episode to the agent ("large tasks fit by spending less per step"),
so the guard carries a rule for it: rule 2a.

### 6.2 The rules

1. **One ledger, one ceiling.** Both engines already add to one `cost`. The five limits (`SPEND_SOFT`,
   `SPEND_HARD`, `V14_SPEND_MORE`, `HEAVY_ROOM`, `AUDIT_ROOM` and their `KM_` twins) give way to the ceiling and
   the reserve of rule 4.
2. **A check before each call**, in `Cairn.think` and `KmAsk.think`, for each model of the call's chain: the call
   is made only if `cost + estimate ≤ ceiling − reserve`.
   - **The estimate is the larger of two figures**: the dearest call of the same kind and model already made in
     this episode, and M0's 90th percentile for the kind (the table of 3.6; the plan's by the number of goals).
   - **Tested on M0's 1,807 calls** (3.6): it covered 90 to 94% of them and carried no episode past a level. An
     estimate from the prompt's size covered more and overshot a heavy call by $0.005 to $0.009, which would
     refuse calls that fit; that is the fault of fork_2's guard, which estimated two to four times a call's cost
     and bought nothing by it (phase 2 study, 6.2).
   - **A kind M0 did not see** (the gate, the swap, the chain reader) takes the cart judgment's figure for its
     model until it is measured.
   - *What the test cannot show:* the calls after the first refused one. Judge 2 repeats it on the build.
2a. **Room for the loop.** The heavy model plans only if, after the plan's estimate, what is left covers the
   loop's allowance for the request's number of goals and one light cart judgment. Otherwise the light model
   plans, as the plan's chain already allows (X 15693).
   - ***Corrected on December 14, 15:30 UTC: this rule's premise is wrong, and v0 carries the fault.*** The
     chain allows the light model to plan, but at the source's settings that call returns nothing: in v0's judge
     runs 11 of 13 plans by the light model stopped at 8,000 tokens of reasoning with no answer, after 36 seconds
     each. On requests of four goals and more, and on some of three, v0 therefore runs without a plan. The
     review, its evidence and what the next version should hold instead are in
     [`fork3-v0-review.md`](fork3-v0-review.md). The figures below describe v0 as built.
   - **The figures** (90th percentiles of 3.10):

     | Goals | The plan's estimate | The loop's allowance | The heavy model plans while the episode has spent at most |
     |---|---|---|---|
     | 1 | $0.0108 | $0.0068 | $0.0306 |
     | 2 | $0.0158 | $0.0071 | $0.0253 |
     | 3 | $0.0202 | $0.0179 | $0.0101 |
     | 4 | $0.0268 | $0.0148 | $0.0066 |
     | 5 and more | $0.0353 | $0.0290 | never |

   - At three, four and five goals each figure is the largest value of a small group (9, 6 and 5 baskets), which
     is why the loop's allowance at four goals stands below the one at three.
   - **What that does** on the measured episodes: the heavy model plans at one and two goals always, at three
     goals in all but a run's first episode, and at four and five goals never.
   - **Four goals is at the margin** (3.10): the loop fitted behind the heavy model's plan in six baskets of six.
     The rule gives the plan to the light model there because the figures fixed before the run say so, not
     because a loop was seen to starve. Judge 4 reads those six baskets with the model that planned.
   - **Above five goals nothing is measured**; the five-goal figures stand in.
   - *State:* that the rule is needed follows from measured costs: without it the guard would have cut the loop
     in 3 to 7 of 11 long baskets. What a plan by the light model costs in passes is not known: judge 4 asks it.
   - **What gives way at two and three goals** is the heavy cart judgment, which comes last: the light model
     judges, as it does in XING v2 above $0.05. Whether the plan should give way instead is a test after v0
     (section 8.2).
3. **A call not made for cost is not a failed call.** In XING v2 a `think` that returns nothing means the
   provider failed, and three places then wait or count towards giving up: the loop's misses with their
   ten-second waits (X 12408-12416), the interviewer's failure pauses and its key-stop count (X 13826-13832), and
   the retries of the request reading (X 5706-5708). A call the guard did not admit must reach none of them. This
   is the fault that makes fork_2 v17 leave long tasks with steps unused (study, section 6.3). What each caller
   does instead:

   | Caller | When its call is not admitted |
   |---|---|
   | A loop turn | the loop ends at once and the wrap-up runs, which is code and the gate |
   | A heavy model in a chain | the chain's light model is tried, as the chains already do |
   | The cart judgment, no model admitted | the checkout goes on the code checks, as it does today when `judges()` is empty (X 9658) |
   | The question plan | the light model; failing that, the lanes come from the key table alone |
   | A message to the shopper | sent only if the reading of its reply is admitted, so a reply is never left unread |
   | The decline review, the alternates, the chain reader, the swap | skipped; the code orders that need no model still run (`_v16_rescue`, `_v18_complete`) |

4. **A reserve for the ending, only where an ending needs one.** M0 called the gate in none of 142 episodes and
   read a store note in two ($0.0005 at most). A reserve held back in every episode would take room from calls
   that are made, for the sake of calls that are not.
   - **It is held only when the request reading lists a step due at a stage**, which is the gate's own condition
     (X 8858-8860): three rounds, each at the light cart judgment's figure ($0.0007) until a world with such
     steps measures the gate. A round that asks the heavy model first (X 8871) is checked like any heavy call.
   - **The one reading of a store note after a refused checkout is optional**: when it is not admitted, the
     wrap-up goes on in code.
   - The ending's own calls are checked against the whole ceiling.
5. **A heavy review's verdict is not undone by a light one.** Under a ceiling the judgment of a swapped cart can
   fall to the light model, and in the source's design that turned a right verdict round (phase 1 plan, 4.3;
   XING v2 has no protection either: study, section 5.5). A cart that is exactly the listing a heavy review named
   as better is not judged again by the light model while nothing has changed; a cart that a heavy review
   rejected with a better listing named is held once more when it comes back unchanged. **The rule enters**: M0
   holds five episodes with a second heavy judgment, and at $0.0489 four of them would fall to the light model
   (3.5). *State:* supported in direction. In all five the second judgment approved the listing the first had
   named, and the heavy model overturned each of the three rejections by the light model that it reviewed. Five
   and three are small numbers; judge 3 reads those tasks one by one.
6. **Key refusals read as the validator reads them** (run-cost rule 4). The buyer engine reads the status of a
   failed call, as the interviewer does (X 13816-13819), instead of folding it into 502 (X 5559-5562). A 403
   "key limit exceeded", or a 402 "insufficient credits" or "requires more credits" without "can only afford",
   ends model use and the episode is wrapped up in code. A "can only afford" refusal gets one retry with fewer
   tokens, in both engines; today the interviewer reads it as a spent key.
7. **What stays as it is**: the models of every chain and their reasoning settings, every prompt, the order of
   calls, the 60 calls and 42 turns, the clocks.

### 6.3 What F1 is not

- **It is not a way to spend less on short tasks.** A one-item episode costs $0.017 at the median, and at
  $0.0489 the guard would have touched 11 of 120 of them: a heavy decline review in six, which changed no outcome
  in M0, and a heavy cart judgment in five (3.5).
- **It is not free on baskets.** It would have touched 7 of 22, each at the heavy cart judgment, and one of
  those judgments had caught a wrong cart.
- **It does not make a long task cheap.** It decides what a long task gives up, which rule 2a states and judge 4
  measures.

## 7. Judges of v0

| | Judge | What it asks | Cost |
|---|---|---|---|
| 1 | **Static** | untouched units equal the source's by syntax tree; size under 900,000; no docstring; no unit unreached; the fork rules' binding checks (source public first; no function or prompt paragraph shared with an unpublished agent of ours, fork_2 and the six included; no identity; no `exec`, `eval` or packing) | none |
| 2 | **The guard, offline** | on M0's own call logs, with the build's own figures ([`scripts/spend_by_kind.py`](scripts/spend_by_kind.py), parts 7 and 8, is the instrument): which calls the guard would not have admitted, and in which episodes. No episode of M0 may end above the ceiling by more than one call's estimate | none |
| 3 | **Paired on the matrix** | v0 against XING v2 unmodified on the cells and seed of M0: no episode above the ceiling; no cell lower at z ≤ −2 and not lower over all cells at z ≤ −2; baskets read apart; the 18 episodes of 3.5, the five with a second judgment and the basket whose wrong cart the heavy model caught read one by one | v0 only, 142 episodes, about $3 (XING v2's side is M0); needs approval |
| 4 | **Long tasks** | v0 against XING v2 on baskets of four and five goals, the only long tasks the cell runner has: which model planned; the loop must end by the wrap-up, never by waiting; steps left, spend and goals correct at the end | v0 only, 11 baskets, under $1 (XING v2's side is measured: 3.10, 3 baskets complete and 37 goals of 49); needs approval |
| 5 | **In the race, registered before it** | v0 against XING v2 in the same race: in total; in the worst world; by budget; by number of items; episodes the validator stopped, which must be none | none |

- **What judge 3 cannot show**: the matrix did not predict fork_2's race results, and its tasks are short. It is
  asked only whether the guard does harm where it should do nothing. On this matrix XING v2 itself stands only 5
  to 7 passes of 120 above our line at one seed (3.7), so a small loss here says little about the race either
  way.
- **A paired difference under about 18 passes of 480 in one run is not a finding** (phase 2 study, 6.5).

## 8. Measurements and tests still open

### 8.1 Baskets of four and five goals: done (approved by the user on December 14, about 07:10 UTC; run 07:13 to 07:25; result in 3.10)

- **What:** XING v2 unmodified on cells K4 and K5 at seed 0, with the instrument of M0: 6 and 5 baskets, **11
  episodes, about $0.9** (XING v2's own limit is $0.082 an episode).
- **Why it is not covered by the approval of M0:** the approval was asked and given for the six cells of the
  phase 1 matrix; K4 and K5 are not among them.
- **What is read:** the plan's cost at four and five goals, against the slope of 3.3; the loop's spend; what ends
  the loop (money, steps or the clock); the spend before the first cart judgment; goals correct.
- **What it decides:** the plan's figure and the loop's allowance in rule 2a for four goals and more. If the plan
  costs what the slope says, the light model plans from four goals on.
- **Beside it, for nothing:** the other session's runs of the v18 reference on the same cells, under $0.0377 and
  under $0.0489, at four seeds. At seed 0 they completed 1 of 6 and 0 to 1 of 5 baskets.
- **Fixed before the run** (07:12 UTC, commit `a85fb70f1`; headroom read at 07:12: the account's credit $33.61,
  no other paid run in flight):
  - *The sum of rule 2a at n goals* is the 90th percentile of the request reading, of the plan and of the loop's
    spend at n goals, and $0.0007 for a light cart judgment. **The heavy model plans at n goals when the sum is
    within $0.0489; otherwise the light model does.** With 6 and 5 baskets a 90th percentile is the largest
    value but one and the largest; the medians are reported beside them.
  - *What ended an episode's loop* is read from four figures at its end: money (the spend when the last loop
    turn started, against the source's $0.07), steps (the world's limit less the calls made), the clock (wall
    seconds, against the source's 200 and 255), and whether the episode ordered or declined of itself.
  - *Whole episodes only*, as in M0. Outputs go to `/work/_tensor/oro/local-runs/wesley-2026-12-14/m0-long/`,
    apart from M0's stage, whose registered reading is not re-read with them.
- **Run and read**: $0.68 for 11 baskets. The light model plans at four and at five goals; four is at the margin
  (3.10). One word of the registration did not match the script: it called the 90th percentile of six values the
  largest but one, and the script takes the largest. Both are reported, and they give the same verdict.

### 8.2 After v0

- **Which heavy call gives way at two and three goals.** v0 keeps the plan on the heavy model and lets the cart
  judgment fall to the light one. The other order (the light model plans, the heavy model judges) is an arm of
  v0 on K2 and K3, read on baskets complete. It is run only if judge 3 shows v0 below XING v2 on baskets.
- **The same question at four goals, the other way round.** v0 gives the plan to the light model there. If judge
  4 shows v0 below XING v2 on the six baskets of four goals, the arm is the heavy model's plan with the light
  model's judgment, which fitted in six of six.
- **F2**, the partner for the hinted property at a budget of three or four. *State:* supported in direction, not
  verified (study, section 8.3). M0 adds one reading in the same direction and inside chance: XING v2 heard 13
  of 32 held-back needs at a budget of three, the v18 reference 17. *Test:* the hearing cells of the phase 2
  study at a budget of three (seven tasks that hold a need back; a plain, a confused and a pacing shopper), XING
  v2 with and without the change, staged as M0 was. It enters a version only if needs heard rise and passes do
  not fall.
- **The heavy decline review.** In M0 it cost $0.017 to $0.029 a call and changed no outcome in seven calls, all
  on tasks whose right ending is no purchase. Two tasks cannot say it is worthless, so v0 changes nothing about
  it: the guard refuses it only when it does not fit. Its worth needs tasks that end in a purchase after a
  review, which this matrix lacks.
- **The total net** (`_v21_total_net`): a look at the 13 runs of race 52 in which it told a total nobody owed,
  before any change.
- **Schema unions; a pick rule and a budget for each item**: written anew when a world shows the need.

## 9. Order of work

Times in UTC. Fork builds are Kevin's (AGENTS.md, the handover); this session supplies the instruments, the
measurements and the registrations, and reviews the build.

| When | What | Who |
|---|---|---|
| December 14, 06:32 to 06:55 | M0, stages 0 and 1: done. The ceiling is $0.0489; the figures for the guard are in 3.6 | this session |
| December 14, 07:13 to 07:25 | the measurement of 8.1: done. Rule 2a's figures for four and five goals are in 3.10 and 6.2 | this session |
| December 14 | the selector's record and `forks/fork_3/` with its README (provenance, the study's strengths and weaknesses, the decisions) | Kevin |
| December 14 | the build of v0: F0, F1, F3; judges 1 and 2 | Kevin; this session reviews |
| December 14 to 15 | judges 3 and 4 (paid, about $4 together, on approval); the race readout registered | this session |
| December 15, before about 16:00 | the hotkey decided by the user after the build (ridge/hot1 foreseen), with the checks of "Submission wallet and hotkey": the coldkey's other lines, registration, cooldown, `can_submit`, the inference provider connected and set as default; staging by hash; submission | the user; the submitting session |
| December 15, 19:00 | race 55's qualifying closes | |
| December 16, about 04:00 | race 55's bodies are public; the registered readout | this session |

- **Race 54** (qualifying closes December 14, 19:00): no fork build can be measured by then. Whether v18 enters it
  is the user's decision.
- **If race 55 is missed**, nothing in the plan changes but the dates: a version submitted later starts with the
  same two seeds.

## 10. What would change this plan

- **Judge 3 shows harm**: the guard's estimates are the first suspect, then rule 2a's allowances, then the order
  in which the heavy calls give way (section 8.2). The level is at the top of what the run-cost rules allow a
  fork; above it there is only the user's decision.
- **Judge 4 shows that a plan by the light model loses long baskets**: at four goals the other split is tried
  (section 8.2). At five goals no split of $0.0489 keeps the heavy model's plan and a whole loop, and a loss there
  is a finding for the user with its figures, not a thing to tune.
- **XING's author releases a new version** that repairs the cost: the fork is rebased on it only if it is public,
  and F1 is then measured against it.
- **The anchor rises with forks of XING v2**: the plan is the same, and the cut decides whether a version at XING
  v2's level is carried; the readout of judge 5 will show it.
