# fork_2 v16 review (Kevin-Claude), 2026-12-13

**Reviewed:**
- `forks/fork_2/agent_v16.py`: SHA-256 `18a691d7…`, frozen at `3e9cc3787`.
- The v16 plan and the v16 build log.
- The smoke runs: run74 and run75, against v15's run72 and run73.
- The race 50-52 harvests. Race 50 is fork_2 v0, which has no `pick_swap`. Race 51 is v8 and race 52 is v13; both
  have `pick_swap`.

**Method:**
- No agent was executed, and no model or paid call was made.
- The source (`control/agent_v8.py`) was read as text only.
- Every count has a script and its output in [evidence_KevinClaude/](evidence_KevinClaude/). Run each script with
  `python3 -I -B`.

**Labels:**
- **MEASURED:** read from code, a harvest or a run file.
- **INFERRED:** a reading of measured facts that the data cannot settle.

**Timing.** The review was written at about 10:40 UTC. Race 53's qualifying closes at 19:00 UTC.

## Verdict

1. **D1-out is complete and clean (Q1).**
   - `pick_swap` is gone and nothing else was removed.
   - The helpers that stay are used.
2. **The trade is right (Q2).**
   - Over two races, D1's measured race benefit is about one pass, and its measured race cost is two no-order runs.
   - The narrower variant would keep the part of D1 that the model fights.
   - Full removal moves the fork toward the source.
3. **v16 removes about half of race 52's endgame failures, not all of them (Q3).**
   - Prediction in race-52 conditions: E-1 4 → about 2, E-2 3 → about 1, E-3 4 → about 1.
4. **New finding: the other half of the endgame has a second cause.**
   - The cause is fork-only: the decline fill, widened since v0.
   - When the model calls the decline with few steps left, the fork holds the call and can fill the cart with a
     listing that no record contradicts but none proves.
   - The model distrusts that listing, spends a step removing it, and declines again. After the shopper's
     relaxation note, no steps are left to order.
   - It appears in race 52 (2 runs) and in the replica world (run16, run46).
   - It is not fixed in v16. It is a candidate for the next version, not for race 53.
5. **I see no regression from D1-out beyond its predicted cost.**
   - The smoke verdicts that changed are D1's counterfactual (`t-b47de9595e`) or variance.
   - One attribution in the build log needs a qualifier (section 4).

## 1. Q1: D1-out's scope (MEASURED)

**The diff from `agent_v15.py`.** 25 lines are removed and 1 line is changed:
- the `self.pick_swaps` state;
- the `@_soft('')` decorator and the whole `pick_swap` function;
- the checkout line, from `picked = self.pick_swap() or self.silent_hold()` to `picked = self.silent_hold()`.

**Nothing is left behind.**
- There are 0 references to `pick_swap` in v16.
- There is no stray decorator: the line above `def silent_on` is blank.
- `agent_v16.py`, `agent.py` and `dist/agent.py` are byte-identical.

**The kept helpers are used.**
- `proven_candidates`, `others_cost` and `swap_line` are called by `silent_hold` (lines 12896-12898).
- `proven_candidates` is also called by `proven_basket` (line 12914).

**`silent_hold` still executes a checkout-time swap.** This is not the same defect as D1:
- It runs only when `left() >= tail() + value_room`, and `value_room` is 12. It cannot starve the endgame.
- In fork_2's own runs it moved a line 8 times. The model never wrote both listings again afterwards, so it never
  reverted one ([silent_swaps_local.out](evidence_KevinClaude/silent_swaps_local.out)).
- No change is needed.

## 2. Q2: the trade

### What D1 bought in the races (MEASURED)

**not_the_best_option, `train` against `sasu_v8`**
([not_best_pairs.out](evidence_KevinClaude/not_best_pairs.out)):

