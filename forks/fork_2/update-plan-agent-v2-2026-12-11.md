# fork_2 update plan: `agent_v2.py` (confirmed)

**Status.** Rewritten on December 11, 2026, about 02:10 UTC, at the user's instruction after race 50 ("v1 is not
submitted. Carry out an exact analysis of the failed problems and prepare a v2 update plan that removes the root
causes", translated). It replaces the earlier drafts of this file, whose analysis it keeps and corrects. The user confirmed
it on December 11, 2026 ("The v2 update plan is confirmed. Proceed step by step", translated).

**Builder and author.** Kevin's session.

**Version names.**
- v0 (`agent_v0.py`) is `train` v1. It was eliminated in race 50.
- v1 (`agent_v1.py`, `a98e7064…`) is frozen and **not submitted** (user decision after race 50).
- This plan builds `agent_v2.py`, which becomes `train` v2 if submitted.

**Scope.** Similarity stays excluded; the gate and the wallet and hotkey check handle it at submission.

**Evidence.** [analysis/phase0-race-process-2026-12-11.md](analysis/phase0-race-process-2026-12-11.md) holds the
analysis. [build-log-agent-v2.md](build-log-agent-v2.md) holds the paid probes. The tools are in
[analysis/tools/](analysis/tools/).

## 1. Method (binding)

