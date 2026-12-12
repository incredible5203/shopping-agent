# Review of fork_2 v10 (`agent_v10.py`, `6babc4a0`) by the root-cause principle

**What was reviewed.**
- `forks/fork_2/agent_v10.py`, frozen at `5264ef2f2`: 824,536 bytes, SHA-256 `6babc4a0…`, the same bytes as `agent.py`
  and `dist/agent.py`.
- The [agent_v10 plan](../../forks/fork_2/update-plan-agent-v10-2026-12-11.md), drafted as v9.1, and the
  [build log](../../forks/fork_2/build-log-agent-v10.md).
- The baseline is **v8** (`1dab23ef…`), the submitted version v10 would replace. v9 is used for the change itself.

**Reviewer.** Wesley's session, December 11-12, 2026, about 23:40-01:10 UTC.
- An independent code review of the diff ran in parallel.
- Its nine findings were all rerun here on v8 and v10, and their exposure was measured where the record allows.
- Its scripts are in [scripts/code_review/](scripts/code_review/) (`python3 -I SCRIPT 8|10`), and their outputs in
  [out/code_review_v10_cases.out](out/code_review_v10_cases.out) and
  [out/code_review_v10_scans.out](out/code_review_v10_scans.out).

**The principle.** As in every review: a change passes when it removes an invariant defect at its cause. A rule
that matches one world's wording or catalogue is not a fix.

## 1. Summary

| | |
|---|---|
| **The v9 review's findings** | **All nine fixed** (V1-V9). <ul><li>The title preference is removed, and `d123_replay` is identical to v8's again.</li><li>`step_ask` and P5 are scoped.</li><li>Twins need store evidence.</li><li>"Each" is read per unit everywhere.</li><li>P1 is on the loop's checkout.</li><li>Mb/s, the unit guard and PLAN's premise are fixed.</li></ul> Section 2. |
| **Kept from v9** | The interview: `lead_allocation` 23/32 and 23/32 (24.8 with drawn decoys), `settle_replay` 2/2, the same `race_shopper` reading as v9. |
| **New and sound** | <ul><li>**R-A to R-C:** the approval is the code's question after the last basket change. `DEFER_REPLY` matches 0 of about 22,000 recorded replies.</li><li>**F8:** D2 buys the listing the shopper names.</li></ul> Section 4. |
| **Principle notes** | <ul><li>F5's agreement threshold equals the lowest value it admits (0.75). The twin rule passes in 0-10% of read sets of 4-12 listings, so Q5's cola stayed lost in all three v10 runs. Q5's cause is PLAN's naming rule.</li><li>F2's step vocabulary was widened twice after single runs.</li></ul> Section 3. |
| **New defects, confirmed on v8 and v10** (section 5) | <ul><li>**W1 (high impact, unmeasured exposure):** P1 calls a correct line a "stray" when its store category shares no word root with the item's name. It removes the line and then checks out an empty cart, or declines.</li><li>**W2 (medium):** on additive cart tools (`put_quantity`, the qualifying shape), v8's automatic count fix is lost. A doubled line is held twice, then declined.</li><li>**W3 (medium-high):** F2's `OFFER_STEP` rewrites choose-stage steps that are not shelf offers: pickup or delivery, gift wrap, a brand choice, a price range. With two choose steps, the second is never asked.</li><li>**W4 (medium):** F8 reads stop words as naming a listing. Two verbatim qualifying no-preference replies ("Any of them will do for me …", "… choose for the both of us.") swap the cheapest pick for a dearer one.</li><li>**W5 (medium):** F6's grounding by value drops a gate reading the model normalised ("navy" to "navy blue", "the large one" to "size: L"), and v10 buys the wrong item where v8 held.</li><li>**W6-W9 (low to medium):** `silent_check` vetoes lines that meet a range or alternative requirement and holds without limit; deferral words inside a consent decline at the last message; the summed reserve takes interview messages; a second approval is sent, and a re-asked refusal is never read.</li></ul> |
| **Regressions elsewhere** | None. All 38 agent checks pass. The earlier review cases give v8's outcomes, except the intended R-C and F8 changes. The gate and the team check pass. |
| **Verdict** | **v10 should not be submitted as it stands. Fix W1-W5 first.** <ul><li>Each is narrow and has a reproduction here.</li><li>W1 and W3 are fail-unsafe changes to the purchase and step paths. Their race exposure cannot be measured from our record.</li></ul> **If the choice must be made now between v8 and v10 as they are:** <ul><li>on the recorded worlds v10 is ahead: held-back reveals average 5/8 against v8's 3/8, and the v9 defects are gone;</li><li>its new defects show zero or near-zero recorded exposure;</li><li>the risk sits in race shapes we have not recorded: category labels unlike the request's noun, choose steps about non-shelf options, additive carts with a doubled line.</li></ul> |

