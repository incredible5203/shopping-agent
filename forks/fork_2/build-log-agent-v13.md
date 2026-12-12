# fork_2 `agent_v13.py`: build log

Kept by Kevin's session under the [agent_v13 plan](update-plan-agent-v13-2026-12-12.md), revised after the three
reviews. The user approved it (translated): "I approve the v13 plan revision. Correct the records. Whether v12 or v13
is submitted will be decided by when v13 is complete, and the paid checks needed are approved."

**The starting point.** `agent.py` starts from v12's bytes (`4569ca72…`). v12 stays the submission candidate until
v13 is complete.

**Spend.** D-F2-1 is at $12.8414 of $13.50, so $0.6586 is left. The paid checks v13 needs are approved.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run66-f2v13-subject-replica | 12:24-12:39 | Smoke on the bytes to freeze (`e40decee`, build `61237d726`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 790,036 | $0.3967 | **26/30**; held-back revealed 5/8; no call refused |
| run67-f2v13-basket4-subject | 12:24-12:32 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0889 | 2/6 complete, **15/24 goals** (basket 6 declined), one request not met |

**Spend after run66-67.** $13.3270 of $13.50, leaving $0.1730.

## E2: the judge, before the build

[analysis/e2-judge/](analysis/e2-judge/README.md). The replay of the field's placed orders in races 49-51 reproduces
the reviewed v12 figures exactly, and so meets the plan's validity condition.

| | Harms, races 49 / 50 / 51 | Rescues | Net, inferred steps | Net, 20 steps of room |
|---|---|---|---|---|
| v12 | 1 / 49 / 15 | 0 (1 decline rescue in race 51) | −64 | −59 |
| V2, the narrow fix | 1 / 21 / 1 | 0 | −23 | −17 |
| **V1, source-ward** | 0 / 0 / 0 | 0 | **0** | **0** |

**V1 is chosen by the pre-registered rule.** V2 does not beat V1's net by 3, and it harms more passing orders in every
race.

**A departure, recorded.**
- **The pre-registered rescue counted only swaps.** A failing order declined on a task where declining is right is
  also a rescue.
- **Counted afterwards.** v12 has one such rescue (race 51) and V2 none. The decision does not change.

## The build

`agent.py` = v12, then:
- **V1** ([`make_v1.py`](analysis/e2-judge/make_v1.py)). The veto's checkout actions are removed:
  - `ruled_hold` in the buy path;
  - the `late_ruled_decline` block;
  - `finish`'s `swap_ruled` stop.

  So is what they leave with no caller or no effect: `swap_ruled`, `ruled_hold`, `ruled_note`, `settled_back` and its
  call, the `ruled_held` and `ruled_swapped` state, and `RULED_HOLDS`. `ruled_out` and `ruled_lines` stay where they
  rank or filter candidates and where `plan_holds` judges a proposed basket.
- **H** ([`make_h.py`](analysis/e2-judge/make_h.py)): `CartFit.unheld_kinds`, and the unread `lane_asked` and
  `lane_misses` writes, are deleted.

**The size of the diff against v12.** 115 lines are removed and none added. The result is 790,036 bytes.

## The offline gates

**The build gate** (`build_fork.py --line fork_2 --all-public`, `dist/gate-v13.json`) passes:
- SHA-256 `e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975`;
- no security fault, identity finding or team identity;
- structural Jaccard 0.811 against `sasu_v8` (v12: 0.801).

**Team originality** (`team_check.py`) passes: at most 0.0124, no identical function, no shared prompt paragraph.

**The originality check** (`source_similarity.py`) against `sasu_v8`:
- 166 functions changed in logic or added, all reachable;
- none added or changed that never runs;
- 2 unreachable functions, the same 2 that are unreachable in the source.

**Every offline check, v12 against v13, line by line** (the suite's 44 entries). 36 give identical output. The other
eight, case by case:

| Check | v12 → v13 | What changed |
|---|---|---|
| `order_gate` | 6/6 → 0/6 ("no order gate in this source") | It tests `ruled_hold` itself. Every case is a veto action, so it **changes role**, as `interview.py` did for P-D |
| `no_wrong_decline` | 5/5 → stops on the missing `ruled_swapped` | Its `settled_cases` test `settled_back`, which is removed, so they **change role**. Before it stops: `t-a9bf915ffc` run27 now buys `p-eb4d46dfb609` (request not met), where v12's late-ruled-decline path bought the proven `p-6a8a72d6e843` (correct). **A qualifying-world case the veto won** |
| `late_buy` | 4/4 → 2/4 | The two glasses cases (a cart line "lens power 0.1" against "up to +/- 6.00", the right ending a decline). v12 declined through `late_ruled_decline`; v13 buys. **Qualifying-world cases the veto won** |
| `reading` | 9/9 → 8/9 | The same glasses task: v13 buys the carted "0.1-0.4" listing |
| `evidence` | 13/13 → 9/13 | Four synthetic cases of the checkout holding a silent line, holding it with no proven replacement, or holding a re-carted replaced line. All are veto actions |
| `finish_rule` | 6/6 → 4/6 | Two synthetic cases of `finish`'s swap: a contradicted multipack swapped for the single, and an unread listing read and ordered. Both are veto actions |
| `d123_replay` | passed → passed | "Turned from correct into something else: 0". Three correct categories grow (127 → 134, 58 → 61, 353 → 373) |
| `vocab_binding` | passed → passed | One requirement reading moves from unproven to proven without binding (61 → 62) |

**Reading.**
- **Every case that changed is one the veto decided.** `sasu_v8` has no veto, so it would buy in each, as v13 does.
- **What V1 gives up.** The veto wins some qualifying-world cases: `t-a9bf915ffc` and the glasses decline task. In the
  races' replay its net is −64 (section above).
- **The qualifying risk.** The qualifying threshold has been 0.55. v8 qualified at 0.8834 and v12's replica smoke was
  30/30, so a loss of one or two qualifying tasks leaves a wide margin. The replica smoke measures it next.
- **The four checks that encode the veto** (`order_gate`, the `settled_cases` of `no_wrong_decline`, and the veto
  cases of `evidence` and `finish_rule`) are recorded, not gated, from v13 on.


## The smoke on the bytes to freeze, and the stop condition

Both parts ran on the exact bytes. The caps refused no call and no episode erred.

| Measure | v13 (run66, run67) | v12 (run64, run65) | v8 (run53, run56) |
|---|---|---|---|
| Correct of 30 | 26 | 30 | 26 |
| Held-back revealed | 5/8 | 7/8 | 3/8 |
| Basket goals of 24 | 15 | 20 | 16 |
| Baskets declined | 1 (basket 6) | 0 | 1 (basket 6) |

**A stop condition occurred.** Basket 2 lost the cola goal `t-3254025544` to a wrong item (request not met), a goal v8
bought right. The plan requires the cause to be traced before freezing.

**The losses against v12, traced from the run events:**

| Task | v13 | Cause | V1's part |
|---|---|---|---|
| `t-fc0b16b797` (glasses; declining is right) | bought `p-749e25fece7c`, request not met | In run64 v12 declined after its audit dropped the contradicting listings. In run66 the model carted the "0.1" lens listing and bought; v12's `late_ruled_decline` declines in that state (`late_buy`) | **V1.** The predicted qualifying-world cost |
| `t-3254025544` (cola; replica and basket 2) | bought `p-49ac068a9d5b`, request not met | The plan's order differed, and "packaging type" sat behind a decoy ("capacity or packaging type"), so the reply was "no real opinion" (the capture path, in v12 too). The listing has no "pack type" key, only "packaging type: cans" and "pack size: 1". The stated need is "pack type: one can or one bottle, not a multipack" | **Partly V1.** v12's key-absent clause would rule the listing out and could swap it for `p-69b1d52e8e6e` ("pack type: single") |
| `t-4c419a2ae3`, `t-6fd2a792df` | needs not found | The held-back style and pack type were not drawn out this run (v12's run64 drew them out) | **None.** V1 does not touch the interview. Run-to-run variance |
| Basket 6 (`t-b47de9595e`…) | declined after 121 steps | The audit found no fit for the fourth item and the decline fill failed: v8's basket-6 failure | **None.** No veto path; v12 completed it in run65 |

**Reading.**
- **Two of the four replica losses are V1's,** at least in part. They are the qualifying-world cases the offline checks
  predicted (`late_buy`, `reading`, `evidence`):
  - a decline-correct task;
  - a listing silent on a stated property.
- **The other losses are run-to-run variance of the interview and the fill.**
- **Two different worlds.**
  - In the races' replay, the same key-absent clause held 82 passing orders (1, 61 and 21) and rescued almost none.
    *(Correction, December 12: 83 orders, and the 83 include own-value holds; see the note below.)*
  - In the qualifying replica, silent listings fail by its empirical labels.
- **Qualifying.** The threshold has been 0.55. 26/30 is 0.867, inside the line's observed range (24-29) and well
  above it.
- **The stop condition is traced.** Its cause is the trade-off the E2 judge accepted: race net 0 against −64. The
  qualifying world's veto wins are given up.

> **Corrections (December 12, after the v13 reviews; [v13 review assessment](../../notes/review-fork2-v13-2026-12-12/assessment-kevin.md)).**
> - **The terminal outcomes are unresolved.** Codex's strict cross-replay of run66's states on v12 shows the following.
>   - **The glasses task.** v12 reaches the ordinary `ruled_hold` with eight steps left, not `late_ruled_decline`, and
>     holds.
>   - **The cola task.** v12 holds with no ranked replacement, so no automatic swap to `p-69b1d52e8e6e` follows.
>
>   V1 changed the decision at both points, but "two losses are V1's" overstates: whether v12 would have ended right
>   is unknown.
> - **The cola task's dialogue part.** The replica's reply came from a recorded answer pool with no disclosures for
>   that question. Its mechanism is unresolved.
> - **The two interview losses.** `t-4c419a2ae3` and `t-6fd2a792df` are the capture path, not plain variance. The
>   held-back property was second in "sleeves or style" and "storage type or pack size", the reply was no preference,
>   and `settle` marked both used. v12 has the same path; run64's plan avoided it.
> - **The passing orders held.** There were 83, not 82.
> - **`d123_replay` and `vocab_binding`.** Their differences came from the run folders added between the two suite
>   runs (run64-65), not from V1. With fixed inputs they are identical (Wesley, Codex).
> - **`no_wrong_decline`.** It now retires only its `settled_cases`, which test the removed `settled_back`, and keeps
>   the rest running: v12 5/5, v13 2/3. The failing case is `t-a9bf915ffc` run27, a correction the veto made.
> - **"Ranking evidence" understates what remains.** `ruled_out` also blocks the code's own recovery buys
>   (`plan_holds`) and stops `sound_end` from converting a decline into a purchase (`cart_sound`).
> - **Binding check 3's execution trace.** Codex's `notes/review-fork2-v13-2026-12-12/function-entries.csv` records
>   it. Native replay entered 132 of the 166 substantive functions, and fixtures cover the rest.

## Frozen

The bytes are frozen as `agent_v13.py` ([record](agent_v13.json)):
- **Label:** "U14 (v13 plan: v12 with E2 V1, the ruled_out veto's checkout actions removed, and housekeeping)".
- **Build commit:** `6474382587809680ade92416a78ca40768b56611`, as the record gives it. The source bytes are
  unchanged since `61237d726`, the build run66 and run67 measured.
- **Size:** 790,036 bytes.
- **SHA-256:** `e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975`.
- **Gate report:** `dist/gate-v13.json`.

**Not yet reviewed.** The three reviews have not seen v13.

**The submission choice** between v12 and v13 is the user's, by when v13 is complete. The operational checks come
first. The budget has $0.1730 left.

## For the reviews of v13 (before the submission decision)

The user (translated): "I will decide on submission after v13 is reviewed."

**What to review.**
- **The diff.** `agent_v13.py` (`e40decee…`) against `agent_v12.py` (`4569ca72…`): 115 lines removed, none added.
- **The scripts that made it:** [`make_v1.py`](analysis/e2-judge/make_v1.py) and
  [`make_h.py`](analysis/e2-judge/make_h.py).
- **The E2 judge:** [analysis/e2-judge/](analysis/e2-judge/README.md).
- **This log's offline and smoke sections.**

**The questions this session most wants checked.**
1. **Scope of V1.** Are the removed paths exactly the veto's checkout actions?
   - The paths that still use `ruled_out` or `ruled_lines` are `plan_holds`, `cart_sound` and `sound_end`, the
     decline-time `judged_cart_hold`, the audit's `code_rules_out`, and the candidate pools. Does any of them still
     veto a purchase at the end of an episode, so that V1 is incomplete?
   - Conversely, does removing `settled_back` reopen a loop in which the model re-carts a line in every step?
2. **The judge.**
   - Is the replay's accounting right? Harms are passing orders turned into a decline or into a swap to an unaccepted
     listing; rescues are failing orders turned into an all-accepted cart, plus the declines on decline-correct tasks
     added afterwards.
   - Is there a race situation where the veto rescues that the replay cannot see? Its known blind spots: revealed
     needs only, 11 of 18 Crucible declines with a non-empty cart, and no positive match on Crucible.
3. **Qualifying.** v13 gives up the veto's qualifying-world wins: the glasses decline task, a listing silent on a stated
   property, and `t-a9bf915ffc`. Replica smoke 26/30 against v12's 30/30, two of the four losses V1's. Is the margin
   to the 0.55 threshold enough, given one smoke's spread of about 2 tasks?
4. **The stop condition's trace.** Do you agree with the attribution of the four replica losses and of basket 6?
5. **v12 or v13 for this window.** Is there a reason to prefer v12?

