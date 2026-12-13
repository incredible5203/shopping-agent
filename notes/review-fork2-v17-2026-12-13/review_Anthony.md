# fork_2 v17 review, and the v16 / v17 submission choice (Anthony)

December 13, 2026, about 14:00 UTC. Written on the user's instruction (translated): "fork_2 has been updated to v17.
Review it."

| | v16 | v17 |
|---|---|---|
| File | [`agent_v16.py`](../../forks/fork_2/agent_v16.py) | [`agent_v17.py`](../../forks/fork_2/agent_v17.py) |
| SHA-256 | `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888` | `2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9` |
| Bytes | 785,488 | 784,154 |
| Change | v15 + D1-out | v16 + DF + V1c + SR (VR built, failed its race judge, removed) |
| Reviews | three ([assessment](../review-fork2-v16-2026-12-13/assessment-kevin.md)) | this review |
| Race-53 judge | pre-registered with the dated v16 addendum ([section 5](../../forks/fork_2/analysis/race53/preregistration-race53.md)) | needs a dated v17 addendum; section 8 proposes its predictions |

**Method.** No paid call was made. The sources were read as text. The review re-ran the builder's offline suite and
the race-51 decline-path replay, and made its own counts and fixtures on the repository's recordings and the public
race harvests. The scripts and outputs are in [evidence_Anthony/](evidence_Anthony/).

## Verdict

- **v17 is fit to race.** The diff is exactly DF, V1c and SR, and VR is fully gone. The offline record reproduces:
  - 44 of 46 suite checks identical;
  - the race-51 decline replay identical, count for count.

  The changes act only at the decline and end paths and at a failed `silent_hold` swap.
- **Recommended submission candidate: v17, by a small margin.** Its expected race gain over v16 is about 0 to +1
  pass, inside one race's noise. It is preferred because:
  - DF returns five fill functions to the source byte for byte (by AST), and removes the fill behind race 52's two
    decline-fill endgame runs;
  - SR closes a defect that D1-out made reachable;
  - V1c loosens a fork-only decider in the direction the race data favour. 123 of `train`'s 127 declines in races
    50-52 failed (section 3).
- **Conditions.**
  1. A dated v17 addendum to the race-53 pre-registration before the submission, as the build log requires.
     Section 8 proposes it.
  2. **Only one submission fits the window.** The `emerald`/`hot2` receipt sets a next-submission time, so race 53
     gets either v16 or v17, not both. Qualifying itself is quick: v13 read `ELIGIBLE` two minutes after upload. A
     submission in the afternoon UTC, well before 19:00 UTC, leaves time to read the status.
- **The fallback is v16** if the addendum is not committed in time, or if another review finds a defect in V1c's
  reach (section 3.3). v16 has three reviews and a complete judge, and choosing it costs about one race-52-like
  endgame run.
- **The confidence is moderate.**
  - V1c's race evidence is three tasks in one race, and one replica case points the other way.
  - DF's race pass effect is near 0. Its gain is in the endgame count more than in passes (section 2.3).

## 1. Scope: verified

**The AST comparison** of every module-level function and class method, v16 against v17
([ast_scope_v16_v17.out](evidence_Anthony/out/ast_scope_v16_v17.out)):

| Removed | Changed | Added |
|---|---|---|
| `CartFill.first_affordable`, `CartFill.unruled` | `cart_stated_fits`, `fill_empty_cart`, `fill_short_cart`, `fill_at_decline`, `cart_holding`, `whole_cart`, `finish` (DF); `ruled_out`, `cart_sound`, `proven_picks` (V1c); `silent_hold` (SR) | none |

- **Every change belongs to DF, V1c or SR.**
- **VR is fully removed.** There is no `_value_stated`, and `silent_on` is identical to v16's by AST.
- **No helper is left without a caller.** Neither removed helper is in the source.

**DF against the source** (`control/agent_v8.py`, AST). After v17, these are identical to the source's:
- `fill_at_decline`, `fill_short_cart`, `fill_empty_cart`, `cart_stated_fits` and `cart_holding` (in v16, none
  was);
- `stated_fit` and `affordable_pick`, which were already identical.

`whole_cart` and `finish` still differ from the source, but only in fork-only parts that are not fills:
- `trim_surplus`;
- `refusal_stands`;
- `rebuild_cart` (section 2.1);
- `order_proven`.