## 2. The v9 review's findings on v10

Each was rerun on `6babc4a0` with the v9 review's own scripts:
- [code_review_cases_on_v10.out](out/code_review_cases_on_v10.out);
- [v9_review_scripts_on_v10.out](out/v9_review_scripts_on_v10.out);
- `checks/review_v9_cases.py` 23/23.

| v9 finding | v9 | v10 | Verdict |
|---|---|---|---|
| **V1, the title preference** | 1 correct order turned wrong, 4 D2 picks wrong; `d123_replay` gains 4 | `title_swap` and `title_conflict` removed. `d2_pick`: the 3199 listing on run27, run29 and run35. `d123_replay`: identical to v8, 7 gains. | **Fixed** (removed) |
| **V2, `step_ask` on every choose-stage message** | delivery slot and brand questions rewritten | both sent as written; the cola offer in a basket no longer takes the hoodie's colour | **Fixed for the reported cases**, but the new trigger rewrites other non-offer steps (W3, section 5) |
| **V3, P5 on every order-stage message** | address and size checks replaced; the approval sent 3 times | both sent as written; two steps, two messages, the approval once | **Fixed** |
| **V4, twins of different properties** | "table features" led and pushed "material" out; "pack type" asked after it was settled | asked as planned; no settled twin | **Fixed** (section 3.1 on its threshold) |
| **V5, "each" read two ways** | 2 units within 3000 each declined | bought, as v8 | **Fixed**: per unit everywhere, and BRIEF says so |
| **V6, P1 absent from the loop's checkout** | the over-budget cart bought on the third checkout | held twice, then rebuilt to the valid cart through `finish` and bought | **Fixed**, with two new side effects on this path (W1, W2, section 5) |
| **V7, Mb/s** | dropped | kept; "cl" added; every unit row kept | **Fixed** |
| **V8, no unit guard** | budget 30 against cents declined | bought, as v8 | **Fixed** |
| **V9, PLAN's premise** | self-contradictory | the review's wording | **Fixed** |

**What else changed against v8**, outside these cases:
- **The rebuilt approval flow (R-A to R-C, section 4).** The "wool" case of `model_gate_told` (also in
  `authority_r1_r2`) is now not bought, even offline. When the check model gives no verdict, `silent_check` reads the
  cart line's own record, which states cotton.
- **D2's choose step (F8).** `f1_choose` buys the listing the shopper named (p-h2) on both paths, where v8 and v9
  bought p-h1.
- **The interview.** v9's measurements are unchanged on v10: `lead_allocation` 23/32 and 23/32 (24.8 with drawn
  decoys), `race_shopper` the same as v9, and `settle_replay` recovers both cases
  ([alloc](out/alloc_majority.v10.out), [drawn](out/alloc_drawn.v10.out), [race](out/race_shopper_v10.out),
  [settle](out/settle_replay.v10.out)).

## 3. What the build added, read by the principle

### 3.1 F5's twin evidence: a threshold set at the margin, and a rule that rarely acts

**The rule.** One key is measured and the other categorical. On the read listings that carry both there must be:
- at least two repeated measured values;
- at least two modal kinds;
- agreement of at least `TWIN_AGREE = 0.75`.

**What the build log measured.** Cola agrees at 0.86, Lollipops at 0.76 and Still Water at **0.75**.

**Why that matters.**
- The threshold equals the lowest value it was meant to admit, so it was set to admit it. A store whose pairs agree
  at 0.74 drops out.
- This is a constant fitted on one catalogue with no margin. It is not wrong in itself, but it is not evidence that
  the rule is general either.

**What it did in the smoke.** Nothing, where it was built to act.
- `t-6fd2a792df`, the pack-type cola Q5 came from, was lost in all three v10 runs.
- In run61 the plan named "pack size" and never "pack type", and too few listings were read for the evidence.

