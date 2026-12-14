# fork_3 `agent_v2.py`: build log

Kept by Kevin's builder session.

**The instruction** (December 14, about 18:30 UTC, translated): "Proceed with the fork_3 v2 build and the paid runs of
judges 3 and 4."

**Why v2.** v1 carried the three lines of Wesley's
[v0 review](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-v0-review.md), section 6, and its judges showed two
things ([v1 build log](build-log-agent-v1.md)):
- **L1 brought the plan back.** With the heavy model planning whenever its own estimate fits, every plan call
  returned a plan.
- **L1 also starved the loop.** On the dearest long basket the heavy plan left too little money for the loop. Twice
  the loop was refused before any line was carted, and the basket was declined. Four and five goals came to 28 of
  49, against v0's 33 and XING v2's 37.

v2 is v0 with L2 and L3 only:
- rule 2a keeps the loop's room, as in v0;
- where the heavy plan does not fit, the light model plans at effort "low";
- the review's test showed that call returns a plan 20 of 20 times, within 18 seconds.

## The build

[`make_v2.py`](analysis/v2-build/make_v2.py) ([out](analysis/v2-build/out/make_v2.out)) reads v0's frozen bytes
(`agent_v0.py`, `45b23a83…`) and writes `forks/fork_3/agent.py`.

| | Change | Where |
|---|---|---|
| Rule 2a | **As in v0**: the heavy model plans only where its plan, the loop's allowance and one light cart judgment fit together | `_spend_fits`, unchanged |
| **L2** | Where the heavy plan does not fit, the light model plans at reasoning effort "low" (`PLAN_EFFORT`). Every other light call keeps the source's effort; the token floor stays at 8,000 | `KmAsk.call_model`, constant `PLAN_EFFORT` |
| **L3** | The cart that is exactly the listing a heavy review named is kept without another judgment only when the heavy cart judgment no longer fits; otherwise it is judged as in the source | `Cairn.check_cart` |

**The result.** **894,935 bytes, SHA-256 `0312074672dd236257be720c8bdc09a3deef134c6fa466c01f97ddca9c57abd1`.**
- Two units changed and none added or removed. At module level, `PLAN_EFFORT` is added.
- **Against v1** the only differences are L1's two: the clause in `_spend_fits` and `SPEND_LOOP`.

## Offline gates

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v2-build.json`](dist/gate-v2-build.json), all public agents) | **pass**; the worst unpublished values are 0.080 structural and 0.381 prompt |
| Originality ([source_similarity.out](analysis/v2-build/out/source_similarity.out)) | 32 substantive reachable changes, none unreached. Structural Jaccard 0.937 against XING v2, prompt 0.987 |
| Binding check 2 ([team_overlap_public.out](analysis/v2-build/out/team_overlap_public.out)) | **pass.** Every function and paragraph shared with fork_2 also occurs in a public agent |
| Fixtures ([guard_fixtures_v2.py](analysis/v2-build/guard_fixtures_v2.py), [out](analysis/v2-build/out/guard_fixtures_v2.out)) | **39 of 39**: v0's 35 with rule 5 restated, plus L2's effort and the heavy plan where the loop fits. On v0's bytes exactly the 2 fixtures of L2 and L3 fail ([out](analysis/v2-build/out/guard_fixtures_v2_on_v0.out)) |
| Judge 2 on M0's logs ([out](analysis/v2-build/out/judge2_guard_replay_v2.out)) | **pass**, and the output is identical to v0's after the header line, as it must be: v2 does not change what the guard admits. 29 episodes touched; the first refused call is the heavy plan in 12 (rule 2a), the heavy cart judgment in 11 and the heavy decline review in 6; the largest spend, followed to its first refused call, is $0.0052 under the ceiling |

## Judges 3 and 4: registered before the runs

**The runs.** v1's cells, store variants, seed 0 and run limits ($8.00 in all), with the runner
[`run_f3v2_cell.sh`](analysis/v2-build/run_f3v2_cell.sh). That is v1's runner with v2's file, commit, SHA-256 and arm
name.

**The paid ledger.** D-F3-v2: at most $6, under the user's approval of December 14.

**A departure before the runs (19:10 UTC): lower run limits.**
- **The new limits:**
  - A, B, C, D: $1.00 each;
  - K2: $0.80;
  - K3: $0.60;
  - K4, K5: $0.50 each.
- **The total** is $6.40, against v1's $8.00. Each limit is still about 1.6 to 2 times v1's measured cost of the cell.
- **Why.** The evaluation account showed $8.33 left at 19:08 UTC.
  - Since 17:57 UTC it had lost $7.59, of which v1's runs were $3.63.
  - No other paid run was in flight on this machine, and nothing was written under `local-runs/` in the 45 minutes
    before. So another user of the account is spending on it.

**Bars (fixed here, before any paid call):**

| Judge | Bar | Kind |
|---|---|---|
| 3 | No one-item cell below XING v2 (M0) or v0 at z ≤ −2, and not lower over the four cells at z ≤ −2 (the fork plan's wording, section 7) | binding |
| 3, 4 | No episode above the ceiling by more than its last call's estimate; no error, hang or call refused by a run limit | binding |
| 3, 4 | **Every question-plan call returns a plan.** A call that stops at its token limit with no plan fails it | binding |
| 3, 4 | **Every plan call of the light model is sent at effort "low"** and returns within 20 seconds | binding |
| 4 | **No basket declined with an empty cart after a loop turn was refused for money** (v1: 2; v0 and XING v2: 0) | binding |
| 4 | Goals of K4 + K5 against v0 (33 of 49), v1 (28) and XING v2 (37); baskets complete; seconds, longest and over 200 | report; 11 baskets cannot separate a few goals from chance |
| 3 | Which model plans the baskets of three goals (v0: heavy 7 of 9) | report |

**What each outcome leads to.**
- **Every binding bar passed and K4 + K5 at or above v0's 33:** v2 is proposed for freezing, with its race readout
  to be registered before any submission. Freezing and submitting are the user's decisions.
- **A light plan call returns no plan, or takes over 20 seconds:** L2 does not hold in runs. The next step is the
  token limit of that call, not another model.
- **K4 + K5 below v0 with every binding bar passed:** the light plan at effort "low" costs goals that no plan at all
  did not, and the five-goal question stays open. This is reported with the per-basket read before any further arm.
