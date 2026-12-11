# Review of fork_2 v9 (`agent_v9.py`, `84ad97c0`) by the root-cause principle

**What was reviewed.**
- `forks/fork_2/agent_v9.py`, frozen at `3c0c13380`: 815,534 bytes, SHA-256 `84ad97c0…`, the same bytes as `agent.py`
  and `dist/agent.py`.
- The [agent_v9 plan](../../forks/fork_2/update-plan-agent-v9-2026-12-11.md), the
  [build log](../../forks/fork_2/build-log-agent-v9.md), and the replica's new shopper (`tests/r20_replica_world.py`,
  variant `subject_shopper`).
- The baseline is v8 (`agent_v8.py`, `1dab23ef…`), submitted for race 51.

**Reviewer.** Wesley's session, December 11, 2026, about 18:25-19:50 UTC.
- An independent code review of the agent diff ran in parallel.
- Every finding of it that is reported below was rerun here on v8 and v9.
- Its scripts are in [scripts/code_review/](scripts/code_review/), and their outputs in
  [out/code_review_cases.out](out/code_review_cases.out).

**The principle.** As in the v3-v8 reviews, a change passes when it removes an invariant defect at its cause. A rule
that matches one world's wording or catalogue is not a fix.

## 1. Summary

| | |
|---|---|
| **The post-qualifying defects** | <ul><li>**Q1:** the instrument is rebuilt on the measured rule, with known biases.</li><li>**Q4, Q5 and G2:** fixed for the cases that showed them, but each was built wider than its case (V2-V4 below).</li><li>**Q2:** fixed after a reveal; after a no-preference reply, kept as a measured search policy.</li><li>**Q3:** consecutive blocks chosen. The direction holds in both worlds and under drawn decoys; the size is a few plan-points, and the race-calibrated model disagrees.</li></ul> Section 2 and section 3. |
| **Also fixed** | <ul><li>P2: a stated requirement is re-checked before `finish` buys.</li><li>P3: a slot-check line no longer proves an approval.</li><li>P4: D2 runs the choose step.</li><li>H1: unit conversion, item ownership and withdrawals in the hearing.</li><li>H2: the quiet path needs a no-preference reading.</li></ul> Their checks pass, and v8 fails them. |
| **New defects with race exposure** | <ul><li>**V1 (high): the title preference (Q6) demotes the cheapest correct listing.** On every recorded order: 1 correct order turned wrong at checkout, 4 D2 picks turned from correct to `not_the_best_option`, and 0 gains. The cause is the possessive "Men's" read as the size value "s", together with a precedence over the cheapest rule.</li><li>**V2 (high): `step_ask` rewrites every choose-stage gate message.** A step that asks the shopper something else (a delivery slot, a brand) is replaced by the next interview property, and the step is never done.</li><li>**V3 (high): P5 replaces every order-stage gate message when an approval step is due.** Another order-stage step (confirming an address, telling the brand) is never done. In the two-step case the same approval question is sent three times and uses every message.</li><li>**V4 (medium): `twin_pair` pairs different properties** ("table size" with "table features", "shoe size" with "shoe type"). It also re-asks a property the shopper or the request has already settled.</li></ul> |
| **New defects with low exposure** | <ul><li>**V5:** P1 reads an "each" budget as covering all units of a line, while the rest of the code reads it per unit. A 2-unit line within the per-unit limit is declined. No recorded request has this shape.</li><li>**V6:** P1 is not on the loop's own checkout, though the plan lists it first. An over-budget cart is still bought on the third checkout, as in v8.</li><li>**V7:** H1 drops "100 mbps" heard from "At least 100 Mb/s".</li><li>**V8:** P1 has no unit-mismatch guard.</li><li>**V9:** PLAN's new premise contradicts itself.</li></ul> |
| **Regressions elsewhere** | None. All 38 agent checks pass. The earlier review cases give v8's outcomes, except P4's intended change. The gate and the team check pass. |
| **Verdict** | **v9 should not replace v8 as it stands.** <ul><li>V1 turns correct orders wrong on the record and gains nothing.</li><li>V2 and V3 can turn every task with a choose-stage question step, or with a second order-stage step, into a process miss. Race shoppers check process.</li></ul> All four high and medium defects are narrow, and each has its judge below. A v9.1 that fixes V1-V4 keeps every gain listed above. |