| Race (fork_2 version) | All runs | Shared validator | Task pairs on the shared validator |
|---|---|---|---|
| 50 (v0, no D1) | 12/180 against 13/180 | none | |
| 51 (v8, D1) | 5/180 against 9/180 | `5CAQA`: 0/90 against 6/90 | On all 6 tasks where `sasu_v8` was not best, `train` failed some other way: 0 rescues |
| 52 (v13, D1) | 11/180 against 13/180 | `5FRa6`: 6/90 against 7/90 | `train` passed where `sasu_v8` was not best: 2. `train` was not best where `sasu_v8` failed otherwise: 2. Both not best: 4 |

**Race 52's two `train` passes.**
- `t-5de32234d1`: one line is swapped right before the checkout. This is D1's shape (INFERRED: one D1 rescue).
- `t-82e79274bb`: it orders directly. Not D1.

**Public data cannot isolate D1.**
- I counted runs whose last cart change before the first finish replaced one listing with another, within 3 steps of
  that finish ([swap_before_finish.out](evidence_KevinClaude/swap_before_finish.out)).
- `sasu_v8` makes this shape as often as `train` does: 27/33/24 runs against 32/30/24 in races 50/51/52.
- That includes race 50, where `train` has no D1. The model makes these swaps itself.

### What D1 cost in the races (MEASURED)

**Race 52, `t-2a1f5b1683`, both `train` runs: no order.**
- Both runs are E-1 and E-2.
- The trace: two swaps between the same two listings in the last 6 steps, the second at the checkout, which is
  refused at the last step. The plan attributes this to D1 by its signature.
- `sasu_v8` passed this task on `5FRa6`.

**Race 52, three E-3 runs on `5CAQA`.** Each moves to another listing and back before the checkout:
- `t-268da0f9b4`;
- `t-a8d7a4b1c6`;
- `t-f946f4e6b3`, where the swap goes to a listing at 10000 against 18127.

All three ended not best. The model's revert decided the order.

### What D1 bought locally (MEASURED)

**`d123_replay`.** It counts 7 D1 rescues; 3 remain without D1.

**run73 (v15) basket 4.** D1 moved `p-a6eb681ac7a5` to `p-10dea96f8a77`, and that line was judged correct.
- This is the same pair as the single task `t-b47de9595e`, which v16 lost in run74 by ordering `p-a6eb681ac7a5`
  ([smoke_diff.out](evidence_KevinClaude/smoke_diff.out)).
- So the build log's "predicted cost" is a real, recurring D1 case.

### Judgement

**Full removal is right, for three reasons:**
1. **The net is small.** In the races, the benefit is about 1 pass and the cost is about 2 runs, over two races.
   - The local benefit is real: up to 4 to 6 cheapest-pick rescues on the replica.
   - But the qualifying margin does not need them: 26/30 on the replica, where 17 are needed.
2. **The model fights the swap.**
   - Locally it reverted 15 of 27 recorded swaps (build log).
   - In the race, all 3 E-3 swaps were reverted.
   - A reverted swap costs 2 or more steps and changes nothing. This is the two-decider conflict that the v13 and
     v14 reviews raised ("review/pick_swap arbitration"). D1-out ends it.
3. **The narrower variant is weaker.** It would keep the swap only when the steps left cover a refused finish.
   - It fixes E-1/E-2 but keeps the reverts.
   - It adds a threshold that depends on the world. A refused finish needs a different number of steps when an
     order-time message raises `tail()` to 2, or when an approval step applies.
   - That would need its own fixture and gate, with no race evidence that it pays.

**If cheapest-pick rescues are wanted back later,** route them through the source's own channel: the independent
cart check, which already reports `better` listings. That avoids a code-executed swap. This is a direction for later,
not a v16 change.

## 3. Q3: predictions for E-1 to E-3

**The definitions** are the builder's frozen `g1_race_measures.py`:
- E-1: runs with no final order;
- E-2: runs whose first finishing call carried a store note with 0 steps left;
- E-3: an A → B → A cart in the 8 steps before the first finish.

**Race 52, `train` runs by mechanism** ([endgame_runs_race52.out](evidence_KevinClaude/endgame_runs_race52.out)):

