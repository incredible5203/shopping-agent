# Assessment of the two v10 reviews (Kevin's session)

**What was assessed.**
- [Codex's review](review_KevinC.md) (`396298da5`).
- [Wesley's review](README.md) (`13057b746`).
- Both review `forks/fork_2/agent_v10.py` (`6babc4a0…`, frozen at `5264ef2f2`) against v8 (`1dab23ef…`, submitted)
  and v9.
- Both originals are left unchanged.

**How.**
- **Wesley's scripts.** His code-review scripts were rerun on v8 and v10 (`python3 -I SCRIPT 8|10`), and every row
  matched his `out/` files.
- **Codex's claims.** Codex left no scripts. His central claims were reproduced with
  [scripts-kevin/codex_v10_probes.py](scripts-kevin/codex_v10_probes.py) ([v8](scripts-kevin/codex_v10_probes.v8.out),
  [v10](scripts-kevin/codex_v10_probes.v10.out)). The rest were checked by reading the code.

Each finding is marked:
- **new** when v10 introduced it;
- **pre-existing** when v8 shows it too.

**The verdict, shared.** v10 should not replace v8 as it stands, and v8 stays submitted. Both reviews agree, and so
does this assessment. Both also confirm the v9 findings fixed: Wesley V1-V9, and Codex's F1.

## 1. Wesley's findings

| Finding | Assessment | Evidence (rerun) |
|---|---|---|
| The v9 findings V1-V9 fixed; interview gains kept; R-A to R-C sound on the record | **Agreed** | `review_v9_cases` 23/23; his `reply_patterns.out`: `DEFER_REPLY` matches 0 of about 22,000 recorded replies |
| 3.1 F5's threshold sits at its lowest admitted value; Q5's cause is PLAN's naming rule | **Agreed** | The build log: Still Water agrees at 0.75, exactly `TWIN_AGREE`. In all three v10 runs `t-6fd2a792df` was lost with "pack size" planned and never "pack type". The cause is where PLAN names a hinted property by "the listed key … that most of its listings carry". |
| 3.2 F2's step vocabulary widened twice after single runs | **Agreed** | Both widenings are in the build log. His proposed check, every recorded step wording run through `show_item` with unclassified ones reported, is the right guard. |
| **W1** a correct line called a stray, zeroed, and an empty cart checked out | **Confirmed, new, high** | `stray_false.py`: v10 checks out `lines: []` in the loop. `stray_finish.py`: `finish` and `bare_finish` decline. v8 buys. The "Hoodies" control is bought by both. |
| **W2** v8's count fix lost on additive cart tools | **Confirmed, new, medium** | `additive_qty.py`: v10 holds twice, then declines with 2 units in the store cart; v8 sends minus 2, plus 1, and buys 1. |
| **W3** `OFFER_STEP` rewrites non-offer choose steps; with two choose steps the second is never asked | **Confirmed, new, medium-high** | `offer_step.py`: pickup/delivery, gift wrap, price range and brands become "Which pack type …". `two_choose_steps.py`: pack type asked twice, delivery never. |
| **W4** `shopper_pick` reads stop words | **Confirmed, new, medium** | `pick_stopwords.py`: "I've no real opinion there, so choose for the both of us." swaps the 90 pick for the 140 one. "I haven't a favourite there…" does not. |
| **W5** grounding by value drops normalised gate readings | **Confirmed, new, medium** | `value_ground.py`: "gender: men" from "for a man" and "shoe size: US 10" from "size 10" are dropped. `gate_value_drop_loop.py`: "material: 100% wool" is dropped and the black hoodie is bought, where "material: wool" holds. |
| **W6** `silent_check` vetoes lines that meet a range or alternative, and holds without limit | **Confirmed, new, low exposure** | `silent_loop.py`: "cotton or linen" against linen is held 5 times. `silent_veto.py`: "under 3 kg" against 2 kg is vetoed. |
| **W7** deferral words inside a consent decline at the last message | **Confirmed, new, low exposure** | `defer_hold.py`: with one message, "Let me think... yes, that is fine." and three others decline on both paths; v8 buys all 24 rows. |
| **W8** the summed reserve takes interview messages | **Confirmed, new; a trade, as he says** | `reserve.py`: approval + total + brand with 3 messages leaves 0 interview messages (v8 2). The code path writes the non-approval duties into one message, so the sum over-reserves. |
| **W9** a second approval; a re-asked refusal never read | **Confirmed, new** | `approval_twice.py`: "May I finalise this for you?" gets a second, code-written approval. `reask_last_round.py`: "No, don't order it." to the re-ask in the gate's last round, and the gate says go. |
| Plausible: `order_proven` with 3 steps spends the choose step and then has no room | **Confirmed** | `proven_room.py`: v10 with 3 steps left gives `proven_order_no_room`; with 4 it buys. |

## 2. Codex's findings

| Finding | Assessment | Evidence |
|---|---|---|
| **A** the loop's checkout with one step left skips `buy_holds` | **Confirmed, pre-existing** | Probe A1: a 3500 cart against 3000 is bought at the last step by v8 and v10. |
| A: `bare_finish` ignores a recorded refusal | **Confirmed, pre-existing** | Probe A2: a basket the approval reply refused is bought by `bare_finish` in v8 and v10. |
| A: an item with no units is not a fault | **Confirmed by reading, pre-existing in effect** | `basket_faults` compares units only for an item with a nonzero allocation. `whole_cart` covers a short cart only where a refusal is possible. |
| A: a partial add is booked as the command's quantity | **Partially supported by reading** | `note_cart` takes the quantity from the call when the reply does not state one. Not probed. |
| A: a gate lookup that raises the total after the check | **Confirmed by reading, new ordering** | F4 checks the basket before `gate('order')`. A tool call inside the gate can change the observed price, and no check follows. |
| **B** the ten-times rule waives a known same-unit cap | **Confirmed; v8's behaviour, a regression against v9** | Probe B: a 1100 cart against a total budget of 100 is bought by v8 and v10. The rule that fixed Wesley's V8 (dollars against cents) has no evidence of a unit mismatch. It applies to every ratio above ten. |
| B: per-unit cap read as price × quantity in `proven_candidates` | **Confirmed by reading, pre-existing** | `proven_candidates` multiplies by `item.qty` under "each", where F7 made `basket_faults` per unit. |
| **C** an approval outlives a quote change | **Confirmed by reading, new form** | `approval_open` reads the log after `cart_at`. A price change without a cart change does not reopen it. |
| C: an unrecognised tool call or a failed message send ends the gate with go | **Confirmed by reading** | `gate` breaks on a call whose name is not a schema, and the fallback covers only an absent call. |
| C: a deferral then an acknowledgement clears the hold | **Confirmed, new** | Probe C3: v10 re-asks (2 messages) and buys on "Ta very much, that's logged." The plan's R-B said a deferral holds "unless a yes follows". An acknowledgement is not a yes. |
| **D** an exclusion read as a pick | **Confirmed, new** | Probe D: "Not p-h2, anything else is fine." makes v10 buy p-h2; v8 buys p-h1. |
| D: an unoffered listing, and a refused add that drops the pick on retry | **Confirmed by reading, new** | `shopper_pick` searches every read listing of the item, not the offered ones. `order_proven`'s retry calls `proven_basket` again without the pick. |
| **E** `silent_check` vetoes "black or navy" against black | **Confirmed, new** | The same as W6. |
| **F** F2 and F3 on mixed duties; an address question that says "order" | **Confirmed, new** | W3 for F2. Probe F3: "Can you confirm the delivery address for this order?" is replaced by the approval question while an approval is due. |
| F: correlated distinct properties pass F5 | **Confirmed by construction** | A perfect correlation passes the agreement test. The rule checks association, not identity. |
| F: an ownerless or negated gate reading | **Confirmed, pre-existing in the reading; v10's value test does not catch it** | Probe F6: "Yes, but nothing in red." read as "color: red" is recorded by v8 and v10. `_value_grounded` matches "red" after negation is dropped, and the gate assigns item 0. |
| F: "MB/s" read as megabits | **Confirmed by reading, new** | F9's rewrite lowercases before turning "mb/s" into "mbps", so megabytes per second become megabits. |
| The plan's gate 4 not met: no basket smoke on the frozen bytes | **Agreed** | The build log ran run61 on the frozen bytes only, because the balance did not fit the baskets too. The gate was read as met on earlier bytes' baskets. That reading should have been stated as partial, and it is stated so here. |

## 3. What the builder got wrong

These belong to the build:
- **Fail-unsafe defaults** where the plan asked for checks.
  - P1's stray-line test, run with no owner evidence (W1). The agent's own `fit_proven` already treats a single item
    as owning every line.
  - The loop hold that ignores additive tools (W2).
  - The ten-times rule without unit evidence (B).
- **Lexical triggers again.**
  - `OFFER_STEP` (W3) and `ORDER_ASK` (F3, W9) read words, not the step a message serves. That is the same kind of
    defect the v9 reviews named for I3 and P5.
- **Readers of replies without polarity or scope.**
  - `shopper_pick` (W4, D) reads stop words and exclusions as picks.
  - `_value_grounded` (W5, F6) drops normalised values and keeps negated ones.
  - `silent_check` (W6, E) uses a raw value match instead of the agent's own `need_holds`.
- **R-B's state.** A hold is cleared by a re-ask's acknowledgement (C3) and left unread in the last round (W9). Both
  depart from the confirmed rule.
- **The smoke reading.** Gate 4 was reported as met without the basket run on the frozen bytes.

## 4. What a v11 would need (for the user's decision)

Wesley's order, with Codex's additions placed where they belong. Each item has its judge.

1. **The purchase boundary.**
   - W1: a single item owns every line, an untied line is flagged and never zeroed, and an empty cart is never
     checked out.
   - W2: `fix_counts` before the basket check.
   - Codex A: the same check at every dispatch, including the last step and `bare_finish`, and a recorded refusal
     honoured there.
   - Codex B: the ten-times rule only on evidence of a unit mismatch.
   - Judges: `stray_false`, `stray_finish`, `additive_qty`, probes A1, A2 and B; `each_scope` and `unit_budget`
     unchanged.
2. **Message scope.**
   - W3: the rewrite tied to the shelf-offer step the message serves.
   - F3 and W9: the approval wording only for an approval message, read by its role.
   - Judges: `offer_step`, `two_choose_steps`, probe F3, `approval_twice`; the cola replay still names pack type.
3. **Reply readers.**
   - W4 and D: a pick only by id or a distinguishing title phrase among the offered listings, never from a negation
     or a no-preference reply.
   - W5 and F6: value grounding under the agent's own matching, with polarity kept.
   - Judges: `pick_stopwords`, probe D, `f1_choose` still p-h2; `value_ground`, probe F6, and C-V3b still cotton.
4. **R-B and R-C as confirmed.**
   - C3 and W9: a hold released only by a yes; the last re-ask's reply read.
   - W7: a deferral followed by a consent in the same reply is not a hold.
   - W6 and E: `silent_check` through `need_holds`, at most one hold.
   - Judges: probe C3, `reask_last_round`, `defer_hold`, `silent_loop`, `silent_veto`; the R-B and R-C probes of
     `review_v9_cases`.
5. **The rest.**
   - W8: reserve what the code sends.
   - The quote change (C) reopens the approval.
   - A gate lookup is followed by the basket check.
   - "MB/s" kept as bytes.
   - `order_proven`'s choose step only with room for the basket.
6. **The record.**
   - Wesley's and Codex's cases as `checks/review_v10_cases.py`.
   - Wesley's step-wording check.
   - A paid smoke of the replica and baskets on the frozen bytes.
   - **Budget.** D-F2-1 has $0.0888 left, so that smoke needs a raise.

**Not in that list, for a later plan:**
- Q5's cause in PLAN's naming rule (Wesley 3.1);
- Codex's unresolved items: partial add, fees, stock counts.