**The offline suite, re-run here** (`full_suite.sh` on both frozen files;
[suite-v16/](evidence_Anthony/out/suite-v16/), [suite-v17/](evidence_Anthony/out/suite-v17/)).
- **44 of 46 outputs are identical,** as the build log reports.
- **The two that differ are the ones it lists:**
  - `finish`, 13/13 → 10/13: the three P-A unstated end fills;
  - `no_wrong_decline`: the reported cola case `t-3254025544` run12, declined → bought `p-49ac068a9d5b`
    (`request_not_met`).
- `d123_replay` is identical.

## 2. DF

### 2.1 Its reach, and one remnant of P-A (the build log's question 1)

**Removed as planned.** The widened fill rule (proven listings, then any listing that no record contradicts, then
with `read` any listing not ruled out) is gone from:
- the decline fill;
- `finish`'s empty-cart fill;
- `finish`'s short-cart fill.

**One end path keeps the widened rule: `rebuild_cart`** (`agent_v17.py:12663`).
- **When it runs.** After a forced buy in `finish` that does not end the episode, it rebuilds the whole cart from
  `ranked_fits`: proven listings first, then unproven ones no record rules out. Then it buys again.
- **Its history.** It is fork-only (not in the source) and has been in every version since v0.
- **It is P-A's rule on one more path.**
- **It has never run in the record.** There are 0 `cart_rebuilt` events in all 77 recorded runs, and it needs a
  refused forced buy.
- **The recommendation.** Remove it in a later version, by the same "return the fork-only departure" rule. It does
  not block v17.

**Nothing the source keeps was removed.** `first_affordable`, `unruled` and the `near_open('fill')` call in
`fill_short_cart` are absent from the source.

### 2.2 The replica record of fills

Every recorded fill event in all runs:
- **End-path fills (`filled_line`).** All 15 before v17 were proven (`proven: True`), so DF's end-path change has no
  recorded replica cost. The one v17 end fill (run77 basket 6, `p-cc114a0802db`) states "pack_type: large serve" at
  579 ≤ 665. Run77's own `rows_judged` lists it among the listings that meet item 4, so the build log's "not a loss
  by the rule" holds.
- **Decline fills (`decline_filled`, filled).** The builder's count holds: three in single-task replica runs, all on
  `t-e622afe641` and `p-5a1a59c0c2d9` (labelled correct).
  - run16's fill was proven and is kept.
  - run19's and run46's fills were unproven, and DF drops them.

  This is a real qualifying-world cost on one qualifying task, as the plan predicted. The replica margin (26-28 of
  30 against about 17 needed) covers it.

### 2.3 What DF can do in a race

**The decline-fill signature** ([decline_baselines.py](evidence_Anthony/scripts/decline_baselines.py),
[out](evidence_Anthony/out/decline_baselines.out)). The signature: in the 3 steps before a refusal-role finishing
call, the cart goes from empty to filled and back to empty.

| Race | `train` signature (ending with no order) | `sasu_v8` | Field maximum |
|---|---|---|---|
| 50 | 0 (0) | 0 | 1 (0) |
| 51 | 0 (0) | 0 | 2 (0) |
| 52 | **2 (2)**: `t-427b025a79`, `t-88b1a1a9da` | 0 | 3 (1) |

- **The shape occurs without DF.** The script reproduces race 52's two DF runs and nothing else of `train`'s, but
  other agents also show it. A model alone can make it.
- **DF's pass effect is near 0.** Without the unproven fill, these runs end in a decline, which still fails.
  - Neither task was decline-correct in race 52, which had no decline-correct task at all.
  - DF's gain is the endgame count (E-1), plus any step the model may use better, not a pass it keeps.
- **DF's pass cost in races is 0 on the record.** The builder's decline and end-path replays find that no v16
  unproven fill bought an all-accepted cart in races 49-52.

## 3. V1c (the build log's question 2)

### 3.1 The race-51 replay, reproduced

The race-51 replay inputs were rebuilt here from the public harvest (`run_pipeline.sh`), and `decline_replay.py` was
re-run for v16 and v17. The summaries are identical to the builder's. V1c changes only race 51; the builder's 49, 50
and 52 outputs are identical between versions.

**The full harm and rescue rows** ([decline_replay51_rows.out](evidence_Anthony/out/decline_replay51_rows.out)). The
committed `.out` files print only the first 40.

| Change, v16 → v17 | Task | Runs | Note |
|---|---|---|---|
| rescue | `t-7607b7ee0e` | 4 (Cooooool, Heron, kittiwake2 ×2) | heard "pack type: large serve", "material: bamboo"; bought `p-6c8849af281c` |
| rescue | `t-5f773bdbce` | 1 (Lecoo) | bought `p-f9bbc08fd2ba` |
| harm | `t-5b06cfabdf` | 1 (MINATO) | bought `p-5dcbf51d4908`. This task is decline-correct |