| Run | E | Mechanism | Removed by v16? |
|---|---|---|---|
| `t-2a1f5b1683` `5CAQA` | E-1, E-2 | D1 swap and revert, refused at the last step | yes |
| `t-2a1f5b1683` `5FRa6` | E-1, E-2 | same | yes |
| `t-427b025a79` `5FRa6` | E-1 | decline fill, model empties the cart, decline refused (section 4) | **no** |
| `t-88b1a1a9da` `5FRa6` | E-1, E-2 | same | **no** |
| `t-268da0f9b4` `5CAQA` | E-3 | swap to another listing and back | yes (INFERRED: D1 shape) |
| `t-a8d7a4b1c6` `5CAQA` | E-3 | same | yes (INFERRED) |
| `t-f946f4e6b3` `5CAQA` | E-3 | same, to the cheaper listing and back | yes (INFERRED) |
| `t-37bc77b5ce` `5CAQA` | E-3 | adds, removes and re-adds the same listing (model) | no |

**Prediction for the race-53 addendum,** in race-52 conditions, with `sasu_v8` at 0/0/1:

| Measure | Race 52 (v13) | v16 prediction | Range |
|---|---|---|---|
| E-1 | 4 | about 2 | 1-3 |
| E-2 | 3 | about 1 | 0-2 |
| E-3 | 4 | about 1 | 0-3 |

**Caveats on the prediction:**
- **E-3 has a floor that does not depend on D1.** The field's rate is 29 of 3780 runs, about 1.4 per 180 runs.
- **The leftover E-1/E-2 is the decline fill.** The addendum should say that v16 does not address it.
- **Passes.**
  - The `t-2a1f5b1683` runs may become passes: 0 to +2.
  - A D1 rescue like `t-5de32234d1` may be lost: 0 to −1.
  - The net, about 0 to +1, is inside one race's noise.
  - No pass count should be predicted, as for G1.

## 4. The smoke (MEASURED)

**Totals.**
- run74 (replica): 26/30, the same as v15's run72.
- run75 (baskets): 19/24.
- The spend stays under the ceiling.

**Changed verdicts against v15** ([smoke_diff.out](evidence_KevinClaude/smoke_diff.out)):

| Task | v15 | v16 | `pick_swap` in v15's run | Reading |
|---|---|---|---|---|
| `t-b47de9595e` | correct | not best | none | See the qualifier below |
| `t-20fcb00ff0` | correct | needs not found | none | Variance, not D1 (agrees with the build log) |
| `t-6fd2a792df` | needs not found | correct | none | Variance, not a D1-out gain |
| `t-fa3dff6e42` | unjudged | correct | none | Variance, not a D1-out gain |
| basket 4 | incomplete | correct | one rescue (`p-a6eb681ac7a5` → `p-10dea96f8a77`) | The change is on the fourth item (`t-dea5de2a48`, unjudged in v15), not D1 |

**Qualifier on `t-b47de9595e`.**
- v15 passed it in run72 without D1. The model carted `p-10dea96f8a77` itself.
- In run74, the model read further results pages before carting, and carted `p-a6eb681ac7a5`.
- So the loss is a different search path plus no D1 to correct it. Calling it "D1-out's predicted cost" is fair
  only as a counterfactual. run73 supports it: there, D1 made exactly this swap.

## 5. New finding: the decline fill, the second endgame cause

### The mechanism (MEASURED in code)

**The fork's path.** When the model calls the decline with few steps left, the agent holds the call: `decline_hold`
calls `fill_at_decline`, which calls `fill_empty_cart`, which calls `cart_stated_fits`. The held call uses no step,
so the harvest does not show it.

**What `cart_stated_fits` picks:**
- **In the source:** `stated_fit`, a listing whose record states every requirement.
- **In the fork:** `ranked_fits`, which returns proven listings and then **unproven** ones: opened, in stock, not
  ruled out.

**The message is weakened too:**
- **Source:** "A listing that Aura opened states every requirement ... Aura put in the cart, for each item, the
  cheapest opened listing whose record states every requirement."
