# Finding F5 of the v18 review: the root cause

**Written.** December 14, 2026, 18:21 to 18:35 UTC, by Wesley's Claude session, on the user's instruction
("Analyse the root cause of defect F5"). No paid call was made; every figure comes from recorded runs, the fork's
source, the public validator's code (at its current head, `6b63d70`), the practice pack as decision D44 allows it
to be read, the provider's public price list, and the public bodies of races 49 to 53.

**For.** The user; Kevin's builder session.

**What F5 is** ([the v18 review](review_KevinClaude.md), finding F5). A note: since the ceiling was raised on the
user's decision of December 14, the worst case of a run of v18 is the validator's cap itself. The review measured
a projected run at 41% of the cap and a hard case at 96%.

Statements are marked **MEASURED** or **INFERRED**. Scripts are in [`scripts/`](scripts/), outputs in
[`out/`](out/).

## In brief

1. **F5 is not a fault of the code.** It is what one formula gives after one decision. Every episode gets the
   same line, a share of the cap divided by the run's tasks, less the validator's own share of a task. The
   decision raised the share of the cap from 80% to 100% for forks. Ninety episodes at the line and the
   validator's share are then $5.00, the cap.
2. **The root cause of the missing margin**: the run's limit is turned into a constant for one episode by
   arithmetic on four things an episode cannot see: how many tasks the run has, what the validator spends on
   the same key, how often a task is run, and what the key is charged without the agent being told. The 20%
   was the only allowance for an error in any of them.
3. **Checked one by one** (section 2):
   - the cap and the run's size hold in what can be seen;
   - **the validator's share has never been measured** (the two sealed runs sent no message to the shopper);
   - **one run a task is not what the validator does**: it runs an episode again after an environment fault, up
     to twice, on the same key;
   - the agent's count matched the bill to the cent on 23,259 calls, every one of them answered; a call that
     fails after it was billed is not counted.
4. **So "the worst case of a run equals the cap" is not exact either.** A re-run, or spend the agent does not
   see, puts the worst case above it. That is arithmetic, not expectation.
5. **Nothing measured puts v18 near the cap.** Its projected race run is 41% of it; with every task of three
   items or more at the line, 79%; the hard case 96%. Its source spends half as much again locally, limits an
   episode only once the money is spent, and was never stopped in ten race runs. The one agent the validator
   has stopped, XING v2 in race 53, spends three times what v18 does on a basket of three goals and checks no
   call beforehand.
6. **What a stop costs**: every episode still running scores nothing. XING v2 lost 16 and 9 of its 90.
7. **What is missing is a reading, not a rule.** No one has read what a live run of this line costs. It can be
   read at no cost: race 54's bodies for a stopped episode (the readout already registered), and the usage of
   the run keys on the miner's account, which also gives the validator's share.
8. **For the next update**: nothing to change in the agent. If the readings put a run near the cap, or the
   validator's share above its estimate, the line needs a stated reserve; section 6 gives what one costs. That
   is the user's decision.

## 1. Where the zero margin comes from (MEASURED in the source and the rules)

| | Value in v18 |
|---|---|
| `RUN_CAPS` | $2.00 for 30 tasks, $5.00 for 90 |
| `VALIDATOR_SHARE` | $0.0067 a task |
| `CAP_SHARE`; the light model's line | 1.0; $0.0489 |
| `HEAVY_SHARE`; the line for heavy calls | 0.8; $0.0377 |
| 90 episodes at the light line, and the validator's share | $4.40 + $0.60 = $5.00 |
| 30 episodes at the light line, and the validator's share | $1.47 + $0.20 = $1.67 of $2.00 |

- **The formula** (AGENTS.md, "Run cost and key refusals", rule 3): `(share × cap − 0.0067 × n) / n`, the
  smaller of the two caps' values, because an agent cannot tell qualifying from a race.
- **December 10**: the share is 0.8, on the user's rule that a run's key total stays within 80% of the cap. The
  line is $0.0377.
- **December 14**: the user allows forks "a ceiling up to what the validator's actual evaluation permits". The
  briefing's change D raises the line for the light model only; the builder records in AGENTS.md that the worst
  case of a run now equals the cap (`33b3e54a4`).
- **What the 20% had been**: $1.00 of a race run, for everything the formula takes as a constant.

## 2. What the statement assumes, and what holds