Updates come from exactly explained root causes, not from removing symptoms (AGENTS.md "Standing development
guidelines"; the user's instruction of December 11).
- **Before code.** Each package states the failure stage, the mechanism, the wrong assumption in our code and the
  general change.
- **Test within tasks.** A candidate cause is tested by comparing episodes of the same task. A per-message association
  is not enough: two candidates (P1, P4) were withdrawn on that test.
- **Judge on the whole task set.** Changes are judged on store variants too, never framed as "make these tasks pass".
- **Rank by race score.** Qualifying is a must-pass condition.

The build rules hold:
- the $0.0377 run-cost ceiling with its pre-call check, and key refusals read as the validator reads them;
- no explanatory text, no identity strings, under 900,000 bytes;
- no code from other lines;
- version files with records;
- paid runs under D-F2-1;
- nothing from the practice world copied into the agent, and no grader reimplementation (D44).

## 2. What failed, exactly

### 2.1 Race 50 (completed 01:40 UTC on December 11)

| Version | Raw | Rank | Delta to anchor 0.3776 | State |
|---|---|---|---|---|
| `train` v1 (v0) | 0.3389 | 108 of 171 | -0.0387 | eliminated |
| `sasu_v8` (the source) | 0.3778 | 32 of 171 | +0.0002 | active |
| `cruz` v2 (fork_1 v8) | 0.1389 | 167 of 171 | -0.2387 | eliminated |

**The rules, as documented.**
- **Elimination.** ORO's evaluation lifecycle: "the bottom 65 percent by raw race score are excluded from future
  races", the incumbent and winner exempt. A version must finish in the top 35% by raw score: in race 50 about rank
  60 of 171. `sasu_v8` was rank 32.
- **The Overall score.** The mean of the last three races, with a race not run counted as 0.02 below that race's
  field baseline (the top-half average).
- **The qualifying threshold** is published per race; race 51's is 0.55.

**Not yet known.** Race 50's episode details are not yet released. A watcher harvests them when they are. Two
questions are open until then:
- why `train` v1 scored 3.9 points below its own source in the same race (7 of 180 episodes, about one standard
  deviation);
- what `train` v1's failure classes were.

### 2.2 The race's first failure class: why it happens (race 49, practice world)

- **The class is set by the task.** In race 49, 37 of 88 tasks had every placed order missed on process, and every
  agent missed 60-66% of its orders (`sasu_v8` 64%).
- **The label follows the order, except where the dialogue differs.** 233 of 256 repeated orders always got one
  label. Where identical orders got different labels, 66 of 90 process misses had missed a held-back requirement,
  and 151 of 168 other labels had heard every one.

**The mechanism.** It was read in the practice world's code (D44) and is consistent with every race-49 measurement:
- **The subject list.** Each task's shopper holds a list of subjects: held-back properties ("points") and decoys.
- **One subject per message.** Each message is classified to one subject, the first listed one it asks about.
- **The replies.**
  - A point gets its reveal reply and is logged as asked.
  - A decoy or no subject gets a no-preference reply.
  - A message no classifier can label gets a confused reply.
  - Race shoppers also refuse stacked questions with a pacing reply.
- **The race checks the log.** An order placed without every point asked is `process_requirement_missed`, whatever
  was bought.
- **The request signals the points.** Five of the six practice tasks with points carry an oblique sentence that
  points at them, for example "my sister reads every tag" before a held-back material.

**The numbers behind it (race 49):**
- **A held-back property is revealed:**
  - 83% of the time when asked alone;
  - 36% as the first of several;
  - 10% after another held-back property.
- **Orders on the same task:**
  - asking every held-back property alone had 23 points fewer process misses than asking some only inside stacked
    questions;
  - asking every one at all had 32 points fewer than not.
- **Why the whole field fails some tasks.** Clean tasks are mostly tasks with nothing held back (15 of 18).
  Near-universal tasks are mostly several-item tasks (42 of 45) with two to four messages, and in 23 of them no agent
  ever asked a point first in a message.

### 2.3 Where our line fails it

These are `sasu_v8`'s 84 placed orders on race-49 tasks with a held-back requirement. v1 has the same interview.
- 38 never asked some point;
- 35 asked some only inside stacked questions;
- 11 asked every one alone.

**The same mechanism explains v1's own paid failures:**
- **Cola (`t-6fd2a792df`), run25.** v1 asked "What flavor or pack size …?": flavor came first and the held-back pack
  type was lost. In run27 it asked "What pack size, capacity or flavor …?" and the pack type was revealed.
- **Basket 1, run26 and run28: four held-back needs, none asked.** The three messages went to power consumption,
  flavor and seats:
  - for the router, the planner took the reason for a stated requirement ("it'll run off a power bank", explaining
    5V) as a hint;
  - for the cola, it took "I'd like a cola" as a hint;
  - the held-back properties were at positions 2 to 7 of its plan.
- **The practice probe (probe02).** On six practice tasks with known points, v1 asked 5 of 8 points first in a
  question.
  - It lost a second point in the same question (`t-82a9890683`).
  - It tied the hint "with my feet in plenty of them" to the decoy toe shape and spent two messages on decoys
    (`t-559c052a99`).
  - It never asked a point that had no hint (`t-a6d85e34f3`).
  - It sent raw store keys such as "fa pattern".

### 2.4 The wrong assumptions in v1's code

1. **"A stacked question gets an answer per property."** The interview asks two properties per question, three in its
   last message and four once widened (`list_pair`, `list_last`, `list_wide`). The shopper answers one subject per
   message.
2. **"Any sentence near a property is a hint, and the closest attribute is the property."**
   - The plan prompt asks for properties with hints but does not separate a hint from the reason for a stated
     requirement.
   - It does not ask which property a hint sentence actually concerns.
   - The lane order then spreads messages over items before it uses the hints.
3. **"Store keys are fit to show the shopper."** Raw keys ("fa pattern", "fa general styles") go into questions.

### 2.5 Candidates tested and withdrawn

| Candidate | Test | Verdict |
|---|---|---|
| P1: a confused reply should be asked again | Within tasks it did not help: every held requirement heard in 7% against 29%, process misses +0 points | Withdrawn |
| P4: re-telling a changed order total | v1 already does it while a message remains; the rest needs a reserved message the questions need more | Withdrawn |
| Attribute coverage as the predictor of points | `sasu_v8` already asks the high-coverage points; it misses the less common ones | No gain |
| The residual of identical dialogues with different labels (`t-81a409d2cc`) | Something per run not visible in public data | No package |

## 3. Root causes and v2 packages

| Rank | Root cause | Package | General change | Measured by |
|---|---|---|---|---|
| **1** | **RC1, wrong assumption 1: the plan's next properties go together** (corrected on race 50: the position matters, not the width) | **A'. A distinct lead in every message** (A, one property per question, withdrawn) | Every question leads with the best property not yet asked; the rest of the question takes properties ranked below the leads still to come. Width rules, the switch to single questions after a pacing reply, and one property per item when messages are short stay. | Race-shaped check with race-49 and race-50 calibrations; qualifying reach unchanged |
| **2** | **RC1, wrong assumption 2: hints** | **B. Points first, from the request's hints** | The plan reads the request's hint sentences as hints about a property the shopper has not stated. It is told what a hint is not: the reason for a stated requirement, or the product's name. For each hint it names the property the sentence concerns. Hinted properties are asked first, one per message, before properties without a hint. The message budget goes to hinted properties of any item before an unhinted property of another item. | Planner probe on the 13 requests with known points (6 practice tasks with 8 points, 7 qualifying tasks with 8 hidden needs): points asked alone, against v1 |
| 3 | RC1, wrong assumption 3: raw keys | **C. Plain property names** | A question uses the property's plain words; a key that is not plain words ("fa pattern") is not sent as it is. | Offline check of question texts |
| (explained) | Race 50: `train` v1 3.9 points below `sasu_v8` | **D: no package** | Paired comparison (analysis, section 7f): dialogue -4 (one property per item in several-item tasks; race 49 and 50 disagree on it, no change), ending -4. The ending stage has no mechanism of its own (section 7g). Four of the six lost episodes are RC1, and A' covers one of them directly. Two are single episodes the public record cannot explain; the reply reader, the checkout check and v1's near hold were tested on them and ruled out. Events, declines and dropped listings go the same way for `train` v1 and `sasu_v8`. | Phase 0 |

**Why A became A'.** With a corrected reply reader and race 50, a point asked first in a stacked question does
nearly as well as asked alone (within tasks -7 and -3 points), while a point asked later loses 25 points in both races.
A, one property per question, gained only where shoppers refuse stacked questions and lost qualifying reach. A' keeps
the stacked questions and fixes the position (build log, "Package A withdrawn").

**What is not changed.** v1's packages 1-7 stay. The finishing, reading and decline code is not touched by A-C.

## 4. Phases

### Phase 0: race 50 (when its details are released)

- Harvest race 50: `train` v1, `sasu_v8`, `cruz` v2, and ranks 1-10, 20 and 40. A watcher polls every ten minutes.
- Run `race_process_probe.py` and `race_order_probe.py` with `train`, `sasu_v8` and `cruz` named.
- **The paired comparison.** `train` v1 against `sasu_v8`, task by task: same task, two runs each. Find the tasks
  where they differ and read why, at the decision stage that differs.
- **Outcome.** An exact account of `train` v1's failures, and package D if a root cause in our packages P-A to P-O2
  is found. **Done:** the account is in the analysis, sections 7f and 7g. No package D (see section 3).

### Phase 1: the mechanism-faithful check and the planner measurement (before any code)

- **New offline check `checks/race_shopper.py`, built on the mechanism.**
  - Task material: the 13 requests whose points are known (16 points), plus their decoys where known (practice) and
    stated requirements.
  - The shopper classifies each message to one subject, the first listed it asks about.
  - Points get reveal replies, decoys and unlisted properties no-preference replies.
  - Pacing refusals of stacked questions, and confused replies, come at race-49 rates.
  - Pass: every point revealed within the message limit.
  - The question-making model calls are replayed from recorded probe outputs, so the check is offline and repeatable.
- **Planner probe, v1 against the v2 candidate,** on the same 13 requests. Paid: about $0.01 per request and run.

### Phase 2: build `agent_v2.py`

- Packages A, B and C in fork_2's own structure, with thin hooks, each with its cause written beside it in the build
  log. Package D only if Phase 0 shows its cause.

### Phase 3: gates

1. Build gate: size, `agent_main`, security, identity, explanatory text, cost and refusal rules.
2. **`race_shopper.py`.** v2 reveals more points than v1, with no new loss.
3. The existing checks are identical to their baselines, or each changed output is adjudicated.
4. **Paid no-regression guards.**
   - R20 replica: at least 27/30, with no new contradicted order.
   - Four-goal baskets: not below v1's 20/24 goals and 4 complete.
   - The interview's qualifying reach: the replica's hidden needs heard, not below v1's.
5. **Cost.** Every episode within the ceiling; the projected key total at or below 80% of the cap.
6. **Freeze.** `build_fork.py --freeze` as `agent_v2.py`.

### Phase 4: submission

- **The bar.** A version stays only in the top 35% by raw race score. It is proposed only when the evidence supports
  a race score at least at `sasu_v8`'s level (race 50: 0.3778, rank 32).
- **The check.** Wallet and hotkey check for `emerald`/`hot2`.
- **Decision.** The author decides, and the user uploads.

**Schedule (target, UTC).**

| When | Step |
|---|---|
| December 11, on release | Phase 0 |
| December 11, morning | Phase 1: the check and the planner measurement |
| December 11, afternoon | Phase 2 and Phase 3 |
| Race 52 qualifying (about 19:00 UTC on December 12) | Earliest realistic submission. Race 51 (19:00 UTC today) only if every gate has passed and the user chooses it. |

## 5. Budget

- D-F2-1 is $5. At the plan's confirmation $1.7345 was spent. Now $4.0678 is spent, leaving **$0.93** (build log).
- **Planned:**
  - planner probes, about $0.30;
  - two R20 replica runs, about $0.85;
  - two basket runs, about $0.26.
- **Total about $1.4.** Every run is recorded in the build log.

## 6. fork_1

`cruz` v2 (fork_1 v8) scored 0.1389. Under D41 (0.12 to 0.17): at most one more cycle, only on a cause already solved
and measured in fork_2. RC1 is common to both lines (`cruz`: 85% of placed orders missed on process). Once packages
A-C are measured in fork_2, fork_1 may re-implement them in its own structure; nothing is copied.

## 7. What this plan does not do

- No package before its cause is explained and tested within tasks.
- No change for the residual of identical dialogues with different labels.
- No grading from the practice world and nothing from its code in the agent.
- No change to `agent_v0.py`, `agent_v1.py` or their records.