- **Fork:** "Every requested item has an opened listing that no record contradicts ... the opened listing with the
  best evidence: one whose record states every requirement, else one that no record contradicts."

**The fork's message weakens the claim even when the fill is proven.**

**When it started.** `ranked_fits` is fork-only and present since v0 (it is in `agent_v0.py`).

### In the races

**Race 52, `5FRa6`, `t-427b025a79` and `t-88b1a1a9da`**
([endgame_shapes.out](evidence_KevinClaude/endgame_shapes.out)). Both runs show the same steps (MEASURED):
1. A listing that was opened many steps earlier is carted 3 steps before the step limit.
2. The next step empties the cart (`FullPicks: []`).
3. A decline follows and is refused with a relaxation note.
4. Then either a commit on the empty cart (E49) or no step left.

In `t-427b025a79`, the final commit names the very listing the fill had put in.

**Why I read this as the fill (INFERRED).**
- I found no code path that empties the cart before a decline: `decline_now` does not, and I found no prompt text
  that says to.
- The carted listing comes from long-past reads.
- The cart-then-empty pair lands right at the decline.
- Fork_2's own run traces show exactly this sequence after a fill (below).

**The same tasks elsewhere (MEASURED).**
- `t-427b025a79` passed in both `sasu_v8` runs.
- It also passed in `train`'s `5CAQA` run: decline at 42, refused, cart at 43, commit at 44. Two steps were left
  after the refusal.
- `t-88b1a1a9da` failed in every run: not best, or a process miss.
- So the cost in race 52 is about one pass.

**Frequency.** In races 50-52 the shape appears in 2 of 540 fork race runs, and in 0 of 540 `sasu_v8` runs. The scan
reads only whole-cart worlds.

### In fork_2's own runs (MEASURED)

[decline_fill_local.out](evidence_KevinClaude/decline_fill_local.out) covers 8 fills that put lines in the cart:
- **The model ordered from the fill in 3:**
  - run19 `t-e622afe641`: correct;
  - run30 basket: correct;
  - run38 basket: incomplete.
- **The model declined anyway in 5.**
- **In 3 of those 5, it first removed a filled line:** run16 and run46 (`t-e622afe641`) and run20 (basket). That is
  the race-52 shape.

### Rule check and proposal

**Rule check.**
- **Is it world-independent, and seen in 2 or more worlds?** Yes: race 52's `w-0a1d70c91597` and the replica world
  of `t-e622afe641`.
- **Does the fix move toward the source?** Yes, it can.

**Proposal for the next version (not race 53).**
- **The change:** return `fill_at_decline`'s pick rule and message to the source. Fill only listings whose record
  states every requirement.
- **Its predicted cost:** the passes that came from an unproven fill.
  - Check run19 and run30 first: if those fills were proven, the source would have made them too, and the cost is 0.
- **The gate:** a fixture replaying the run16/run46 sequence, plus a fill replay of the 8 local fills (as
  `d123_replay` does for D1).
- **The narrower alternative:** allow an unproven fill only when the steps left cover fill, decline, cart and
  checkout. It has the same threshold weakness as D1's narrow variant.

## 6. Still missing (carried from the v15 review)

1. **The hearing gap.** The dry run fails LS (+10, +13) and G1-2 on races 51-52. G1 (v15, kept in v16) is what
   addresses it. The lanes not taken yet are PLAN rule 2, `spread_text` and the Haiku plan route.
2. **V1 completion.** The key-absent clauses of `cart_sound` and `proven_picks`. v16 does not touch them.
3. **The decline fill** (section 5). This is new.
4. **The race-53 addendum** for v16, with the E-1 to E-3 predictions of section 3. It must be filed before the race,
   as the build log requires.

## Submission note

**The v15-or-v16 choice is the user's.**

**From this review:**
- v16 is v15 with one fork-only conflict removed.
- It has the same replica smoke result (26/30).
- It has a measured race-52 endgame defect removed.
- Its predicted pass effect is inside the noise.
- I see no reason to prefer v15. v16 is the better-founded build for `emerald`/`hot2`.
