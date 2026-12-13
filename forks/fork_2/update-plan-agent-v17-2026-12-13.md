# fork_2 update plan: agent v17 (draft, December 13, 2026)

Kevin's session.

**Status: draft.**
- **The instruction** (translated): "Keep v16 as the submission candidate, and write a v17 update plan draft that
  includes the problems the next updates must deal with."
- **Still open:** approval, and whether the reviews examine the draft first.

**Where it comes from.**
- [The assessment of the three v16 reviews](../../notes/review-fork2-v16-2026-12-13/assessment-kevin.md).
- The v14 and v15 review assessments.
- [The race-53 pre-registration](analysis/race53/preregistration-race53.md) with its v16 addendum.

**The starting point.**
- **v16** (`agent_v16.py`, `18a691d7…`) is the submission candidate: v15 (G1) + D1-out. All three reviews recommend
  it.
- **Race 53.** v16's race judge is pre-registered: LS, G1-2 and G1-3 for G1; falsify-only endgame bars for D1-out.

**The principle** (unchanged).
- **What a change may do.** It removes a defect seen in two or more worlds at its cause, or returns a fork-only
  departure that has a measured cost.
- **Subtract before adding.** A fork-only departure with no race gain returns to the source by default.
- **One change per version,** with the previous version as the control and `sasu_v8` as the standing control.
- **Judged by mechanism.** A change whose pass effect is below one race's noise is judged on pre-registered mechanism
  measures, never on passes alone.

## 1. v17: v16 with DF, the decline fill returned to the source, and nothing else

### What the fork does

**The path.**
- When the model calls the decline with few steps left (about `finish_keep()` + 3), or after the decline holds are
  spent, the fork holds the call. The held call uses no step, so race bodies do not show it.
- It then fills the cart in code: `refuse_holds → decline_hold → fill_at_decline → fill_empty_cart →
  cart_stated_fits`.

**What it picks.**
- **The fork's `cart_stated_fits`** (`agent_v16.py:11969-11985`) takes `ranked_fits`: proven listings first, then
  unproven ones that no record contradicts. With `read`, it falls further back to `unruled`.
- **The source's** (`control/agent_v8.py:11213-11228`, read as text) takes `stated_fit`: a listing whose record
  states every requirement, or nothing.

**What it tells the model.**
- **The fork's message** (`fill_at_decline`, `agent_v16.py:4737-4739`) is weaker: "Every requested item has an opened
  listing that no record contradicts … the opened listing with the best evidence".
- **The source's** claims a listing that states every requirement.

**Origin.** `ranked_fits` and the widened fill are fork-only since v0.

### The defect (two reviews, confirmed in code)

**The shape.**
1. The fork fills the cart with an unproven listing at the decline.
2. The model distrusts it and spends a step removing it.
3. It declines again; the shopper's relaxation note arrives; no step is left to order.

**Two worlds.**
- **Race 52, `w-0a1d70c91597`.** `t-427b025a79` and `t-88b1a1a9da` on `5FRa6j`: a fill, an empty cart, a refused
  decline, within 3 steps.
  - Train shows 2 such runs in races 50-52, against 0 for `sasu_v8`. Only train's ended with no order.
  - `sasu_v8` passed `t-427b025a79` on both validators, and train's other run of it passed too. The race-52 cost is
    about 1 run.
- **The replica world** (`t-e622afe641`, run16 and run46; a basket in run20): the model removed a filled line, then
  declined.

**The assumption that fails** is the one D1 shared: a code-made cart change will be kept by the model.

### The change (DF)

- **`cart_stated_fits` takes the source's form:** `stated_fit` only, with the source's budget handling. The `read`
  fallback to `unruled` goes too.
- **`fill_at_decline`'s message** returns to the source's text.
- **Code left without a caller is removed.** `ranked_fits` stays: other paths use it (`agent_v16.py:11721`, `11936`,
  `12638`, `12676`, `12691`). The `read` argument of `fill_empty_cart` is removed with its caller's use if nothing
  else needs it.
- **To verify at build:**
  - the callers of `fill_empty_cart` (`fill_at_decline:4733`, and the end path at `12781`);
  - whether the end path's message at `12662-12663`, "a cart line that no record contradicts", belongs to the same
    widened rule. If it does, it returns to the source with DF. If not, it is listed and left alone.

**What it may cost.** The passes that came from an unproven fill.
- **Locally:** 8 recorded fills put lines in the cart. The model ordered from the fill in 3: run19 (`t-e622afe641`,
  correct), run30 (a basket, correct) and run38 (a basket, incomplete).
- **The check to do first.** If those fills were proven listings, the source would have made them too, and the cost
  is 0.

### The judge (pre-registered here; frozen with the scripts at build)

**Offline:**
1. **The standard gates:** the build gate, team originality and the originality check (nothing added or changed that
   never runs).
2. **Every offline check against v16, line by line** (`full_suite.sh`). A changed output must be a decline-fill
   decision.
3. **A fill replay.**
   - **Scope.** The 8 recorded fills, at their recorded states: what v16 and v17 put in the cart, labelled by the
     replica.
   - **The bar.** v17 may drop an unproven fill. It must not drop a proven one.
4. **A fixture of the run16/run46 sequence:** a fill, then an emptied cart, then a refused decline. Under v17 no
   unproven line is filled.
5. **The cross-replay of v16's smoke** (run74, run75) on the v17 bytes. Every divergence must start at a decline-fill
   event.

**Paid:**
- **The smoke** on the exact bytes: the replica (30) and the six four-goal baskets, with v13's caps.
- **The stop condition.** Each goal v16 bought right and v17 loses is traced. A loss through a dropped unproven fill
  is DF's predicted cost: recorded, and not by itself a stop.

