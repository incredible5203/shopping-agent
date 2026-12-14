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

## Judges 3 and 4: the result (paid, December 14)

**The runs** (runner at `11e6a4f9e`, bytes `f161da7f…` from build commit `09308008b`):

| Run | When (UTC) | What | Cost | Result |
|---|---|---|---|---|
| smoke | 17:58-18:00 | cell A, the two tasks of v0's smoke, limit $0.20 | $0.0554 | 1 of 2 correct, as v0's smoke; no error |
| judge 3 | 18:00-18:24 | cells A, B, C, D (limits $1.20) and K2 ($1.00), K3 ($0.80) | $3.0802 | 142 episodes; no error, hang or call refused by a run limit |
| judge 4 | 18:00-18:24, in the same wave | K4, K5 (limits $0.60) | $0.4953 | 11 episodes; no error or hang |
| **all** | | | **$3.6309** | ledger D-F3-v1: $3.63 of $6 |

- **The account's credit** went from $15.92 (17:57 UTC) to $11.58 (18:25 UTC), $4.34 in all.
- **$0.71 of that is not these runs.** Another session on the same account, or the provider's accounting, is the
  likely cause. No other run of this session was in flight.

**The read.** [`judge34_read_v1.py`](analysis/v1-build/judge34_read_v1.py)
([out](analysis/v1-build/out/judge34_read_v1.out)) pairs v1 with XING v2 (M0) and with v0 on the same cells and seed.
The verdicts and run summaries are in [`eval/j34-f3v1-s0/`](eval/j34-f3v1-s0/). The call logs stay under
`/work/_tensor/oro/local-runs/kevin-2026-12-14/f3v1/`.

| Cell | XING v2 | v0 | **v1** | v1 against XING v2 (z) | v1 against v0 (z) |
|---|---|---|---|---|---|
| A | 26 | 26 | **26** | 0 | 0 |
| B | 22 | 24 | **24** | +1.00 | 0 |
| C | 26 | 25 | **24** | −1.41 | −1.00 |
| D | 21 | 22 | **20** | −0.58 | −1.00 |
| **One-item, of 120** | **95** | **97** | **94** | **−0.33** (4 against 5) | −1.00 (3 against 6) |
| K2, goals of 26 (complete of 13) | 19 (7) | 20 (7) | **19 (6)** | | |
| K3, goals of 27 (complete of 9) | 22 (5) | 21 (5) | **20 (4)** | | |
| K4, goals of 24 (complete of 6) | 18 (1) | 16 (1) | **14 (0); 1 basket declined** | | |
| K5, goals of 25 (complete of 5) | 19 (2) | 17 (0) | **14 (1); 1 basket declined** | | |
| **K4 + K5, goals of 49** | **37** | **33** | **28** | | |

**The bars, as registered above.**

| Bar | Result |
|---|---|
| No one-item cell below XING v2 or v0 at z ≤ −2 | **pass**: the lowest is C, −1.41 against XING v2 |
| "Not below XING v2 over the four cells" | **fails as written, by one pass** (94 against 95, z −0.33). The fork plan's judge 3 says "not lower over all cells at z ≤ −2" (section 7). This log dropped the "at z ≤ −2" when it copied the bar, which is a departure of the transcription. By the plan's bar it passes. Both readings are recorded |
| No episode above the ceiling by more than its last call's estimate | **pass.** Two episodes went above, by $0.00014 (C `t-19e695ad40`, its last call a light loop turn of $0.0034) and $0.00001 (K5, a light cart judgment of $0.0017) |
| No error, hang or call refused by a run limit | **pass** |
| Every question-plan call returns a plan | **pass**: 183 of 183, all `stop` |
| The heavy model plans every basket of three and four goals, and at least 3 of 5 of five goals | **pass**: 9 of 9, 6 of 6, 5 of 5 |
| Every light plan at effort "low" | **not exercised.** No plan call went to the light model; the fixtures are its only trace |

### What judge 4 shows: the heavy plan starves the loop on the dearest long basket

**The two declined baskets are the same request,** `t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48`, once with
four goals and once with `t-e0ee1dc390` as a fifth.

| | Spent before the plan | The heavy plan | Left for the loop | Loop turns | End |
|---|---|---|---|---|---|
| K4 | $0.0071 | $0.0285 | $0.0133 | 3 ($0.0019-0.0042 each) | the fourth turn did not fit; nothing carted; **declined** at step 52 |
| K5 | $0.0080 | $0.0329 | $0.0081 | 1 ($0.0055) | the second turn did not fit; nothing carted; **declined** at step 55 |

- **What happened.** Each time the loop was refused for money before any line was in the cart, so the wrap-up could
  only decline.
- **The other baskets.** v1 met more goals than v0 in 2 of the other 5 baskets of four goals, and in 2 of 4 of five
  goals. It lost the rest to these two declines.
- **The replay foresaw the refusals** (judge 2: a loop turn first refused in 2 of 6 and 2 of 5). It did not foresee
  what follows a refusal with an empty cart.
- **This is the reason rule 2a had its loop allowance.** v0 kept the loop and lost the plan, and v1 keeps the plan
  and loses the loop on the dearest baskets.

**By the outcomes registered above:**
- **v1 is not proposed for freezing.** K4 + K5 came to 28 of 49, below v0's 33.
- **The five-goal clause does not apply as written.** Five goals came to 14 of 25 with one basket complete, and the
  registered condition was "at or below 17 with no basket complete". Four goals fell too.

**What the measurements leave as the next arm:**
- **rule 2a's loop allowance back as in v0,** so that the heavy model plans only where the loop still fits;
- **elsewhere the light model plans at effort "low"** (L2), which the review's test showed returns a plan 20 of 20
  times;
- **L3 kept.**

That is v0 with L2 and L3. Building it is the user's decision.