**What the "+4" is.**
- V1c's race-51 "+4" is two rescued tasks against one harmed task.
- **The harm is V1c's predicted risk.** `t-5b06cfabdf` is one of race 51's two decline-correct tasks, with
  `t-0b7b9d5f91`. A purchase there replaced a decline that passed.

### 3.2 The rule-kind question

**The evidence cannot separate `eq` rules from value rules.** Race worlds do not expose the validator's rules, only
accepted listings. Both property-specific cases are pack-type requirements, and they point opposite ways:
- in race 51, an accepted listing with no pack-type key (`t-7607b7ee0e`) is rescued;
- in the replica's cola, a listing with no `pack_type` key fails `pack_type eq single`.

**Why the direction still favours V1c in races.**
- `sound_end` (and so V1c) acts only when the model calls the refusal.
- In races 50-52, **123 of `train`'s 127 declines failed** (`sasu_v8`: 114 of 120).
- A decline-correct task appears 0-2 times per race.
- So turning more declines into purchases of carts that no record contradicts has positive expected value, except on
  decline-correct tasks. Section 8 measures exactly those.

### 3.3 One unnamed reach

`cart_sound` has a third caller that the plan and the build log do not name: `decline_hold`
(`agent_v17.py:4641`). The fork added `and (not self.cart_sound())` to the source's condition for
`judged_cart_hold`, a model check of the cart's records before a decline.
- **The effect.** Under V1c, a cart whose only gap is a key-absent line now skips that model check. It goes on to
  `fill_at_decline` and then `sound_end`, which buys it.
- **What the replay cannot see.** The decline replay runs with a silent model, so in v16 `judged_cart_hold` never
  says yes there. The replay therefore credits V1c with purchases that a live v16 might also have reached through the
  model check. The same holds for the harm.
- **It is a caveat on the judge, not a defect.** The direction is the same as `sound_end`'s. It should be named in
  the records and in the addendum.

## 4. SR (the build log's question 3)

- **The guard is complete for its path.** `proven_candidates` already excludes listings in `proven_refused`, so a
  listing refused earlier is never chosen. SR adds the case of a listing refused by the swap itself. The fixtures
  pass ([sr_fixtures_v17.out](../../forks/fork_2/analysis/v17-build/out/sr_fixtures_v17.out)). `silent_hold` is
  `swap_line`'s only caller, so every swap is covered.
- **Keeping the old line is right.** The new listing is sold out or refused, so a checkout with it fails or breaks an
  in-stock requirement. The old line is the cart as it stood before the swap, and the advice no longer names the
  refused listing.
- **Nit: the message after the drop.** It says "no listing read states it yet", which is inaccurate when the refused
  listing did state it. A wording such as "the listing that states it is sold out" would be exact.