**In the race:**
- **The decline-fill signature:** a cart write right before a declined finishing call, then an emptied cart, within 3
  steps. Train against `sasu_v8` and the field. The bar is 0 such runs ending with no order.
- **E-1 split by shape.**
- **The decline counts and wrong declines,** against `sasu_v8`, as a report.

## 2. The problems the next updates must deal with (queue, in order)

Each is a later version with its own judge, one change per version.

| # | Problem | Where it was found | Proposed change | Its judge |
|---|---|---|---|---|
| 1 | **V1 left incomplete.** `ruled_out`'s key-absent clauses still decide `cart_sound` and `proven_picks` (the decline-to-purchase conversion) | Codex 1.2 (v13); the v14 and v16 reviews | Remove the key-absent clauses there, as V1 did at checkout | The race replay (E2's engine) on races 49-53; the replica's recorded states |
| 2 | **The hearing gap.** In race 52, train heard fewer held-back properties than `sasu_v8` under every E3 variant. G1 removes the lost slots; the remaining fork-only input is the lane order: `PLAN` rule 2, `spread_text` and the Haiku plan route | The v14 and v15 reviews; never-listed held-back properties favour the source 51/23 tasks over races 50-52 (confounded by P-D in 50-51) | Return the `PLAN` rule 2 group to the source's buyer-choice rule | Never-listed held-back properties, pooled over at least two races, task-paired, on full-budget runs. It starts after race 53 shows G1's effect |
| 3 | **`silent_hold` names a listing the store just refused.** This is newly reachable for cheapest picks since D1-out (`pick_swap`'s guard used to stop it); never observed | Wesley's v16 review | A one-line guard in `silent_hold` | A fixture |
| 4 | **`silent_on` is loose and blind in places:** F1's value-only fallback (and v13's text test) accepts "Waterproof: No" for "waterproof"; "X or Y" values are not split | The v14 review (Wesley 3.2-3.5) | One strict rule for the text and facts tests, from GUIDE's own text: the whole value, no bare figures, "K: V" parsed | `d123_replay`'s D3 rows; the race replay's heard half |
| 5 | **The basket brief gives a sibling's cheapest rule to the wrong item** (40 of 44 basket runs) | Wesley's v16 review | Trace the brief reading that sets `item_pick`; `wider_hold` reads the brief's pick | The basket smoke; a brief fixture |
| 6 | **The key-name assumption** in `need_holds`, `need_stated`, `prop_pairs` and `ruled_out`'s shelf test (30 accepted-line pairs read unproven in races 49-51) | Wesley's v14 review | None in the proof gates, which must stay strict; record it | — |
| 7 | **Source-shared defects:** the bundled-question settle (it cost `t-20fcb00ff0` in v16's smoke, and the cola task); the literal statement hold (`t-3254025544`); the emptied-cart commit (`E49`) | The v15 and v16 reviews | None until a race-shaped judge exists. The capture-path re-ask was refuted on race data | — |
| 8 | **Cheapest-pick rescues lost with D1-out** (about 0.5 replica goals per run) | The v16 reviews | If they are wanted back, start from the source's disciplined late swap (after a refused checkout, with an independent check, checking out in the same handling) or the cart check's `better` listings. A step-guarded D1 (`tail()` + 6) is recorded as an alternative | The replica swap counterfactual; E-1 to E-4 |

## 3. Instruments and records (not agent changes)

- **Race 53, after it completes.**
  - Harvest it (wait for the detail release).
  - Run the pre-registered judge: section 2 for v15/v16 and the v16 addendum (section 5).
  - Report LS by kind, G1-2, G1-3, G1-4, E-1 to E-4 split by signature, C-1 and `not_the_best_option`.
- **The replay engine** (`e2-judge/replay/engine51.py`) still maps roles by name. Derive them per world as
  `g1_race_measures.py` now does, and rebuild a race's replay inputs only after its roles read. Race 52's first
  inputs were built too early.
- **`field_silent.py`** stops only when a world reads zero orders. Add a coverage threshold.
- **The cart reader.**
  - **What it misses.** `membership.cart_lines` prefers `line_count` only, so race 51's `w-4b2b46` views
    (`charge_amount` beside `pieces`) stay unread.
  - **The fix.** Choose the count candidate whose price × count equals the cart total.
- **M1** is refitted on races 49-53 with a wording-free reply classifier (pacing pools by spread), and judged on a
  later race before any use.
- **The suite.**
  - Retarget `review_v4_cases` C5/C6 and `review_v5_cases` B6 to `swap_line`, which `silent_hold` still uses.
  - Add `-B` to the three child launches (`authority_r1_r2`, `purchase_validation`, `review_v5_cases`).

## 4. Order and spend

1. **v17 (DF):** build, the offline gates, the smoke, freeze, reviews.
2. **Race 53's judgement,** when its details are released. Its result does not gate v17, because DF acts at the
   decline, not in the interview. It decides whether queue item 2 starts.
3. **The queue of section 2,** one version at a time, in the order shown unless race 53 says otherwise.

**Spend.**
- **The ledger.** D-F2-1 is at $14.8958 of $15.25.
- **The raise.** v17's smoke, at v13's caps ($0.82), needs D-F2-1 raised to about $15.75. The expected spend is
  about $0.50. It is decided with the plan's approval.

## 5. Decisions

| Item | Decision |
|---|---|
| v16 as the submission candidate | The user, December 13 |
| The record corrections after the v16 reviews | Approved and made (`ca0f5f6e0`) |
| The race-53 judge repairs and the v16 addendum | Committed (`5531984b3`) |
| DF as v17's one change | Proposed |
| Approval of this plan | Pending |
| Reviews of the draft before the build | The user's choice |
| D-F2-1 raise to about $15.75 for v17's smoke | With the plan's approval |