**What this shows.** Q5's cause is not in the pairing. It is in PLAN's rule for naming a hinted property: "by a
listed key of that item … that most of its listings carry". That rule picks the count key over the shopper's
categorical one. Twin evidence repairs the name after the fact, and only on a well-read shelf.

**Direction for the next plan.** Correct the naming rule where it is made. For a hinted property, prefer the key
whose values are kinds, which PLAN's own ranking rule already favours ("a type, style, form, finish, pack or similar
choice"). Then twin evidence becomes a guard rather than the remedy.

### 3.2 F2's trigger: a step vocabulary, extended twice after single runs

**What the build log records.**
- **Run57.** Its step "Tell the shopper the in-stock cola options and wait for their choice" did not match
  `SHOW_STEP`. So `OFFER_STEP` was added: a telling verb plus a word for the options.
- **Run59.** Its offer message contained "options", which is also a cola key. So the key test was narrowed to the
  trailing question.

**What this shows.** Each fix closes the gap the last run showed.
- **The invariant** is that a message offering the shopper the shelf's choice should name the property the choice
  is about.
- **The code** recognises such a message by the wording the model gave the step.
- **The consequence.** A new wording misses again, and the miss is Q4's defect: a message spent with no property in
  it.

**What makes the current form acceptable.**
- The build checked `OFFER_STEP` against every step wording fork_2's runs have read. It accepts the four offer steps
  and rejects the ask, narrow, brand and running-cost steps.
- A miss costs what v8 already costs: the message goes out as the model wrote it.

**Direction for the next plan.** Add a check that runs every recorded step wording, from the replica runs and the race
harvest, through `show_item` and `OFFER_STEP`, and reports the unclassified ones. Then a new wording is a reported
case, not a smoke surprise.

## 4. The approval rules adopted by the user (R-A, R-B, R-C)

**R-B: deferrals hold, confused replies are re-asked** ([reply_patterns.py](scripts/reply_patterns.py),
[out](out/reply_patterns.out)).
- **`DEFER_REPLY` now vetoes alone.** At the order stage it becomes a hold after one re-ask, even when the gate
  model reads no hold. This departs from v8's rule that a veto needs the model and the grammar to agree.
- **It is safe on the record.** `DEFER_REPLY` matches **0** of the 10,943 race 47-48 replies and **0** of the 10,928
  recorded qualifying answers, so it cannot turn a recorded consent into a refusal.
- **`CONFUSED_REPLY`** matches 1,936 race replies in 13 forms, all real requests to repeat, and 1 qualifying answer
  ("… all Greek to me … give it to me again?").
  - **Its recall is partial.** "Am lost on what you just wrote", "Kindly restate your last point" and "I cannot follow
    that one properly" are not matched (the v7 review's list).
  - **A miss is harmless.** It means no re-ask, which is v8's behaviour.

**R-A: the approval is the code's question after the last basket change.**
- **No message is wasted.** The two-step case sends two messages, and the approval goes out once.
- **The cost.** The order stage now reserves the sum of its one-message duties. A request with an approval and
  another order-stage message duty leaves one message fewer for the interview, where v8 reserved the maximum.
  - The v10 plan counts no approval duty in fork_2's 1,121 episodes and none in the qualifying requests.
  - The cost therefore falls only where both duties exist. There each duty is itself a process requirement.

**R-C: a silent check model.** `silent_check` tests an amended requirement on the cart line's record. A line whose
record states another value is not bought; a silent line is bought as before. The wool case shows it. Its exposure
is the v10 plan's: 2 silent checks in 1,121 episodes.

**The verdict on R-A to R-C.**
- **Consistent with the standing rules** (AGENTS.md: a fresh reply to a sent approval message; reapproval after a
  change).
- **No recorded reply they would misread.** Their measured exposure is small, both ways.
- **Not clean in construction, though.** Constructed consents that contain deferral words decline at the last
  message (W7), and the approval flow can send a second approval or leave a re-asked refusal unread (W9). See
  section 5.

## 5. New defects in v10, confirmed on v8 and v10

Each row was rerun here ([out](out/code_review_v10_cases.out)). Exposure is measured on the recorded worlds where
possible.

### W1 (high impact): a correct line read as a stray, removed, and an empty cart checked out

**What the code does.**
- `basket_faults` and `stray_lines` (v10 about 12393-12436) call a line a stray when `owner_of` gives it owner 0.
- `owner_of` ties a store category label to an item only by shared word roots with the item's name or shelf.
- `mend_quantities` then sets the line to 0.

