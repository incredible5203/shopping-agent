# Briefing for Kevin: rule 3's per-episode spend guard on multi-item tasks

For: Kevin, as owner of AGENTS.md "Run cost and key refusals". From the fork session, December 10, 2026, at the
user's request. State at 09:20 UTC. The user will confirm the reading of rule 3 with you.

## 1. The question

Rule 3 says: "A per-episode spend guard is based on the cap minus the validator's share, so that rule 1 holds over
the run's task count."

fork_1 v5 implements the strictest reading:
- **Formula:** every episode gets the same guard, so that even if every task spent its full guard, the run would
  stay at 80% of the cap: `(0.8 × cap − share × n) / n`.
- **Value:** an agent cannot tell qualifying from the race, so it takes the smaller of the two, **$0.0377**
  (qualifying $0.0466).
- **Share:** the validator's share is AGENTS.md's conservative $0.0067 per task.

Measured, this guard cuts four-item tasks short, and those are where the race is won (section 2). **Does rule 3
require this worst-case 80% guarantee, or may the guard guarantee the hard cap instead, with the 80% kept by rule 1's
projection from measured costs (section 3, option B)?**

## 2. What was measured (paid runs on the R20 replica, on the user's instruction)

**fork_1 v5** (frozen `agent_v5.py`, the strict guard and the rule-4 refusal reading):

| Run | Result | Cost per episode | The guard |
|---|---|---|---|
| run26, 30 qualifying goals | 19/30 | $0.0198 | Changed no verdict. Replaying the run's outputs on v4 diverges only at the last call of the two dearest episodes, with the same verdicts. |
| run27, six four-goal baskets | **0/6 complete, 13/24 goals** | $0.0389 | **Reached at the last model call in 5 of 6 episodes**, after 32-62 of 128 steps |

**fork_2** has not been rebased; its guards are $0.055 soft and $0.078 hard.
- **Four-goal baskets** (runs 11-15): 2-3 of 6 complete, 16-18/24 goals, mean $0.052 per episode. All 11 recent
  episodes are above $0.0377.
- **Where four-goal cost goes:** the final model cart check 45% (about $0.023 per call), the plan 29%, the planner
  loop 20%.
- **Single goals:** mean $0.022. 7 of 60 are above $0.0377, crossing it about 18 s before the end.

**Race 48's mix** (`sasu_v8`'s 90 episodes): 30 one-item, 19 two-item, 25 three-item and 16 four-item tasks.

The strict guard is the cost of the worst case in which every task spends its full guard. In practice it binds
only on the large tasks, where steps and checks matter most, and leaves unused budget on the small ones.

## 3. Options

| | Guard per episode | Guaranteed in any task mix | 80% of the cap | Large tasks |
|---|---|---|---|---|
| **A. Current reading** | 80% bound, $0.0377 | Run at most $4.00 of $5 | Guaranteed by the guard | Cut short (run27) |
| **B. Hard-cap bound** | `(cap − share × n) / n`, smaller of the two runs: **$0.0489** (qualifying $0.060) | Run at most $5.00, so the cutoff never fires, even with `COST_CUTOFF_MODE=on` | Kept by rule 1's projection from measured costs, as rule 1 already requires of forks | 30% more room |
| C. Size-aware guard (a base plus a share per extra item) | Most room for large tasks | Needs an assumed task mix. An all-four-item race could pass the cap. | Depends on that assumption | Most room |

**Recommendation from the fork session: B.**
- Under B the guard prevents what can actually cost scores, the cutoff at the cap. The 80% margin stays a rule-1
  requirement, checked by the projection from measured costs before every submission.
- Current projections with the share are within 80%:
  - fork_1: $0.80 per 30 qualifying tasks;
  - fork_2: $0.88 per 30 qualifying tasks, and $2.93-3.89 of $4.00 for the race at race 48's mix.
- B does not need a task-mix assumption. C is not recommended, because it does.
- B alone does not fit fork_2's four-item episodes ($0.052 against $0.0489). The fork would still reduce their cost.
  The final check is the place to look.

## 4. What the forks do with the answer

| Answer | fork_1 | fork_2 |
|---|---|---|
| A stands | v5 as frozen. Large-task losses are accepted or engineered around. | Rebase to $0.0377 (soft about $0.0266), with the same expected losses on four-item tasks |
| B is allowed | v6 = v5 with the guard at $0.0489, then the same baskets again (paid, on the user's instruction) | Rebase to $0.0489, reduce the four-item check cost, measure on the same baskets |

Records: [`fork_1/README.md`](fork_1/README.md) (v5, run26, run27), [`fork_2/README.md`](fork_2/README.md) (run-cost
rules check, runs 11-15). The guard arithmetic uses AGENTS.md's share estimate. If the first sealed run calibrates the
share, the bounds move with it.
