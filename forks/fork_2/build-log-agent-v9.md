# fork_2 `agent_v9.py`: build log

Kept by Kevin's session under the [agent_v9 plan](update-plan-agent-v9-2026-12-11.md). The working source `agent.py`
starts from v8's bytes (`1dab23ef…`). v8 is in race 51 as `train` version 2.

**Spend.** The user raised D-F2-1 by $2.00 to $11.00 with the plan's confirmation. Spend is $8.6997 (including the
Q6 trace, run52), leaving $2.3003 at the start. Paid runs fall under the user's standing approval of the paid
evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run53-f2v0-subject-replica | 16:46-17:02 | I1 calibration: v0 (`agent_v0.py`, `7c605e8d…`) on the subject-shopper replica, build `a536f74f4` | 747,005 | $0.4154 | 25/30; held-back revealed 6/8 |
| run53-f2v8-subject-replica | 16:46-17:03 | I1 calibration: v8 (`agent_v8.py`, `1dab23ef…`), same replica and build | 799,695 | $0.3933 | 26/30; held-back revealed 3/8; loses all three held-back tasks |
| run53-f2v6-subject-replica | 16:46-17:04 | New baseline: v6 (`agent_v6.py`, `2b0bde15…`), same replica and build | 796,696 | $0.4044 | 27/30; held-back revealed 5/8 |

Command for each (run in parallel, `$v` in 0, 8, 6; the key file is passed by path):
`python3 -I forks/fork_2/replica_eval.py --out forks/fork_2/eval/run53-f2v$v-subject-replica --slots X0 --build
a536f74f4 --path X0=forks/fork_2/agent_v$v.py --artifact X0=<sha256> --key-file <key file> --limit-usd 0.75
--workers 1 --per-episode-calls 120 --store-variants subject_shopper`.

**Spend after run53.** $9.9128 of $11.00 ($1.2131 for the three runs), leaving $1.0872.

## I1 calibration (plan section 1, judge 3)

The judge: one run each of v0 and v8 on the new replica must rank them as the real qualifying did (v0 0.9333 over
v8 0.8834), with v8's three held-back losses reproduced.

| Measure | v0 | v8 | v6 | Real qualifying |
|---|---|---|---|---|
| Correct of 30 | 25 | 26 | 27 | v0 28 and 28; v8 26 and 27 |
| Held-back properties revealed (`checks/held_back_reveals.py`) | 6/8 | 3/8 | 5/8 | — |
| The three held-back tasks (`t-0040fbe66b`, `t-20fcb00ff0`, `t-6fd2a792df`) | 3 won | 3 lost | 1 won | v0 won all three; v8 lost all three |

On the old replica the same reveal count was v0 (run22) 6/8, v8 (run48) 4/8 and v6 (run44) 6/8, and v8 lost only
the cola (`t-6fd2a792df`).

**Verdict: partly met.**
- **Met.** v8's three held-back losses are reproduced, and v0 wins all three. The interview measure ranks v0 above v8
  (6/8 against 3/8). On the old replica v8 lost one of the three.
- **Not met.** The correct count ranks v8 one task above v0. The plan's judge was underpowered for this: the real gap
  is 1.5 tasks and one run's spread is about 1.6 tasks (binomial, p near 0.9, n 30).
- **v0's four losses that the real qualifying did not show**, read from the traces:
  - `t-4c419a2ae3` (shirt, style held back) is an interview loss under the rule. This run's plan put "sleeves" first
    and "style" second, and the decoy in front blocked it. The record's rate for a second-named held-back property
    is 46%. In run22, v0's plan put "style" first.
  - `t-b47de9595e` and `t-e622afe641` (sweaters) revealed nothing in either replica. The difference is in the listing
    chosen, not in the interview.
  - `t-3254025544` (cola, packaging type: cans) is revealed in this run and still lost. Both v0 and v8 bought
    `p-49ac068a9d5b`, a single can that does not state the pack type; the record labels it `request_not_met` in 70
    real episodes. The store is the same as before (`subject_shopper` changes only the shopper's replies), so this is
    selection noise.
- **What follows.** The replica is used for what it was built to judge, the interview. Section 2's choices and the
  smoke's section-2 reading use the held-back reveal count. The correct count stays a no-regression reading against
  the three runs above. A second calibration pair (about $0.81) does not fit the balance with the HEAR probe and the
  smoke, so it is not run.

## Plan items and their state

| Item | State |
|---|---|