**The cases** ([stray_false.py](scripts/code_review/stray_false.py),
[stray_finish.py](scripts/code_review/stray_finish.py)): "polo shirt" in "School Uniforms", "sneakers" in "Athletic
Footwear", "cola" in "Soft Drinks", each a single item with no shelf in the reading.

| Path | v8 | v10 |
|---|---|---|
| The loop's checkout | buys the line | sets the line to 0, then checks out the empty cart (`lines: []`) |
| `finish` | buys | declines |
| `bare_finish` | buys | declines |

The control, "hoodie" in "Hoodies", is bought by both.

**Exposure.** It cannot be measured from our record.
- In the 52 recorded readings of the 13 known-point requests, every task's own aisle is tied to its item
  ([stray_exposure.py](scripts/stray_exposure.py), [out](out/stray_exposure.out)). The qualifying requests name their
  aisle words.
- Race 47-48 shoppers were offered "School Uniforms (Polo Jacket …)", a label of exactly this kind.

**Why it is a defect.**
- **A single-item request owns every line it carts.** The agent's own `fit_proven` already says so ("1 if
  len(self.items) == 1").
- **A check that cannot tie a line has no evidence the line is wrong.** Removing it turns a missing name match into
  a lost order.
- **Checking out an empty cart** is never right.

**Direction.**
- With one item, every line belongs to it.
- With several, an untied line is flagged to the model, never zeroed by code.
- An empty cart is never checked out.

### W2 (medium): v8's count fix lost on additive cart tools

**What the code does.** `buy_holds` (v10 about 14082) now runs the basket check before `line_faults` and `fix_counts`.
`adding_calls` returns nothing for a tool that cannot set a count, so a doubled line has no repair. It is held twice,
then `finish` declines.

**The case** ([additive_qty.py](scripts/code_review/additive_qty.py)): `put_quantity(article, count_needed, verb_type)`,
the qualifying and race tool shape, with the right listing added twice.
- v8 sends "minus 2, plus 1" and buys 1.
- v10 declines, and the store cart still holds 2.

**Exposure.** v8's `count_fix` fired in none of the 1,223 recorded episodes, so a doubled add is rare.

**Direction.** Keep `fix_counts` in front of the basket check, or let the mend use it.

### W3 (medium-high): `OFFER_STEP` rewrites steps that are not shelf offers

**What the code does.** `OFFER_STEP` (v10 166) accepts a telling verb plus a word for options ("options", "choices",
"range", …). `show_item` looks at every due choose-stage step, not the one the message serves.

**The cases** ([offer_step.py](scripts/code_review/offer_step.py),
[two_choose_steps.py](scripts/code_review/two_choose_steps.py)). Each of these became "Which pack type would you
like: multipack or single?", where v8 sends the model's question:
- "Give the shopper the choice between pickup and delivery";
- "Share the gift-wrap options …";
- "Tell the shopper the price range … and ask what they think";
- "Offer the shopper a choice of brands".

With a shelf step plus a delivery-slot step, v10 sends the pack-type question twice, and the delivery question
never.

**Why it is a defect.** It is the v9 review's V2 at a smaller scale: a process step is never done.

**Exposure.** Unknown for the race. Its process steps are the part of the world we cannot read.

**Direction.**
- Tie the rewrite to the step the message serves.
- Accept only offers of the shelf's products: the options are listings of the item, not delivery, wrapping or
  brands as a separate choice.
- Never rewrite a message whose question already names its subject.

### W4 (medium): stop words read as naming a listing (F8)

**What the code does.** `shopper_pick` (v10 about 12419-12423) counts a listing as named when the reply carries title
words of three or more letters. Those include "the" and "for".

**The case** ([pick_stopwords.py](scripts/code_review/pick_stopwords.py)).
- The verbatim qualifying no-preference replies "Any of them will do for me, since I'm just here to tick the box." and
  "I've no real opinion there, so choose for the both of us." swap the cheapest p-c2 (90) for p-c1 (140). That order
  is `not_the_best_option`.
- If the swapped-in listing is not proven, `set_cart` fails and `order_proven` returns False.

**Exposure.**
- **Per reply.** One listing is "named" in 100-151 of 18,000 generic replies on random read sets, 0.6-0.8%
  ([scans](out/code_review_v10_scans.out)).