- **The same reply is missed on another fork-only path** ([sold_out_paths.py](evidence_Anthony/scripts/sold_out_paths.py),
  [out](evidence_Anthony/out/sold_out_paths.out); v16 and v17 behave the same).
  - **What happens.** `cart_basket` (D2's proven order) does not read a sold-out-on-add reply. It returns success,
    leaves the sold-out listing as the only line, and does not add it to `proven_refused`.
  - **The source shares half of it.** `run_cart`, which is identical to the source, behaves the same way.
  - **Status.** This is pre-existing and not v17's. It is recorded for the next version. It is the same class SR
    fixed in `silent_hold`.

## 5. The smoke, recounted

**Recounted from `episodes.jsonl`.**
- run76: **28/30**; the failures are `t-e622afe641` and `t-fc0b16b797`, both `request_not_met`.
- run77: **17/24 goals**, 2/6 complete.
- v16 recounted the same way: run74 26/30, run75 19/24.

**Two corrections to the attribution.**
- **The cola `t-3254025544` is not a V1c gain.** run76's events show no `sound_end` or conversion: a `silent_search`
  found no listing, and the model chose `p-69b1d52e8e6e` itself. The build log lists it as gained without naming a
  cause, which is consistent, but it should not be read as V1c evidence.
- **The `t-e622afe641` loss has no DF, V1c or SR event.** The only events are `fill_facts` and three questions, as
  the build log traces it.

**Against v16:** +2 replica and −2 basket goals. Every difference is traced to model variance or to a fill that
meets the task's rule. This is noise in both directions.

## 6. v16 or v17

| | v16 | v17 |
|---|---|---|
| Fork-only fill at the decline and end | P-A's widened rule (proven, then not contradicted) | the source's stated fits; `rebuild_cart` remains, never seen to run |
| Race-52 decline-fill endgame runs | the cause stays (2 runs) | removed at its cause |
| Decline-to-purchase conversion | key-absent lines block it | key-absent lines do not block it; race 51 +5 / −1, others 0 |
| Failed-swap advice | can name the refused listing; can leave two lines | fixed |
| Offline difference | — | 44/46 identical; cross-replay 36/36 equal |
| Smoke | 26/30, 19/24 | 28/30, 17/24 |
| Reviews / judge | three; addendum committed | this one; addendum needed |

**The expected race difference is about 0 to +1 pass for v17.** The case for v17 rests on mechanism, not on
measured passes:
- it is more source-ward;
- it removes a traced endgame shape;
- it fixes a newly reachable defect;
- it takes the favourable direction on declines.

The case for v16 is process: it has more reviews and a complete judge.

## 7. Residual risks (none blocks v17)

1. **`rebuild_cart`** keeps P-A's rule on one end path (section 2.1). Return it to the source later.
2. **`cart_basket`** does not read a sold-out-on-add reply (section 4). It is fork-only (D2).
3. **The decline path's harm is concentrated on one task.** In race 51, 27 of its 33 harms are on the decline-correct
   `t-0b7b9d5f91`: 13 fills, now the source's stated fits, and 14 purchases. In the race, 39 runs passed it by
   declining. v17 does not change this, and it bounds
   what any decline-path change can gain or lose in a race with such a task.
4. **V1c's reach through `decline_hold`** is not in the records (section 3.3).
5. **D3 (`silent_hold`) and D2 (`proven_basket`, `order_proven`)** stay fork-only.

## 8. Proposed v17 addendum to the race-53 pre-registration

**Unchanged.** LS, G1-2, G1-3 and their predictions carry over: v17 acts after the interview. So do the v16 endgame
bars (E-1 ≥ 3 or E-2 ≥ 2 falsifies).

**Baselines** from races 50-52 ([out](evidence_Anthony/out/decline_baselines.out)), as `train` / `sasu_v8`:

| Measure | 50 | 51 | 52 | Proposed for v17 |
|---|---|---|---|---|
| Decline-fill signature ending with no order | 0 / 0 | 0 / 0 | 2 / 0 | **0 expected; 2 or more falsifies "DF removed the fork's decline-fill endgame"** (the field shows up to 1 without DF) |
| Declines (passed / failed) | 34 (1 / 33) / 30 (2 / 28) | 60 (3 / 57) / 60 (4 / 56) | 33 (0 / 33) / 30 (0 / 30) | report; V1c predicts failed declines not above `sasu_v8` + 3 |
| Purchases on decline-correct tasks (failed) | 1 (1) / 0 | 1 (1) / 0 | none such | **report; 3 or more above `sasu_v8` falsifies V1c's premise in race worlds** |
| `not_the_best_option` | as in section 5.2 | | | report |

**Also, as the build log asks:**
- E-1 and E-2 are split by signature;
- `silent_hold` (SR) rests on the offline fixtures.

## 9. Answers to the build log's questions

1. **DF's reach.**
   - The fills are now the source's, by AST.
   - **One P-A path is left:** `rebuild_cart`, fork-only since v0 and never seen to run.
   - **Nothing the source keeps was removed.**
2. **V1c against the cola.**
   - Race worlds hide the validator's rule kinds, so the misfire cannot be split by `eq` against value.
   - Its race-51 effect is two rescued tasks against one harmed. One rescue is a pack-type rule, like the cola, which
     points the other way.
   - Since about 97% of `train`'s declines fail, the loosening is favourable except on decline-correct tasks.
     Measure those (section 8).
3. **SR's sold-out drop.**
   - Keeping the old line is right.
   - The message wording is a nit.
   - The same reply is unread in `cart_basket` (D2) and in the source-shared `run_cart`.
4. **VR's failure.**
   - **What a revised value test needs:**
     - a unit-normalised token match ("256GB" = "256 gb");
     - an in-order word match that allows hyphens and words between ("Platinum-Plated Sterling Silver" for "platinum
       plated silver");
     - every text field of the record rather than a fixed key list, keeping the negation and bare-figure rules.
   - **How to judge it.** Fit it on races 49-52, then judge it on race 53 as held-out data with the same bar (0
     passing orders moved off accepted listings with 20 steps left).
   - **The subtractive alternative should be judged beside it: D3-out.** In the race replay, `silent_hold`'s gain
     after F1 is small: 5 failing orders moved onto accepted listings over four races.
