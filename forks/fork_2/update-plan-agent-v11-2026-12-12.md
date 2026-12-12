# fork_2 update plan: agent v11 (confirmed, December 12, 2026)

Kevin's session. **Confirmed by the user** (translated): "Confirm the v11 plan. Start the build."

**The drafting instruction** (translated): "Write the v11 update plan. The budget increase is approved."

**The starting point.**
- v10 (`agent_v10.py`, `6babc4a0…`) is frozen and is not a candidate as it stands.
- Codex's and Wesley's reviews ([review_KevinC.md](../../notes/review-fork2-v10-2026-12-11/review_KevinC.md),
  [README.md](../../notes/review-fork2-v10-2026-12-11/README.md)) confirm the v9 findings fixed and find new defects.
  They are confirmed in [assessment-kevin.md](../../notes/review-fork2-v10-2026-12-11/assessment-kevin.md).
- v8 (`1dab23ef…`) stays the submitted version.

**What v11 is.** v10 with the confirmed defects removed at their cause, in the order of the assessment's section 4.
These are kept:
- **The v9 fixes:** V1-V9.
- **The interview:** I2's first half, I3's cola step, I5's consecutive blocks, and the twin rule as a guard.
- **The approval rules the user adopted:** R-A, R-B and R-C, whose sound parts both reviews confirm.
- **D2's named pick:** `f1_choose` buys p-h2.

**Its file name.** `agent_v11.py`, the next number the freeze tool gives. The plan, the build log
(`build-log-agent-v11.md`) and the file carry one number.

**The principle.** As in every plan: a change removes an invariant defect at its cause, seen in two or more worlds or
stated by the standing guidelines (AGENTS.md). No tuning to one race's wording or catalogue.

**What the reviews teach about how to build.**
- **v10's new defects were fail-unsafe defaults.** A check that cannot tie a line removed it. A rule with no unit
  evidence waived a cap.
- **They were lexical triggers.** A step was recognised by its words, and an approval by "order".
- **They were readers without polarity or scope.** A stop word or "not p-h2" was read as a pick.

So every change below states:
- what it does when its evidence is missing, which is the v8 behaviour unless a standing rule says otherwise;
- how it reads a reply's polarity and the item it is about.

## 1. The fixes, in order

### G1. The purchase boundary

**G1a. A line is never removed for want of an owner (Wesley W1).**
- **The defect.** `stray_lines` calls a line a stray when its category shares no word root with the item's name.
  P1 zeroes it, and the loop then checks out an empty cart or `finish` declines. For example, "polo shirt" in
  "School Uniforms".
- **The change.**
  - With one item, every carted line belongs to it. The agent's own `fit_proven` already says so.
  - With several items, a line no item can be tied to is reported to the loop's model once, as a hold. The code
    never zeroes it.
  - No path checks out an empty cart.
- **The judge.** `stray_false.py` and `stray_finish.py` give v8's outcomes; the "Hoodies" control is bought;
  `purchase_validation`'s stray case (two items, an extra line) is still a fault.

**G1b. v8's count fix comes first (Wesley W2).**
- **The defect.** On additive cart tools (`put_quantity`, the qualifying and race shape) `mend_quantities` has no
  call that sets a count. A doubled line is held twice, then declined.
- **The change.** `buy_holds` runs `count_fixes` and `fix_counts`, as v8 did, before the basket check.
  `mend_quantities` uses `fix_counts` for a tool that only adds or removes.
- **The judge.** `additive_qty.py` buys 1 unit; `each_scope` and C-V1a are unchanged.

**G1c. One check at every dispatch (Codex A; AGENTS.md "Every terminal path …").**
- **The defects.**
  - The loop's checkout with one step left skips `buy_holds`. A 3500 cart against 3000 is bought (probe A1, v8 and
    v10).
  - `bare_finish` ignores a recorded refusal (probe A2).
  - A gate lookup can raise the observed total after the check.
- **The change.**
  - Every buy call is preceded by the same basket check and the recorded-refusal test, whatever the steps left.
  - With no step to repair, a failing basket ends without a purchase.
  - When the order gate made a tool call, the basket check runs again before the buy.
- **The judge.** Probes A1 and A2 do not buy. A valid cart at the last step is still bought.

**G1d. The ten-times rule only on evidence of a unit mismatch (Codex B; Wesley V8).**
- **The defect.** F7 exempts any total above ten times the budget as a unit mismatch. A known same-unit cap of 100
  then lets a 1100 cart through (probe B; v9 refused it).
- **The change.**
  - The exemption needs evidence that the budget and the prices are in different units: the brief's `budget_unit`
    names a unit the store's prices do not use, or no unit is stated and the ratio is above ten.
  - When both name the same unit, the cap holds at any ratio.
  - `proven_candidates` uses the same per-unit reading of "each" as `basket_faults`.