| The formula takes for granted | What it rests on | State |
|---|---|---|
| The cap of a race run is $5.00 | ORO's page on inference providers (read December 10). The validator's budget is what the run key had left at its start (`key_spend_budget`) | **Holds as far as it can be seen.** The cutoff has fired for one agent in five races, near the end of its runs (section 4) |
| A run has 90 tasks | Observed | **MEASURED**: 90 tasks an agent and validator in each of races 49 to 53. An episode cannot see the number |
| The validator spends at most $0.0067 a task on the key | An estimate of December 10 from one indirect comparison | **Never measured** (section 3) |
| A task is run once | Nothing | **Not so.** `rerun_environment_faults` runs an episode again after an environment fault, up to twice a task (`MAX_ENVIRONMENT_RERUNS = 2`), with the same key, as long as the key is not spent. How often is not public |
| The agent's count is what its calls are billed | The agent adds the cost each answered call reports. The validator's proxy forces that report onto every answer (`usage.include`) | **MEASURED locally**: $26.1695 counted and $26.1695 on the call records, 1,604 episodes, 23,259 calls, all answered. A call that fails after the provider billed it is not counted; none occurred |
| No episode ends above its line | The check before each call, on an upper estimate | **MEASURED**: none of v18's 656 episodes (the dearest $0.0427), nor any of the 6,056 episodes of eleven arms at their own lines |

