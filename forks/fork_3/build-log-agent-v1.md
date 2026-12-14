# fork_3 `agent_v1.py`: build log

Kept by Kevin's builder session.

**The instruction** (December 14, about 17:35 UTC, translated): "I approve the record corrections. Proceed with
the fork_3 v1 build and the paid runs of judges 3 and 4."

**The plan.** Wesley's [v0 review](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-v0-review.md), section 6,
lines 1-3. It was assessed in
[assessment-kevin.md](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/assessment-kevin.md): the empty plan of the
light model was confirmed independently.

**The starting point.** v0's frozen bytes (`agent_v0.py`, `45b23a83…`).

## The build

[`make_v1.py`](analysis/v1-build/make_v1.py) ([out](analysis/v1-build/out/make_v1.out)) refuses any input but v0's
bytes. It makes three changes, each in one named unit:

| | Change | Where |
|---|---|---|
| **L1** | **The heavy model plans whenever the plan's own estimate fits.** Rule 2a's extra condition is removed: the loop's allowance for the number of goals and one light cart judgment no longer need to fit as well. `SPEND_LOOP` is then read nowhere and is removed | `_spend_fits` |
| **L2** | **Where the heavy plan does not fit, the light model plans at reasoning effort "low".** A light call whose kind is the question plan sends `PLAN_EFFORT` = "low". The kind is read by `_spend_kind`, as the guard reads it. Every other light call keeps the source's effort. The token floor (8,000) is unchanged; the review's test ran at that limit | `KmAsk.call_model`, constant `PLAN_EFFORT` |
| **L3** | **Rule 5 acts only where the second look would fall to the light model.** The cart that is exactly the listing a heavy review named is kept without another judgment only when the heavy cart judgment no longer fits. Otherwise it is judged as in the source, where a light rejection goes to the heavy model | `Cairn.check_cart` |

**The result.** **894,705 bytes, SHA-256 `f161da7fc65b39e5e462fd1f9cae4048b32497495ba753b99aab960ff38eb8ba`.**
- Three units changed and none added or removed.
- At module level, `SPEND_LOOP` is removed and `PLAN_EFFORT` added.
- No comment or docstring.

## Offline gates

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v1-build.json`](dist/gate-v1-build.json), all public agents) | **pass**: size, security, identity, no explanatory text. The 0.98 ceiling applies to unpublished files only; the worst is 0.080 structural, 0.381 prompt |
| Originality ([source_similarity.out](analysis/v1-build/out/source_similarity.out)) | 32 substantive reachable changes (25 changed, 7 added), none unreached, as v0. Structural Jaccard against XING v2 0.937, prompt 0.987 |
| Binding check 2 ([team_overlap_public.out](analysis/v1-build/out/team_overlap_public.out)) | **pass.** Every function and paragraph shared with fork_2 also occurs in a public agent |
| Fixtures ([guard_fixtures_v1.py](analysis/v1-build/guard_fixtures_v1.py), [out](analysis/v1-build/out/guard_fixtures_v1.out)) | **41 of 41.** v0's 35 with rule 2a and rule 5 restated, plus L2's effort and L1's heavy plan. On v0's bytes exactly the 8 fixtures of L1-L3 fail ([out](analysis/v1-build/out/guard_fixtures_v1_on_v0.out)) |
| Judge 2, the guard on M0's logs ([out](analysis/v1-build/out/judge2_guard_replay_v1.out)) | **pass**: no episode above the ceiling by more than its last admitted call's estimate; the largest, followed to its first refused call, $0.0004 above |

**Judge 2: where the guard now stops first** (27 episodes touched, against v0's 29):

| Goals | v0 | v1 |
|---|---|---|
| 1 | heavy decline review 6, heavy cart judgment 5 | the same |
| 2 | heavy cart judgment 2 | the same |
| 3 | heavy cart judgment 4, heavy plan 1 | heavy cart judgment 5 |
| 4 | heavy plan 6 | heavy cart judgment 3, loop turn 2 (one basket untouched) |
| 5 | heavy plan 5 | loop turn 2, heavy plan 1 (the episode that paid $0.0148 before its plan), heavy cart judgment 1 |

This is the review's section 5, reproduced with the fork's own code.

## Judges 3 and 4: registered before the runs

**The runs.** The same cells, store variants, seed 0 and episode limits as v0's judges 3 and 4. The runner is
[`run_f3v1_cell.sh`](analysis/v1-build/run_f3v1_cell.sh): v0's `run_f3_cell.sh` with the file, commit, SHA-256 and
arm name changed.

**The run limits are lower than v0's.**
- **The limits:**
  - A, B, C, D: $1.20 each;
  - K2: $1.00;
  - K3: $0.80;
  - K4, K5: $0.60 each.
- **Why.** They total $8.00 against v0's $20.60, because the evaluation account had $15.92 left (17:57 UTC).
- **Each limit is about twice v0's measured cost of the cell.** A limit stops a run only when it is reached.

**Paid ledger D-F3-v1: at most $6** (judges 3 and 4 with a smoke), under the user's approval of December 14.

**Bars (fixed here, before any paid call):**

| Judge | Bar | Kind |
|---|---|---|
| 3 | No one-item cell below XING v2 (M0) or v0 at z ≤ −2, and not below XING v2 over the four cells | binding |
| 3, 4 | No episode above the ceiling by more than its last call's estimate; no error, hang or call refused by a run limit | binding |
| 4 | **Every question-plan call returns a plan.** A call that stops at its token limit with no plan fails it | binding |
| 4 | The heavy model plans in all 6 baskets of four goals and in at least 3 of 5 of five goals. Every light plan is sent at effort "low" | binding (the build's own mechanism) |
| 3 | The heavy model plans in all 9 baskets of three goals | binding |
| 4 | Goals of K4 + K5 against XING v2 (37 of 49) and v0 (33 of 49); baskets complete; seconds, longest and over 200 | report; 11 baskets cannot separate a few goals from chance |

**What each outcome leads to** (the review, section 6).
- **Five goals at or below v0's 17 of 25 with no basket complete:** the next arm is the light model's plan at effort
  "low" from five goals on.
- **K4 + K5 at or above v0's 33 with every bar passed:** v1 is proposed for freezing. Freezing is the user's
  decision.