- **The judge.** Probe B declines. `unit_budget.py` (dollars against cents) still buys. Codex's per-unit case buys
  on both paths.

### G2. Message scope

**G2a. The shelf-offer rewrite only for an offer of the item's products, and only for a bare question (Wesley W3,
Codex F).**
- **The defect.** `OFFER_STEP` accepts any telling verb plus a word for options. Pickup or delivery, gift wrap, a
  price range and brands all became "Which pack type …". With a shelf step and a delivery step both due, pack type
  was asked twice and delivery never.
- **The change.** A message is rewritten only when both hold:
  - **The step.** A due step offers the item's products: it names the shelf, the products or listings, or the
    item's own words, and no other subject.
  - **The question.** The message's trailing question is bare: "which would you like?", "which one do you want?".
    A question that names its own subject ("which delivery slot …") is never rewritten.
- **The guard Wesley proposed.** A check runs every step wording fork_2's runs have read through the classifier and
  reports the ones it does not place.
- **The judge.** `offer_step.py` and `two_choose_steps.py` give v8's outcomes. The cola replay (all three of
  `review_v9_cases`' cola messages) still names pack type.

**G2b. The approval wording only for an approval message (Codex F3, Wesley W9).**
- **The defects.**
  - "Can you confirm the delivery address for this order?" was replaced by the approval question.
  - "May I finalise this for you?" did not count as an approval, so a second one was sent.
- **The change.** A message is an approval message by its role. It asks to go ahead with the basket: an approval
  verb whose object is the order, the basket, the cart, the picks, or a pronoun for them ("May I finalise this?").
  A message whose object is something else ("the delivery address") is not an approval, even when it mentions the
  order. The same reading proves an approval step (F10) and decides P5's replacement.
- **The judge.** Probe F3 sends the address question as written. `approval_twice.py` sends one approval.
  `order_two_steps` and `polarity.py` are unchanged.

### G3. Reply readers

**G3a. A pick needs a positive naming among the offered listings (Wesley W4, Codex D).**
- **The defects.**
  - `shopper_pick` counts any title word of three or more letters, so "for" and "the" can name a listing.
  - It searches every read listing, not the offered ones, and it reads "Not p-h2" as choosing p-h2.
  - A refused add on the retry drops the pick.
- **The change.**
  - **The candidates** are the listings the sent offer named.
  - **A pick** is the listing's id, an ordinal ("the second one") in the offer's order, or two content words only
    that title carries among the candidates, with stop words removed.
  - **An exclusion is not a pick.** A clause with "not", "no", "except", "anything but" or "rather not" around the
    naming removes that listing from the candidates.
  - **A no-preference reply never picks.**
  - **A refused add.** The pick is kept across the retry. If it cannot be added, the item goes back to the loop with
    the reply; another listing is not bought silently.
- **The judge.** `pick_stopwords.py` keeps the cheapest pick. Probe D buys p-h1. `f1_choose` still buys p-h2.

**G3b. Grounding by value under the agent's own matching, with polarity (Wesley W5, Codex F6).**
- **The defects.** F6 required the reading's exact words, so it dropped normalised readings ("navy blue" from
  "navy", "100% wool" from "wool", "US 10" from "size 10", "men" from "a man"). It also kept "color: red" from
  "nothing in red", and it took a reading for one item from a reply about another.
- **The change.** At the gate a reading stands when all of the following hold:
  - **Numbers.** Every number of its value is stated in the reply (units converted).
  - **Words.** At least one content word of its value matches a reply word. That covers stem matches and the
    standard size letters and words (S, M, L, XL and small, medium, large, extra large).
  - **Polarity.** A negation in the reply's clause around the matched word ("not", "no", "nothing in", "anything
    but", "except") makes only a negative reading stand ("not red"), never a positive one.
  - **The item.** With several items, the reply names that item's name, or the property belongs to that item alone.
- **The same polarity rule applies to H1's interview grounding.**
- **The judge.**
  - `value_ground.py` keeps the five normalised readings.
  - `gate_value_drop_loop.py` holds on "100% wool".
  - Probe F6 drops "color: red".
  - C-V3b still drops "wool" from a reply that accepts cotton.
  - `p2_silent` still records "black".

### G4. R-B and R-C as the user adopted them

**G4a. A hold is released only by a yes (Codex C, Wesley W9).**
- **The defects.**
  - After a deferral, the re-ask's acknowledgement ("Ta very much, that's logged.") cleared the hold, and the order
    went out (probe C3).
  - A refusal to the re-ask in the gate's last round was never read (`reask_last_round.py`).