- **When it applies.** It runs after a choose-stage shelf offer. fork_2's runs read 68 such steps, and no-preference
  is the commonest reply to them.

**Direction.** A reply names a listing only by its id, or by words that only that listing's title carries among the
offered ones, after stop words are removed. A no-preference reply never names one.

### W5 (medium): F6's grounding by value drops a normalised reading

**What the code does.** At the gate, a need now stands only when its value's words are in the reply (`_value_grounded`,
v10 1027).

**The cases** ([value_ground.py](scripts/code_review/value_ground.py),
[gate_value_drop_loop.py](scripts/code_review/gate_value_drop_loop.py)).
- **Dropped readings:** "color: navy blue" from "Yes, but in navy.", "size: L" from "… the large one", "material:
  100% wool" from "… it is wool", "gender: men" from "for a man", and "shoe size: US 10" from "size 10".
- **The effect.** With no hold, v10 buys the black hoodie where v8 held with "the shopper's reply changes the task".

**Why it is a defect.** F6 fixed the reading that invents a value. Requiring the value's exact words also drops the
reading that normalises a stated one.

**Direction.** Ground by the reply's value words under the agent's own matching (`_near_holds`, units, the shopper's
words). Do not require the reading's exact words. Keep F6's case: "wool" from a reply that accepts cotton is still
dropped.

### W6-W9 (low to medium)

- **W6, `silent_check`** ([silent_loop.py](scripts/code_review/silent_loop.py)). When the check model gives no
  verdict, it tests the told requirement with `_near_holds` only.
  - **The effect.** It vetoes lines that meet it: "not red" against blue, "at least 50 inches" against 55, "cotton or
    linen" against linen.
  - **No limit.** It holds 5 of 5 checkouts with no counter. v8 buys at once.
  - **Trigger.** Rare: no verdict, or spend over the hard ceiling.
  - **Direction.** Use `need_holds` (strict and loose), and stop holding after one round.
- **W7, deferral words inside a consent** ([defer_hold.py](scripts/code_review/defer_hold.py)).
  - **The effect.** On the code path, at the last message, "Let me think... yes, that is fine.", "I haven't decided,
    you pick.", "I need to check... no, go ahead." and "Yes. I'll get back to you if anything changes." all decline.
    v8 buys.
  - **Exposure.** 0 recorded replies match `DEFER_REPLY`.
  - **Direction.** Hold only when the reply has no consent after the deferral.
- **W8, the summed reserve** ([reserve.py](scripts/code_review/reserve.py)).
  - **The effect.** With 3 messages, approval plus total leaves 1 interview message (v8: 2), and approval plus total
    plus brand leaves 0 (v8: 2).
  - **Over-reserving.** The code path writes the non-approval duties into one message, so the sum reserves more than
    the code sends.
  - **Why it is not simply wrong.** v10 then does duties v8 skipped, so this is a trade.
  - **Direction.** Reserve what the code path actually sends.
- **W9, approval messages** ([approval_twice.py](scripts/code_review/approval_twice.py),
  [reask_last_round.py](scripts/code_review/reask_last_round.py)).
  - **A second approval.** When the model's approval words lack an `ORDER_ASK` word ("Do you approve these picks?",
    "Is this cart OK with you?", "May I finalise this for you?"), v10 sends a second approval.
  - **A refusal never read.** When a deferral comes in the gate's last round, the re-ask's reply is never read.
    "No, don't order it." is ignored and the gate says go. v8 also bought, but without the third message.
  - **Direction.** Read an approval message as an approval by its role, not by `ORDER_ASK`'s words. Read the re-ask's
    reply before the gate ends.

**Plausible, not judged here:**
- `order_proven` with 3 steps left now spends a message on the choose step and then has no room. In
  [proven_room.py](scripts/code_review/proven_room.py), v8 bought a two-item basket and v10 declines.
- `CONFUSED_REPLY` matches "thanks again" and costs a re-ask.

## 6. Checks this review reran

All on `6babc4a0` ([checks_on_v10.out](out/checks_on_v10.out), [gate_team_v10.out](out/gate_team_v10.out)).

- **Gate** (`--all-public`): `ok`, 824,536 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.766.
  - `dist/agent.py` is `6babc4a0` before and after.
