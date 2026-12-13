# fork_2 `agent_v17.py`: build log

Kept by Kevin's session under the [agent_v17 plan](update-plan-agent-v17-2026-12-13.md).

**The approval** (translated): "I approve the v17 plan draft. Start the build."
- **Reviews.** They come after the freeze.
- **The submission candidate.** v16 remains it.

**The starting point.** `agent.py` starts from v16's bytes (`18a691d7…`).

**The result.** v17 = v16 + DF + V1c + SR: 784,154 bytes,
`2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9`. VR was built, failed its pre-registered race
judge and was removed (below).

**Spend.**
- **The ledger.** D-F2-1 is at $14.8958 of $15.25.
- **The raise.** The plan's approval raises it to $15.75 for the smoke, which uses v13's caps.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run76-f2v17-subject-replica | 12:46-13:02 Dec 13 | Smoke on the bytes to freeze (`2b23198a`, build `bbc92bd88`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 784,154 | $0.4073 | **28/30**; no call refused |
| run77-f2v17-basket4-subject | 12:46-12:55 Dec 13 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0979 | **17/24 goals** (+1 unjudged), 2/6 complete, none declined; no call refused |

**Spend after run76-77.** $15.4010 of $15.75, leaving $0.3490.

## The judge's instruments, committed before the build (`d7f37edd9`)

**`engine51.learn_roles`.**
- **What it learns.** Roles for tool names the name table does not know, read from a race's own bodies:
  - finishing tools by the last call of placed and declined runs, with mode tools split by argument value;
  - other tools by their call shape.
- **Checked on races 49-52.** With the table hidden, it reproduces every known role: 24/24, 23/23, 24/24 and 23/23
  ([out](analysis/v17-build/out/validate_roles.out)).

**[`decline_replay.py`](analysis/v17-build/decline_replay.py)** is the decline-path judge for DF and V1c.
- **The method.** Each run's first refusal call goes through `call_reply`, at its rebuilt state, with its heard
  requirements and its cart.
- **Outcomes:** bought, filled, declined, held. Harms and rescues are counted as in E2.
- **The v16 baselines,** as net (rescues minus harms), at the steps the runs had / with 20 steps left:

| Race | 49 | 50 | 51 | 52 |
|---|---|---|---|---|
| v16 | +8 / 0 | 0 / +1 | +10 / −23 | +10 / 0 |

**Its replica part.**
- **The rebuild** is `d123_replay`'s.
- **The record.** 3 recorded decline fills in single-task replica runs, all on `t-e622afe641` and all on
  `p-5a1a59c0c2d9` (labelled correct): run16 proven, run19 and run46 unproven.
- **The likely reason** the two are unproven: their briefs carry a request condition, an arrival date, as a
  requirement that no listing states.

**The fixtures.**
- **[`sr_fixtures.py`](analysis/v17-build/sr_fixtures.py)**, Wesley's v16 `swap_fixtures.py`, unchanged. On v16, `silent_hold` names the
  refused listing, and a sold-out-on-add reply leaves two lines.
- **[`vr_fixtures.py`](analysis/v17-build/vr_fixtures.py),** the plan's 13 cases. v16 passes 5: it accepts all seven loose matches,
  and does not split "X or Y".

## The build (`2462a3718`; VR removed in `38e914176`)

The four changes were applied in the plan's order. Each script refuses any input but the previous stage:

| Step | Script | Result | What it does |
|---|---|---|---|
| DF | [`make_df.py`](analysis/v17-build/make_df.py) | 783,775 bytes, `b059e58b` | `fill_short_cart`, `fill_empty_cart`, `cart_stated_fits` and `cart_holding` take the source's text (`stated_fit` only); `fill_at_decline`'s message the source's; the `read` chain through `whole_cart` and `finish` removed; `first_affordable` and `unruled`, left without callers, removed. Both the decline fill and `finish`'s fill change, as the source has them |
| V1c | [`make_v1c.py`](analysis/v17-build/make_v1c.py) | `0d3bea09` | `ruled_out(…, absent=True)` keeps both key-absent clauses for its existing callers; `cart_sound` and `proven_picks` pass `absent=False` |
| SR | [`make_sr.py`](analysis/v17-build/make_sr.py) | `2b23198a` | After a failed swap, a listing in `proven_refused` is not advised. If a sold-out-on-add reply left it in the cart beside the old line, it is dropped in the same handling (the plan's build-time decision; the fixture showed two lines) |
| VR (removed) | [`make_vr.py`](analysis/v17-build/make_vr.py) | 785,492 bytes, `9e4cfb69` | `_value_stated` replaces `_near_holds` in `silent_on`'s value-only test, by GUIDE's rule. **Failed its race judge; v17 is the SR stage's bytes** |

**The decisions the plan left to the build:**
- **DF's reach.** The fills that DF returns to the source are also `finish`'s fills (`cart_holding`, `whole_cart`).
  The source's `finish` uses the same, so DF changes both.
- **The end path's message,** "every requested item has a cart line that no record contradicts" (`sound_end`). It
  belongs to `cart_sound`, V1c's decider, not to the fill. It stays.
- **SR's sold-out case.** The fixture left two lines in the cart, so the drop was added.

## VR fails its race judge and is removed

**The bar** (the plan's race replay, its heard half): passing orders moved off accepted listings stay at 0 with 20
steps left, and moves onto accepted listings do not fall below v16's.

**The replay.** `field_silent.py` runs on the rebuilt inputs of races 49-52. Race 53 is not yet released.

| Orders, with 20 steps left | 49 | 50 | 51 | 52 |
|---|---|---|---|---|
| Passing orders moved off accepted listings: v16 | 0 | 0 | 0 | 0 |
| The same: the VR build | 0 | 0 | **10** | **23** |
| Failing orders moved onto accepted listings: v16 → the VR build | 1 → 1 | 1 → 1 | 0 → 0 | 3 → 5 |

**Why.** VR's value test misses values that records state in three common forms. Each makes a correct line
"silent", and `silent_hold` then moves a passing order off it.

| Task | Orders | The need | What the record says | What VR missed |
|---|---|---|---|---|
| `t-b4bce4585f` (race 51) | 10 | "color: platinum plated silver" | title "Platinum-Plated Sterling Silver …" | The words are not contiguous |
| `t-c5cf522d5b` (race 52) | 22 | "storage: 256 gb" | title "… 256GB SSD …" | The unit is joined to the figure |
| `t-bc24d70fa8` (race 52) | 1 | "style: wall-mounted" | `overview_text` "Indoor wall-mounted planter …" | `overview_text` is not in VR's fixed list of text keys, so it was read as a whole value |

The third shows a further fault: a fixed list of key names is itself a name table, and it depends on the world.

**The decision.** The plan included VR "judged so that it cannot add harm". It added harm, so it is removed:
- v17 is DF + V1c + SR, the SR stage's bytes (`2b23198a…`);
- VR is not refitted on these races. A revised value rule goes to a later version and is judged on races it was not
  fitted to.

**The SR stage passes the same bar.** Its replay equals v16's in all four races. Race 51's output differs only in
the order of two lines. The outputs are `out/silent_hold_replay{49..52}_{v16,vrbuild,v17}.out`; `_v17` is the SR
stage, labelled `sr` inside.

## The offline gates (on the final bytes, `2b23198a…`)

**The build gate** (`dist/gate-v17.json`) passes:
- no security fault, identity finding or team identity;
- 784,154 bytes;
- structural Jaccard **0.823** against `sasu_v8` (v16: 0.820).

**Team originality** passes: at most 0.0124, no identical function, no shared prompt paragraph.

**The originality check** ([out](analysis/v17-build/out/source_similarity.out)):
- 152 substantive reachable changes (v16: 158);
- none added or changed that never runs;
- 2 unreachable functions, the source's 2.

**The SR and VR fixtures** ([SR](analysis/v17-build/out/sr_fixtures_v17.out),
[VR](analysis/v17-build/out/vr_fixtures_v17.out)):
- **SR.** In all six `silent_hold` cases, no refused listing is named. The sold-out case now ends with the old line
  alone.
- **VR.** 5 of 13, as v16. The VR build passed 13 of 13
  ([out](analysis/v17-build/out/vr_fixtures_vrbuild.out)), but the fixtures did not contain the three forms the race
  replay found.

**The cross-replay of v16's smoke** ([`cross_replay_v17.py`](analysis/v17-build/cross_replay_v17.py),
[out](analysis/v17-build/out/cross_replay.out)).
- **The result.** v16 replays its 36 episodes exactly, and **all 36 are equal under v17**.
- **What it means.** No decision in those recordings changes: no decline fill, no `sound_end` conversion, no
  `silent_hold` verdict.

## The decline-path judge (DF and V1c), on the final bytes

**The race part** ([`decline_replay.py`](analysis/v17-build/decline_replay.py), outputs
`out/decline_replay{49..52}_v17.out`). Net is rescues minus harms:

| Race | 49 | 50 | 51 | 52 |
|---|---|---|---|---|
| v16, at the steps the runs had / with 20 steps left | +8 / 0 | 0 / +1 | +10 / −23 | +10 / 0 |
| v17 | +8 / 0 | 0 / +1 | **+14** / −23 | +10 / 0 |

- **The bar,** v17 at least v16 in every race and at both step counts: **passes.**
- **Race 51 at its steps:** harms 32 → 33 and rescues 42 → 47.
- **Correction (after the v17 reviews, approved by the user), by task.** Race 51's change is 5 rescues on 2 tasks
  (`t-7607b7ee0e` ×4, `t-5f773bdbce` ×1) against 1 harm (`t-5b06cfabdf`), and the harmed task is decline-correct.
  The output printed only the first 40 rows; the full rows are in the
  [assessment's check](../../notes/review-fork2-v17-2026-12-13/scripts-kevin/v1c_rows51.out).
- **Correction: a third caller the replay cannot see.** `cart_sound` is also called by `decline_hold`
  (`agent_v17.py:4641`). There, a sound cart skips the model's check of the cart (`judged_cart_hold`). Under V1c a
  cart whose only gap is a key-absent line now skips that check and goes on to the fill and `sound_end`. The replay
  runs with a silent model, so it credits V1c with purchases, and the one harm, that a live v16 might also have
  reached through the model's check.
- **The −23 with 20 steps left in race 51** (24 harms, 1 rescue) is v16's figure, unchanged. The bar compares with
  v16, so it is not v17's to explain. Its cause is not traced here.
- **Where outcomes moved.** With 20 steps left, a few failing orders that v16 bought are held instead (races 49-52:
  15 → 13, 9 → 6, 5 → 3 and 9 → 8 bought). They were failing orders, so neither count changes.
- **The VR build gave the same output.** `silent_on` is called only from `silent_hold`, so VR does not reach the
  decline path.

**The replica part** ([out](analysis/v17-build/out/decline_replica_v17.out)). Of the three recorded fills, all on
`p-5a1a59c0c2d9` (labelled correct):
- run16's proven fill is kept;
- run19's and run46's unproven fills are dropped by DF. This is DF's predicted cost, written in the plan.
- **The bar,** no proven fill dropped: **passes.**

**Correction: what the replays hold** (after the v17 reviews, approved by the user). The decline-path and end-path
replays build each episode with:
- a per-line cart tool;
- no budget and pick "any";
- a store that never refuses a checkout.

So every "passes" in this log means it passes in those conditions. A budget check in the fills, a cheapest-pick
ordering, a whole-cart tool and a refused checkout are not exercised. In particular, the end-path replay cannot
reach `rebuild_cart`, the one end path that still keeps P-A's rule (`ranked_fits`).

## Every offline check against v16, line by line (the final bytes)

**The comparison** ([suite_v16_v17.txt](analysis/v17-build/out/suite_v16_v17.txt), diffs in `out/diff_*.txt`):
- **44 of 46 give identical output.**
- **The other two are both decline-path or end-path decisions,** as the plan's judge requires. Each is listed:

| Check | v16 → v17 | What changed |
|---|---|---|
| `finish` | 13/13 → 10/13 | Three cases of P-A (December 10, `f869a51bb`), in which `finish` fills an item with a listing that does not state the property: "few listings state it", "no read listing states the property", and "two cart lines for the first item and none for the second". DF returns `finish`'s fill to the source's stated fits, so all three now end declined. The cases test the fork-only fill that DF removes, so they **change role**, as `pick_code` did under D1-out. This is DF's planned reach: the plan named the end path's call of `fill_empty_cart` for the build to verify |
| `no_wrong_decline` | 1/3 → 1/3; one reported case changes | `t-3254025544` run12 is reported, not judged. v16 declined; **v17 buys `p-49ac068a9d5b`, labelled `request_not_met`.** This is V1c: `cart_sound` no longer applies the key-absent clause, and the listing names no `pack_type` key. The task's validator rule is `pack_type eq single`, so **here the clause was right.** Both endings fail the task |

**What the second case means for V1c.**
- **By the judge's accounting** it is neutral: a failing ending turned into another failing ending.
- **It is still evidence against V1c's premise in one world.** A listing that names no key for a property the shelf
  states can fail a validator rule that requires the key (`eq`).
- **The race replay, where V1c is judged,** stays at or above v16 in every race (above). The two pieces of evidence
  are recorded together, and race 53's harvest adds a fifth race.

## The end-path replay (added after the suite; reported, not pre-registered)

**Why it was added.** The suite's `finish` cases show that DF reaches `finish`'s fill (`end_episode → finish`). The
decline-path judge replays the refusal call only, so this path had no race measure.

**[`finish_replay.py`](analysis/v17-build/finish_replay.py)** rebuilds every run of every harvested agent at its
last decisive call, as `decline_replay.py` does, and calls `finish()` with no model. It runs at the least steps that
let `cart_holding` fill, and at 20. The accounting is the same.

**Two modes.**
- **Cart items.** Items come from the cart's sections, as in `decline_replay.py`.
- **Task items.** On a task with two or more sections, the items are the task's, so a cart that lacks an item is
  replayed as short. This is the case `fill_short_cart` acts on.

| Runs whose ending differs, v16 → v17 | 49 | 50 | 51 | 52 |
|---|---|---|---|---|
| Cart items | 0 of 2,340 | 1 of 2,520 | 2 of 4,320 | 0 of 4,140 |
| Task items | 3 | 1 | 7 | 0 |
| Harms and rescues | unchanged | unchanged | unchanged | unchanged |

- **Every differing run had failed.** In each, v16's fill bought a cart that was not all accepted, and v17
  declines. Both are neutral.
- **The list** is in [finish_replay_diffs.txt](analysis/v17-build/out/finish_replay_diffs.txt).
- **The reading.** In four races, where v16's end-path fill and v17's ending differ, the fill never bought an
  all-accepted cart. Removing it costs nothing there.

## The smoke on the bytes to freeze, and the stop condition

**The checks before it ran.**
- The judge's scripts were committed (`bbc92bd88`) before the smoke, as the plan requires.
- No race overlap: race 53 was in qualifying, and none of the team's four hotkeys was among its 142 qualifiers.

| Measure | v17 (run76, run77) | v16 (run74, run75) | v15 (run72, run73) |
|---|---|---|---|
| Correct of 30 | **28** | 26 | 26 (+1 unjudged) |
| Basket goals of 24 | 17 (+1 unjudged) | **19** (+1 unjudged) | 18 (+1 unjudged) |
| Baskets complete / declined | 2 / 0 | 3 / 0 | not compared |
| Cost | $0.5052 | $0.4942 | not compared |

**Against v16, task by task** ([`smoke_compare.py`](analysis/v17-build/smoke_compare.py); it reproduces v16's record
against v15).
- **Gained (replica):**
  - `t-20fcb00ff0` (v16's dialogue-variance loss);
  - `t-3254025544` (the cola, now `p-69b1d52e8e6e`);
  - `t-b47de9595e` (D1-out's predicted cost; the model picked the cheaper brown listing itself).
- **Correction: all three gains are the model's** (after the v17 reviews, approved by the user). None shows a DF,
  V1c or SR event. The cola's two runs have the same `silent_hold` event, and neither has a decline or end-path
  event.
- **Lost: three goals,** each traced below.
- **Basket 1's `t-108fbf1075`** went from unjudged to needs-not-found. It was not correct in either run.

| Goal v16 bought right | v17 | Cause | v17's part |
|---|---|---|---|
| `t-e622afe641` (replica; held-back "neckline: boat neck") | bought `p-0ceb7b672714`, `request_not_met` | v16's first question asked "collar or sleeves" and heard "boat neck". v17's question plan led with "colour", drew a generic answer, and never heard it. No decline, fill or `silent_hold` event in the run | **None.** Dialogue variance in the model's question plan |
| `t-32cbbe307e` (basket 2; cheapest "100% cotton" sweatshirt or hoodie) | bought `p-b015bb8aa16a`, `not_the_best_option` | Both runs carted the jogger `p-f1dd99609db5` (labelled correct), and in both the cart check objected that it is trousers. v16's model restored it, citing the category label. v17's model kept the dearer pullover | **None.** Variance in the model's answer to the check |
| `t-dea5de2a48` (basket 6; jam, `pack_type eq large serve`, ≤ 665) | `p-cc114a0802db`, **unjudged** | v16's model found `p-ce3c6d20c451` after its decline call did not end the run. v17's model did not, and at the end `finish` filled item 4 with `p-cc114a0802db` (DF's stated-fit fill). That listing states "pack_type: large serve" at 579 | **DF's fill, working as designed.** The listing meets the task's rule; the replica has no label for it. Not a loss by the rule |

**DF, V1c and SR in the smoke.**
- **The decline fills** ran in the same two replica tasks as v16's (`t-19e695ad40`, `t-43bc201724`), filled nothing,
  and both runs declined correctly, as v16's did.
- **One end-path fill** (basket 6, above).
- **`silent_hold`** moved two lines (v16: one). The new one is in basket 4, whose goals did not change.

**The stop condition is traced.** None of the three losses comes from a defect in DF, V1c or SR. Two are
variance. In the third, DF's fill bought a listing that meets the task's rule.

## Frozen

The bytes are frozen as `agent_v17.py` ([record](agent_v17.json)):
- **Label:** "U18 (v17 plan: v16 with DF, V1c and SR; the decline and end fills returned to the source's stated fits,
  V1's completion in the decline-to-purchase conversion, and no refused listing advised)".
- **Build commit:** `0ebe07849ea37a707921c379a46a4a6fa7869d3d`, as the record gives it. The source bytes are
  unchanged since `38e914176`. The smoke (run76, run77) measured them at `bbc92bd88`.
- **Size:** 784,154 bytes.
- **SHA-256:** `2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9`.
- **Gate report:** `dist/gate-v17.json`, rewritten by the freeze run, which passed again.

**Not reviewed.**

**Submission.**
- **v16 stays the submission candidate.** A change is the user's decision. Only `emerald`/`hot2`.
- **Before any v17 submission:** a dated race addendum with its predictions for DF, V1c and SR.

## For the reviews of v17

1. **DF's reach.** The build extended DF from the decline fill to `finish`'s fill, as the source has it. The suite's
   three `finish` cases and the end-path replay are the evidence. Is anything of P-A left that should have gone, or
   anything removed that the source keeps?
2. **V1c against the replica's cola.** `t-3254025544`'s validator requires `pack_type`, and V1c now passes a
   listing that names no such key. The race replay favours V1c (race 51 +4). Is the clause's misfire in races
   larger than its catches like this one, by kind of rule (`eq` against value)?
3. **SR's sold-out drop.** When a sold-out-on-add reply leaves the refused listing beside the old line, SR drops it.
   Is that the right line to keep?
4. **VR's failure.** Three forms of a stated value were missed (contiguous words, a unit joined to its figure, a
   text field outside a fixed key list). What rule would a revised VR need, and how should it be judged on races
   it was not fitted to?