- **The change.**
  - A recognised deferral is kept as a hold for that basket until a reply says yes. That is a positive consent:
    "yes", "go ahead", "please do", "that's fine", "place it".
  - The re-ask's reply is always read before the gate ends.
  - An acknowledgement still counts as the fresh response when no hold is pending (R-B point 3, unchanged).
- **The judge.** Probe C3 does not buy. `reask_last_round.py` reads the refusal. The five R-B probes in
  `review_v9_cases` are unchanged.

**G4b. A deferral followed by consent in the same reply is consent (Wesley W7).**
- **The change.** `DEFER_REPLY` holds only when no positive consent follows the deferral words in the same reply. For
  example, "Let me think... yes, that is fine." is consent.
- **The judge.** `defer_hold.py` gives v8's outcomes on the mixed replies; "Let me think about it." alone still holds.

**G4c. `silent_check` with the agent's own requirement semantics, once (Wesley W6, Codex E).**
- **The defect.** It used a raw value match, so "cotton or linen" against linen, "under 3 kg" against 2 kg and
  "black or navy" against black were vetoed. It also held without limit.
- **The change.**
  - A line is vetoed only when the agent's own `need_holds` fails, both strict and loose, and the line's record
    states that property with a value.
  - It holds a basket once. After that the basket goes on as before R-C.
- **The judge.** `silent_loop.py` and `silent_veto.py`: the ranges and alternatives are bought. C-V3a still declines
  cotton against wool.

### G5. The rest

| Item | Change | Judge |
|---|---|---|
| **The summed reserve (Wesley W8)** | The order stage reserves what the code sends: one message for the approval, and one for all its other message duties together | `reserve.py`: approval + total + brand with 3 messages leaves 1 interview message; R-A's probes unchanged |
| **A quote change (Codex C)** | An approval holds for the basket and the total it named. The record keeps the total next to the cart mark; a changed total reopens the approval while a message remains | A new probe: a reread that raises the price re-asks |
| **A gate call the schemas do not know, or a failed send (Codex C)** | Read as no call, so the R-A fallback applies. A send error is not a reply | A new probe of each |
| **"MB/s" (Codex F9)** | Read before lowercasing: "MB/s" is megabytes per second, "Mb/s" megabits | `units.py` unchanged; 30 MB/s = 240 Mbps |
| **D2's choose step and room (Wesley)** | `order_proven` asks the choose step only when the steps left cover the step, the basket's cart calls and the buy | `proven_room.py`: with 3 steps left, v8's outcome |

### G6. Checks and record

- **`checks/review_v10_cases.py`.** Wesley's v10 code-review scripts and `codex_v10_probes.py`, held to this plan's
  outcomes, as `review_v9_cases` holds v10's.
- **`checks/step_wordings.py`** (Wesley 3.2). Every step wording in fork_2's recorded briefs goes through
  `show_item` and the approval reading. The check reports each wording that goes unplaced or is placed twice.
- **The new probes above** go into one of those two checks.

## 2. Gates

1. The build gate and team originality.
2. **Every check passes.** That includes `review_v9_cases` 23/23 and `review_v10_cases`. `lead_allocation` and
   `settle_replay` are unchanged, and `d123_replay` gains 7.
3. **The paid smoke on the exact frozen bytes, both parts**, as v10's plan required and v10's build did not
   complete:
   - the subject-shopper replica (cap $0.60, so that the cap refuses no call);
   - the four-goal baskets (cap $0.22).

   They are read for no regression against v8 and v10 (run53-61).
4. **Freeze** as `agent_v11.py`, then Codex's and Wesley's reviews.

## 3. Spend

- **The balance.** D-F2-1 is at $11.9112 of $12.00, $0.0888 left.
- **The raise, approved by the user** with this plan's request: +$1.50, to $13.50, leaving $1.5888.
- **The estimate:**
  - the smoke on the frozen bytes: about $0.50 spent, under caps of $0.82;
  - one more if a fix follows it: about $0.50, under the same caps.
- No other paid call is planned. Every judge above is offline.

## 4. Not in this plan

- **Q5's cause in PLAN's naming rule** (Wesley 3.1). For a hinted property, prefer the key whose values are kinds. It
  changes the planner, so it needs its own measured probe (a paid planner run) and its own plan. Until then the twin
  rule stays a guard. Its `TWIN_AGREE` margin is noted, not tuned.
- **Codex's unresolved items:** a partial add booked as the command's quantity, fees in the payable total, numeric
  stock counts, and lines of uncertain ownership in several-item baskets beyond G1a's report.
- **The instrument's biases** and **the open items of earlier plans**, unchanged.