- **Team originality:** at most 0.0125, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks.** All 38 agent checks pass on v10, including:
  - `review_v9_cases` 23/23, `twin_pair` 5/5, `hearing_layer` 14/14, `purchase_validation` 7/7, `approval_proof` 4/4;
  - `authority_r1_r2` 13/13, `review_v4_cases` 63/63, `review_v5_cases` 14/14, `d123_replay`, `no_wrong_decline`
    5/5 and `vocab_binding`.
- **Outputs that changed against v8, all intended:**
  - `authority_r1_r2`'s reported wool row: R-C;
  - `review_v5_cases`' `f1_choose`: F8.
  - `d123_replay` is identical to v8's.
- **The 15 earlier review cases** ([earlier_cases_on_v10.out](out/earlier_cases_on_v10.out)) give v8's outcomes,
  except:
  - `f1_choose`: the named listing p-h2, F8;
  - the stock-out traces lose `proven_order_unmatched`, because P1 stops the basket first, with the same outcome.
- **The v6-v8 review scripts** ([earlier_reviews_on_v10.out](out/earlier_reviews_on_v10.out)) give v8's outcomes,
  with two changes:
  - wool is now not bought (R-C);
  - `polarity`'s reply is a "No" to the code's own question, so no purchase is right.

## 7. The paid record (the builder's runs)

| Run | Bytes | Correct of 30 | Held-back revealed | Baskets |
|---|---|---|---|---|
| run57 | `2fd1bea7` (before two F2 fixes) | 28 | 6/8 | 18/24 goals (run58) |
| run59 | `828e42d8` (before one F2 fix) | 24 | 3/8 | 20/24 goals (run60) |
| run61 | `6babc4a0`, the frozen bytes | 27 | 6/8 | not run |
| v8 (run53, run56) | `1dab23ef` | 26 | 3/8 | 16/24 goals |

**The reading.** No regression against v8; held-back reveals are better in two of three runs. A gain in correct orders
is not established, and three things limit what the runs show:
- **Spread.** v10's own runs span 24 to 28.
- **The cap.** run61 had 10 calls refused by the budget cap in its last five episodes, and one loss
  (`t-e622afe641`) is likely theirs.
- **Coverage.** The baskets were not rerun on the frozen bytes.

The budget has $0.09 left.

## 8. What v11 needs, in order

1. **W1.** One item owns every line. An untied line is never zeroed, and an empty cart is never checked out.
   - Judge: `stray_false.py` and `stray_finish.py` as v8; the "Hoodies" control.
2. **W3.** The rewrite belongs to the step the message serves, and only to an offer of the item's listings.
   - Judge: `offer_step.py` and `two_choose_steps.py` as v8; the cola replay still names pack type.
3. **W4.** Listing names by id or by a distinguishing title phrase, without stop words; never from a no-preference
   reply.
   - Judge: `pick_stopwords.py` as v8; `f1_choose` still buys p-h2.
4. **W2 and W5.** `fix_counts` before the basket check; value grounding under the agent's own matching.
   - Judge: `additive_qty.py` buys 1; `value_ground.py` keeps the normalised readings; the wool case still drops.
5. **W6-W9.**
   - Judge: `silent_loop.py`, `defer_hold.py`, `reserve.py`, `approval_twice.py` and `reask_last_round.py`.
6. **The record.**
   - All of these are offline judges.
   - Turn the code review's scripts into a fork_2 check (`review_v10_cases`), as `review_v9_cases` was.
   - v8 stays submitted until v11 passes them. The budget has $0.09 left, so a smoke on v11's bytes needs a raise.

## Files

| Script | What it shows |
|---|---|
| [scripts/reply_patterns.py](scripts/reply_patterns.py) | `DEFER_REPLY`, `CONFUSED_REPLY` and `HOLD_REPLY` on every recorded race 47-48 reply and qualifying answer |
| [scripts/stray_exposure.py](scripts/stray_exposure.py) | W1's exposure: whether `owner_of` ties each known-point task's own aisle to its item, over the 52 recorded readings |
| [scripts/code_review/](scripts/code_review/) | W1-W9: the independent code review's cases (`python3 -I SCRIPT 8|10`), plus its scans (`pick_scan.py`, `twin_scan.py`) |

The v9 review's scripts were rerun from their own folder:
- `title_swap_replay.py` (its function no longer exists);
- `d2_pick.py`;
- `loop_checkout.py`;
- `alloc_robustness.py`;
- the earlier reviews' scripts.

Everything runs offline, and the practice world is read as data under D44. Outputs are in [out/](out/).