- **The validator counts both spends on one budget** (`SessionRegistry.record_inference`: "the agent's and the
  validator's alike"), and every ten seconds adds what the provider has settled on the key beyond the reports.
- **The cutoff is on by default** since validator `6b63d70` of December 11.
- **Spend beyond the agent's count has been seen once**: in a sealed practice run of another line the key was
  charged $0.0019 more than the agent's calls came to (6%), with 16 failed calls and no message to the shopper
  ([`runs/x2-v2-sealed/report.json`](../practice-world/runs/x2-v2-sealed/report.json)). Its report notes that
  anything else using the key in that window is in the figure too.

## 3. The validator's share: never measured

**What it is (MEASURED in the public proxy and the practice pack).** Every message the agent sends is labelled by
the simulator's reader, on the miner's run key. The reader asks a decisions model first
(`typesafe/jev-1.13`), then three completion models in turn, each only when the one before gave no label; a call
may be retried twice. Grading calls no model. So the share grows with the messages an agent sends.

[`scripts/validator_share_bound.py`](scripts/validator_share_bound.py) ([out](out/validator_share_bound.out)):
the reader's prompt is 1,100 characters and the message, on all 30 practice tasks.

| A task of three messages | Cost |
|---|---|
| Every message through all three completion models, every retry | $0.0048 |
| One completion call a message | $0.0005 |
| The decisions model, one call a message as a rule | not on the public price list |
| What the formula assumes | $0.0067 |

- **INFERRED.** The assumption holds as long as a decision costs under a fifth of a cent ($0.0022). Nothing says
  it costs more; nothing measures it.
- **The one figure behind $0.0067**: another line's live qualifying runs cost $0.12 to $0.14 more for 30 tasks
  than its paid replica run, on other task draws
  ([the builder's note of December 10](../public-validator-77916de-impact-2026-12-10.md)). That is $0.004 to
  $0.005 a task, rounded up.
- **The rule asked for a calibration** "from the first sealed run". Both sealed runs on record sent no message
  to the shopper, so they measured nothing of it.

## 4. What v18 spends against the cap

[`scripts/run_cost_projection.py`](scripts/run_cost_projection.py) ([out](out/run_cost_projection.out)): v18's
656 recorded episodes by size of task, on the task sizes of each race, with the validator at $0.0067 a task.

| Case, on race 53's tasks (58 of 90 have three items or more) | Run total | Of the cap |
|---|---|---|
| Local means (MEASURED locally, INFERRED for a race) | $2.07 | 41% |
| Every episode at its size's 90th percentile | $3.14 | 63% |
| Every task of three items or more at the line | $3.93 | 79% |
| The same, every smaller task at the dearest episode recorded | $4.80 | 96% |
| Every episode at the line | $5.00 | 100% |

- **On the sizes of races 49 to 52** the first case is 40% to 41% and the third 60% to 72%.
- **A race costs more than the replica (INFERRED).** By the briefing's reading v17's loop ran out of money on
  about a quarter of its runs on long tasks in race 53 (27 early declines of 116), against 2 of its 568 local
  episodes. The third case allows for that on every long task at once.
- **The source spends more and was never stopped**
  ([`scripts/cost_by_arm.py`](scripts/cost_by_arm.py), [out](out/cost_by_arm.out);
  [`scripts/race_end_reasons.py`](scripts/race_end_reasons.py), [out](out/race49_53_end_reasons.out)).

| | The source at its own limits | v18 |
|---|---|---|
| The same 568 local episodes | $12.26 | $8.12 |
| A basket of three goals | $0.0351 | $0.0172 |
| The most an episode may spend | the loop stops once $0.078 is spent | $0.0489, checked before each call |
| Race runs stopped for budget, races 49 to 53 | 0 of 10 | (v17 and earlier: 0 of 8) |

- **The cap is real.** Of 16,920 harvested episodes in five races, 25 ended as `budget_exhausted`, all of XING
  v2 in race 53, under both validators. By the other session's measurement a basket of three goals costs XING v2
  $0.053, three times v18's, and it has no check before a call
  ([the study of XING v2](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), sections 4.7 and 5.1).

## 5. What a stop is

- **MEASURED in the validator's code.** When the counted spend reaches the budget, or a call is refused because
  the key is spent, the sandbox stops. Only episodes finished before that are scored; every other task of the
  run counts as zero. Re-runs are skipped.
- **MEASURED in race 53.** XING v2 lost 16 episodes under one validator and 9 under the other, each of them
  still running at the end of its run (27 steps or more made).
- **The stop comes without a warning the agent can use.** The validator's count can reach the budget before the
  provider refuses any call.

## 6. Root cause, the assumptions, and what follows

**The root cause.** A limit on a run is enforced by a line on an episode, because episodes cannot see each other.
The line is computed once, from constants that stand for what the run does: its tasks, the validator's spend, one
attempt a task, a complete count. The share of the cap that was left unused covered an error in any of them.
Change D spent that share on the loop's room. Nothing replaced it, and nothing was read to show whether it is
needed.

**The assumptions, by state.**

- **Not so**: "a task is run once".
- **Never measured**: "the validator spends at most $0.0067 a task".
- **True only while every call is answered**: "the agent's count is the bill".
- **Observed, not seen by the agent**: "a run has 90 tasks and $5.00".
- **Holds on every record**: "no episode ends above its line".

**What follows.**

1. **Read what a live run costs** (no paid run; numbers only, by whoever holds the miner account's key):
   - the usage of each run key of v18, if the account's key list keeps them: two qualifying runs and, after race
     54, two race runs; otherwise the account's usage before and after (for the qualifying runs the second
     reading has to come before race 54 starts, and the account also pays for the team's other line);
   - a qualifying run's total less the agent's own cost for 30 one-item tasks (about $0.39 at cell A's mean)
     is the validator's share for 90 messages;
   - the builder's record has the account at $981.80 used at 14:27 UTC, before v18's upload.
2. **Race 54's bodies** answer the registered reading D1: an episode of `train` that ended as
   `budget_exhausted` means the guarantee failed. `race_end_reasons.py 54=RAW --agents train` prints it.
3. **Then decide whether the line needs a reserve.** With `r` re-runs and a share `u` of unseen spend allowed
   for, the line is `cap / ((90 + r) × (1 + u)) − 0.0067`:

   | Reserve | The light model's line |
   |---|---|
   | None (v18) | $0.0489 |
   | Three re-runs and 2% | $0.0460 |
   | Five re-runs and 5% | $0.0434 |
   | The 80% of December 10 | $0.0377 |

   What the room between $0.0377 and $0.0489 buys was measured for the briefing at its two ends only (where the
   loop had run out of money, 49 goals of 78 against 27). A line between them is not measured.
4. **The rule's sentence** "the worst case of a run equals the cap" leaves out re-runs and unseen spend. That is
   the builder's file to amend.
5. **Nothing changes in the agent.** Its line, its check and its handling of a refused key are as the rule asks.

## 7. Limits

- **No public body carries a cost.** What a race run of this line costs is projected from local runs, and a
  race's tasks are longer than the replica's.
- **The validator's share is bounded here, not measured**, and the price of its first model is not public. The
  reader chain is the practice world's; a race world's pack is not public.
- **The validator's code is the public head.** What a validator runs, and whether its cutoff is on, is its
  operator's choice; race 53 shows two that had it on.
- **How often an episode is re-run is not public.** No harvested task appears twice for one agent and validator,
  because a re-run replaces the faulted episode.
- **The prices are the provider's public list of December 14, 2026.**

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/run_cost_projection.py`](scripts/run_cost_projection.py) | [`out/run_cost_projection.out`](out/run_cost_projection.out) | v18's cost by size of task; five cases on the sizes of races 49 to 53; the validator's share at three values |
| [`scripts/validator_share_bound.py`](scripts/validator_share_bound.py) | [`out/validator_share_bound.out`](out/validator_share_bound.out) | the reader chain of the practice pack and what its calls cost at public prices |
| [`scripts/spend_accounting.py`](scripts/spend_accounting.py) | [`out/spend_accounting.out`](out/spend_accounting.out) | the agents' own count against the cost on every call record, four sets of runs |
| [`scripts/cost_by_arm.py`](scripts/cost_by_arm.py) | [`out/cost_by_arm.out`](out/cost_by_arm.out) | the source's functions at its own limits, v17 and v18 on the same six cells |
| [`scripts/race_end_reasons.py`](scripts/race_end_reasons.py) | [`out/race49_53_end_reasons.out`](out/race49_53_end_reasons.out) | how the episodes of races 49 to 53 ended; runs stopped for budget |