## 2. The post-qualifying defects (Q1-Q5) in v9

| Defect | v9's change | Verdict | Evidence |
|---|---|---|---|
| **Q1, the instrument** | `SubjectShopper` (`subject_shopper` variant): recorded questions keep their recorded replies, and a new question is answered for the first listed subject | **Fixed at its cause**, with three biases | Its judge: alone 99.1% (record 99.1%), first of several 85.1% (87.9%), after others **37.6% (46.0%)**, not named **0.0% (12.7%)**. The paid calibration (run53) reproduces v8's three losses and v0's three wins. |
| **Q2, settle** | After a reveal, the properties behind the answered one stay open; after a no-preference reply every listed property is still settled | **Partly fixed, by a measured policy** (section 3.2) | `settle_replay.py` on v9: the dining set and the router both recover their held-back properties ([out](out/earlier_reviews_on_v9.out)) |
| **Q3, the lead allocation** | Consecutive blocks (v0's layout) | **Direction supported in both worlds, size not established** (section 3.1) | |
| **Q4, a step message without a property** | `step_ask`: the step's choice question names the next planned property, with up to three values | **Fixed for the shelf offer, but applied too widely** (V2, section 7) | The builder's cola replay: "Which pack type would you like: single or multipack?" reveals in 20 of 20 seeds |
| **Q5, twin keys** | `twin_pair`: twins named together, the categorical first; a twin must differ in more than spelling | **Fixed for pack type, but pairs different properties elsewhere** (V4, section 7) | `twin_pair` 2/2, `twin_keys` 4/4 |
| **G2, the reversed approval question** (v8 review) | P5: the code writes the approval question | **Fixed by construction, but P5 also replaces other order-stage messages** (V3, section 7) | The gate model proposed "Is there anything you would like to change before I place the order?"; v9 sent "Before I place the order: The basket holds 1 line, total 3500. Shall I go ahead?" |
| **G1, refusals in other words** (v8 review) | none (accepted trade) | Unchanged, as accepted | `refusal_paths.py`: the same five fall back to v6 |

**The instrument's biases**, recorded for whoever reads its numbers:
- **Fixed decoys.** A measured name is a decoy or not by majority vote, in every episode. The record shows the same
  name blocking in some episodes and passing in others: wifi standard before network blocks 9 of 16. This is why
  "after others" is 37.6% against the record's 46.0%. It penalises properties listed behind others, in every layout.
- **Synonyms score nothing.** A question that names a held-back property in other words ("serving format",
  "connectivity type") never reveals, where the record shows 12.7% of such questions revealing. A change that names
  properties by store synonyms rather than the shopper's word would look worse on the instrument than it is.
- **One recorded reply is not enough.** A question recorded fewer than three times is answered by the rule, not by
  the record. This is a reasonable choice, and it is stated so it is not mistaken for a recorded result.

## 3. The interview: what the measurement supports

### 3.1 Q3: consecutive blocks over A'

**The builder's measurement** (`checks/lead_allocation.py`): 13 requests with known points, with recorded plans from
probe03 and probe04. On v9 (consecutive blocks), against v8 (A'):
- practice world (hold-out): 23/32 against 19/32;
- qualifying: 23/32 against 20/32.

**Rerun here, with the decoys drawn per episode** ([alloc_robustness.py](scripts/alloc_robustness.py)):
- each measured name is a decoy in each seed with the share of episodes the record shows it blocking;
- the rest of the check is unchanged.

| Decoys | Practice | Qualifying |
|---|---|---|
| The builder's majority rule ([out](out/alloc_majority.out)) | 23 against 19 | 23 against 20 |
| Drawn per episode ([out](out/alloc_drawn.out)) | 23 against 19 | **24.8 against 21.0** |

**The direction holds.** The instrument's first bias does not produce it.

**How large the evidence is.**
- **The effective sample.** Each task has 2 distinct plans: the two recordings of each probe gave the same plan.
  probe04's plans name only three properties, where the layout barely matters. So the evidence is in about 13 long
  plans per world.
- **The practice world.** v9 is ahead on 3 plan-points and behind on 1, net +2 of 16. One task, `t-559c052a99`,
  gives most of it.
- **Qualifying.** Ahead on 3, behind on 1.5.
- The two worlds agree in sign; the size is a few plan-points.

**The race-calibrated model disagrees.** `checks/race_shopper.py` ([out](out/race_shopper_v8_v9.out)) uses position
rates and pacing measured in races 49 and 50, with no decoy list:

| Plans | v8, race 49 / race 50 | v9, race 49 / race 50 |
|---|---|---|
| probe03 (long plans) | 44% / 54% | **39% / 48%** |
| probe04 (three properties) | 44% / 54% | 43% / 57% |

- **The builder's reading.** That model has no decoys. This is right as far as it goes: it cannot represent the
  mechanism by which consecutive blocks win, namely common top-ranked properties blocking as decoys.
- **But its rates are race measurements.** They hold whatever decoys did on average in the race. Where the two
  models disagree, neither is ground truth for race 52.

**The verdict on Q3.**
- **Acceptable, and the better-supported choice.** It is chosen on the mechanism the practice world's code and the
  qualifying record both show. It is confirmed on the hold-out world, and it survives the decoy randomisation.
- **Not established as a gain.** Do not read it as one.
- **To learn in the race,** record per-position reveals for v8 (race 51) and v9, if submitted.

### 3.2 Q2: a no-preference reply still settles every listed property

- **v9's rule.** After a reveal, the properties behind the answered one stay open, which removes the router case's
  defect. After a no-preference reply, every listed property is settled.
- **What it claims.** Read as a belief, it is still the false assumption of Q2: the reply proves only that the first
  listed property is not held back.
- **What it is.** The builder measured it as a policy. With consecutive blocks, re-asking a property that followed a
  no-preference lead shifts every later block and loses more than it gains: `blocks_i2` 15 and 20, against 23 and
  23.
- **The verdict.** Accepted as a search policy (move on to new properties rather than re-test blocked ones), and
  sound by the measurement.
  - The code's name for it is `lane_used`. Its trace should say "passed" rather than "settled", so that no later
    reader takes it for knowledge about the shopper.

### 3.3 PLAN's corrected premise is self-contradictory

v9 adds: "A message is answered for one property only: the first one it names that the shopper has a view on, so a
property named after a 'don't mind' one goes unanswered."
- **The two halves state different rules.**
  - A decoy is a property the shopper has no view on that still takes the message ("don't mind").
  - Under the first half, the shopper would pass over it and answer a later property. The second half says the
    opposite.
- **The record supports the second half** (material before table base, 0/13).
- **Not measured.** The measurement replays recorded plans, so it did not judge this sentence. Its effect on the live
  planner is unknown.
- **The fix.** "… the first one it names that the shopper holds as a subject; a property it holds without a view
  draws 'don't mind' and the rest of the message goes unanswered; a property it does not hold is passed over."
- **Severity.** Low.

## 4. V1 (new in v9, high): the title preference demotes the cheapest correct listing

**What the code does.**
- `title_conflict` (v9 13192) flags a listing when its title's words contain another observed value of a required
  key: any value of that key on a read listing, other than the wanted one.
- Two places use it:
  - **D2's order.** `proven_candidates` (13190) sorts by `(title_conflict, price)`, so a flagged listing goes behind
    every unflagged one, whatever its price.
  - **The checkout loop.** `title_swap` (13208) runs at checkout before `pick_swap` (14030). A carted line that is
    flagged is swapped for the first unflagged proven candidate.

**The case.** `t-a9bf915ffc`: requirements "size: large" and "sleeve length: not short", cheapest rule.
- The cheapest proven listing is "Pro Club **Men's** Heavyweight 13oz Crew Neck Fleece Sweatshirt" (3199), labelled
  correct.
- Its title's words include "s", from the possessive. "s" is an observed value of `size` (small). So the title
  "conflicts", and the 3353-cent "No Mistake" Crewneck, labelled `not_the_best_option`, goes first.
- See [d2_pick.py](scripts/d2_pick.py) and its output below.

**Over every recorded replica order** ([title_swap_replay.py](scripts/title_swap_replay.py),
[out](out/title_swap_replay.v9.out)):

| | Count |
|---|---|
| `title_swap` moved a correct order to `not_the_best_option` | **1** (run37) |
| `title_swap` moved an order to a correct one | 0 |
| D2's first proven candidate is no longer the cheapest: correct → `not_the_best_option` | **4** (run27, run29, run35, run37) |
| Orders kept | 428 |

`d123_replay` shows the same thing ([v8](out/d123_replay.v8.out), [v9](out/d123_replay.v9.out)):
- "turned into a correct order" falls from 7 to 4;
- the three D2 baskets for the `request_not_met` episodes of `t-a9bf915ffc` become `not_the_best_option`.

The check still prints "passed", because its bar counts only orders labelled correct that turn wrong, and it does not
replay `title_swap`. So the regression went unseen.

**Why it is a defect.**
- **It breaks the pick rule.** Under a cheapest rule a dearer listing is not "equally eligible", which is the plan's
  own condition for the preference (section 5: "among candidates that are equally eligible"). The code puts the
  preference before price.
- **Its evidence is a string match on words.** A one-letter value ("s", "m", "l") or a one-digit shoe size matches
  any title word that happens to equal it. In the replica catalogue:
  - 74 of 1,453 titles carry a possessive ("Men's", "Women's");
  - about 500 listings carry one-letter size values.
- **The race's apparel and shoe tasks are exactly where it fires.**

**What it gained.** Nothing on record.
- The target, `t-6d9462687c`, was not helped in the smoke: no read listing's table base said "legs".
- The plan itself rejected the hard form of this rule on the labels: 13 `request_not_met` listings flagged, but also
  8 correct ones.
- Its soft form was listed as "a candidate (not built until judged)", with a replay as its judge. The replay above is
  that judge, and it says the preference costs correct orders and gains none.

**The cause.** "A title word equal to another observed value of the key is a conflicting claim." Two assumptions fail:
- the words of a title are not values;
- a preference among equals was implemented as a precedence over the pick rule.

**Direction.**
- **Take Q6 out of v9.** Remove `title_swap` from the checkout path, and `title_conflict` from `proven_candidates`'
  sort key. Its own judge (the labelled replay) does not support it.
- **If it is kept,** it needs all of the following:
  - it applies only among candidates tied on the pick rule;
  - it matches whole multi-character values, never single letters or digits;
  - it passes the labelled replay with no correct order lost.

## 5. Checks this review reran

All on `84ad97c0` ([checks_on_v9.out](out/checks_on_v9.out), [gate_team_v9.out](out/gate_team_v9.out)).

- **Gate** (`build_fork.py --line fork_2 --all-public`): `ok`, 815,534 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.778.
  - `dist/agent.py` is `84ad97c0` before and after.
- **Team originality:** at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks.** All 38 agent checks pass on v9, compared with v8 on the same inputs.
  - **The new or changed checks** pass where v8 fails: `approval_proof` 4/4 (v8 3/4), `hearing_layer` 13/13 (6/13),
    `purchase_validation` 7/7 (1/7), `title_preference` 3/3 (2/3), `twin_pair` 2/2.
  - **Outputs that changed:**
    - `d123_replay`: V1, section 4;
    - `review_v5_cases`: `f1_choose` now sends the choose step before D2 carts, P4's intended change.
  - `subject_shopper` passes.
- **The earlier review cases** ([earlier_cases_on_v9.out](out/earlier_cases_on_v9.out),
  [earlier_reviews_on_v9.out](out/earlier_reviews_on_v9.out)):
  - **The 15 v4-v5 cases** give v8's outcomes. The stock-out traces lose `proven_order_unmatched`, because P1 stops
    the basket first, and the outcome is the same. `f1_choose` sends the step (P4).
  - **The v6-v8 review scripts:**
    - `false_hold`, `repeated_no`, `r2_item_keys` and `refusal_paths` give v8's outcomes.
    - `polarity` can no longer occur (G2).
    - `model_gate_told`'s "wool" row is bought offline. That needs the check model, which P2 consults. The builder's
      `purchase_validation` judges it with a fixed check reply: no purchase.

## 6. The paid record (the builder's runs)

- **The calibration (run53).** It partly meets its judge. The interview measure ranks v0 (6/8) above v8 (3/8), and
  v8's three held-back losses are reproduced. The correct count (v0 25, v8 26) does not rank them as the real
  qualifying did, within one run's spread.
- **The smoke (run54-56).** 25/30 (v8 26/30), and held-back reveals 4/8 (v8 3/8). Baskets: 3/6 complete for both.
- **What the smoke did not see.** V1 needs a cheapest apparel task whose cheapest fit has a possessive title. None
  came up in run54.

## 7. V2-V9: the code review's findings, confirmed

Each was rerun here on v8 and v9 ([out](out/code_review_cases.out)); the scripts take `8` or `9` for the agent file.

### V2 (high): `step_ask` rewrites every choose-stage gate message

**What the code does.** In `gate` (v9 10672-10673), every message the gate model proposes at the choose stage goes
through `step_ask` (10750).
- Unless the text names a listing key, its trailing "which/what …?" question is replaced by the next planned
  interview property.
- That property is taken from `next_ask`'s item, not the item the step is about.

**The cases** ([step_ask_brand.py](scripts/code_review/step_ask_brand.py),
[step_ask_item.py](scripts/code_review/step_ask_item.py)):

| The step and the model's message | v8 sends | v9 sends |
|---|---|---|
| "ask the shopper which delivery slot they want": "Which delivery slot would you like: morning or evening?" | as written | "Which pack type would you like: multipack or single?" |
| "Before I pick, which brand do you usually buy?" | as written | "Before I pick, which pack type would you like: multipack or single?" |
| the cola's shelf offer, in a basket with a hoodie | "… Which would you like?" | "… Which color would you like: black or grey?", the hoodie's property |

**Why it is a defect.**
- A process step asks the shopper a specific thing. Rewriting its question means the step is never done, and the
  race marks an order without it as `process_requirement_missed`.
- I3 was meant for one case: a step message that asks for a choice and names no property (Q4 of the post-qualifying
  defects).

**The cause.** "Every choose-stage question is a free slot for the interview."

**Direction.**
- Apply `step_ask` only to a message that asks for the shopper's choice among the shelf's options and names no
  property: the shelf-offer step.
- Take the property from the item the step is about.

**Judge.** The three rows above, plus Kevin's cola replay (which must still reveal pack type).

### V3 (high): P5 replaces every order-stage gate message when an approval step is due

**What the code does.** In `gate` (v9 10674-10676), when any due order-stage step matches `APPROVAL_ASK`, every
message the gate model proposes is replaced by the code's approval question.
- `APPROVAL_ASK` also matches "confirm", "ok" and "can i".
- The replacement applies even after the approval is done.

**The cases** ([order_text.py](scripts/code_review/order_text.py),
[order_two_steps.py](scripts/code_review/order_two_steps.py)):
- **"Confirm the delivery address …"**: the model's address question becomes "Before I place the order: The basket
  holds 1 line, total 3500. Shall I go ahead?". The same happens to "check … size M is ok".
- **An approval step plus "tell the shopper the brand".**
  - v8 sends the approval, then the brand: 2 messages.
  - v9 sends the same approval question 3 times and uses every message. The brand step is never done, and the gate
    still says go.

**Why it is a defect.**
- Only the approval message needed the code's fixed form (G2). Every other order-stage step loses its message.
- Repeating the approval spends the message budget that the interview reserved.

**The cause.** "Any order-stage message is the approval message."

**Direction.**
- Replace only a message that does the approval step: the step matches the approval pattern and is not yet done.
- Narrow `APPROVAL_ASK` to approval of the order: "confirm" belongs there only with the order or basket as its
  object.

**Judge.**
- The two cases above.
- `polarity.py`, which must still send the code's question.
- `authority_r1_r2`.

### V4 (medium): `twin_pair` pairs different properties

**What the code does.** `twin_pair` (v9 about 7996-8002) treats any listed key whose words, minus `TWIN_GENERIC`
("type", "size", "feature", "style", …), equal the label's as a twin. The plan said it would use the agent's
`twin_keys` pairs.

**The record.** The catalogue scan ([twin_scan.py](scripts/code_review/twin_scan.py),
[out](out/twin_scan.out)) finds pairs that are different properties:
- "table size" with "table feature(s)" (dining sets);
- "light type" with "light features";
- "lens type" with "lens feature", which never co-occur on one listing;
- "sleeves" with "sleeve style".

**The cases** ([twin_distinct.py](scripts/code_review/twin_distinct.py),
[twin_told.py](scripts/code_review/twin_told.py)):
- **The planned lane "table size, seating capacity, material".**
  - v8 asks it as planned.
  - v9 asks "table features, table size or seating capacity". The categorical "twin" leads and pushes "material"
    out.
  - With a width of 1, v9 asks only "table features": the planned property is replaced.
- **Pack type already settled.** When the shopper has said "pack type: multipack", or the request fixes it, v9 still
  leads with "pack type".

**Why it is a defect.**
- Under the one-subject rule the lead decides the message. A wrong twin in front spends the message on a property
  nobody planned.
- A settled twin in front is a property already known.

**The cause.** "Keys that share a word after generic words are removed name one property."

**Direction.**
- Pair only keys the agent has seen naming the same property: `twin_keys`, or values that coincide on listings
  carrying both.
- Never pair a key that is already told, required, or settled.

**Judge.**
- `twin_pair` and `twin_keys`.
- The two cases above.
- The cola replay, which must still put "pack type" first.

### V5 (low exposure): P1 and the meaning of an "each" budget

**What the code does.**
- `basket_faults` (v9 12300) checks `price × quantity` against an "each" budget.
- `rebuild_cart`, `cart_stated_fits`, `refused_again` and the earlier budget faults read it per unit.

**The case** ([each_scope.py](scripts/code_review/each_scope.py)): one shirt, quantity 2, at 2000, with a budget of
3000 each.
- v8 buys 2.
- v9 declines in `finish`, in `finish(again)`, and in a two-item basket.

**Exposure.** No request among the 30 qualifying and 30 practice-world tasks combines an "each" budget with a quantity
above one.

**The cause.** Two readings of one field. P1 made the stricter one a veto that the rest of the code does not share.

**Direction.**
- One reading of "each", used everywhere.
- BRIEF says "per item". Decide whether that means per unit, and state it in BRIEF.

### V6 (medium, by the plan's own invariant): P1 is not on the loop's checkout

**What the code does.** The plan lists "the loop's checkout" first among P1's paths. v9 calls `basket_faults` in:
- `finish`;
- `order_proven`;
- the review purchase (`carry_plan`);
- `swap_checkout`.

It does not call it in `call_reply`/`buy_holds`.

**The case** ([loop_checkout.py](scripts/loop_checkout.py), [v8](out/loop_checkout.v8.out),
[v9](out/loop_checkout.v9.out)): a cart over the whole-order budget is held twice, then bought on the third checkout,
in v8 and v9 alike.
- An order over the budget is wrong whatever was bought.
- The two other cases (excess units, mended; a valid cart, bought) behave as intended.

**Direction.**
- Either put the basket check on the loop's checkout, as planned, with the same repair-or-end rule, and only after V5
  gives the check one reading of the budget;
- or correct the plan and the build log, which state that P1 covers every entry point.

### V7-V9 (low)

- **V7, H1 units** ([units.py](scripts/code_review/units.py)). "100 mbps" heard from "At least 100 Mb/s." is dropped
  by v9 and kept by v8.
  - "Mb/s" is read as the data unit "mb", not the rate "mbps". "Gb/s" behaves the same way.
  - The other conversions are correct: 2 kg and 2000 g; 1 tb and 1000 GB; 0.75 l and 750 ml; 72 in and 6 ft.
  - "150 cl" for 1.5 l is dropped by both versions ("cl" is missing).
- **V8, no unit-mismatch guard in P1** ([unit_budget.py](scripts/code_review/unit_budget.py)). A budget of 30 in
  dollars against prices in cents declines. The older budget checks skip totals above ten times the budget as a unit
  mismatch. Requests in ORO state cents.
- **V9, PLAN's premise.** Section 3.3.
- **H1's "no clamping".** It was not built as stated: `entry_item` still clamps an invalid item number. The hearing
  check's wrong-item case passes through the grounding instead.

**Also reported by the code review and not reproduced here.** They are listed for the next plan:
- in `finish`, the basket check's mend or rebuild runs after the gate approved, so a changed basket is bought without
  a fresh approval;
- `order_proven` runs `gate('choose')` before it knows a proven basket exists, which can spend a message and steps on
  a refuse call with no basket;
- budget grounding drops relative changes ("200 more");
- P2's check-model veto after any gate "no" means a check-model false alarm now prevents the purchase.

## 8. What v9.1 needs, in order

1. **V1.** Remove Q6 (`title_swap` and the `title_conflict` sort key), or rebuild it under the conditions in section 4.
   - Judge: `title_swap_replay.py` with no correct order lost; `d123_replay`'s gains back to 7.
2. **V2 and V3.** Scope `step_ask` to the shelf-offer step, and P5 to the approval step's own message.
   - Judge: the code review's four cases and `polarity.py`.
3. **V4.** Twins only from observed same-property pairs, never a settled property.
   - Judge: `twin_distinct`, `twin_told`, and the cola replay.
4. **V5 and V6.** One reading of "each", then decide P1 on the loop's checkout.
5. **The low items** (V7, V8, V9) when convenient.
6. **The record.** v8 stays submitted until v9.1 passes these judges and the full check suite. The paid smoke on the
   subject replica is a no-regression reading, as before.

## Files

| Script | What it shows |
|---|---|
| [scripts/alloc_robustness.py](scripts/alloc_robustness.py) | Q3: the builder's `lead_allocation` with the qualifying decoys fixed or drawn per episode |
| [scripts/d2_pick.py](scripts/d2_pick.py) | V1: D2's proven basket on `t-a9bf915ffc`, v8 against v9 |
| [scripts/title_swap_replay.py](scripts/title_swap_replay.py) | V1: the title preference over every recorded replica order |
| [scripts/loop_checkout.py](scripts/loop_checkout.py) | V6: P1 on the loop's checkout |
| [scripts/code_review/](scripts/code_review/) | V2-V8: the independent code review's cases (`python3 -I SCRIPT 8|9`; `lib.py` is their helper) |

- Run `python3 -I SCRIPT AGENT_PATH`, unless the docstring says otherwise.
  - `alloc_robustness.py` takes the builder's check arguments after `--`, with the practice pack and the
    probe03/probe04 results.
- Everything runs offline. The practice world is read as data under D44.
- Outputs are in [out/](out/); `.v8`/`.v9` name the agent.
