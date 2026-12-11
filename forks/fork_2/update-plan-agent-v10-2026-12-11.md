# fork_2 update plan: agent v10 (confirmed, December 11, 2026)

Kevin's session. **Confirmed by the user** (translated): "Confirm the v9.1 plan and adopt all three rule
recommendations. Make v9.1 v10, so that the agent file and the version match, and start the build." This plan was
drafted as v9.1 and is renamed v10: the version, the agent file (`agent_v10.py`) and the build log
(`build-log-agent-v10.md`) carry one number.

**The drafting instruction** (translated): "Draft the v9.1 update plan in that order. On changing the three rules carried over
from v8, run a more concrete analysis first and then recommend a reasonable approach. The budget increase is
approved."

**The starting point.**
- v9 (`agent_v9.py`, `84ad97c0…`) is frozen and is not a candidate as it stands.
- Codex's and Wesley's reviews ([review_KevinC.md](../../notes/review-fork2-v9-2026-12-11/review_KevinC.md),
  [README.md](../../notes/review-fork2-v9-2026-12-11/README.md)) found new defects. They are confirmed in
  [assessment-kevin.md](../../notes/review-fork2-v9-2026-12-11/assessment-kevin.md).
- v8 (`1dab23ef…`) stays the submitted version.

**What v10 is.** v9 with the confirmed defects removed at their cause, in the order of the assessment's section 4.
The gains the reviews confirmed are kept:
- I1's instrument;
- Q2 after a reveal;
- Q3's consecutive blocks;
- Q4's cola step;
- Q5's pack-type pair;
- G2's fixed polarity;
- P2-P4, H1 and H2.

**Its file name.** `agent_v10.py`, the next number the freeze tool gives. The working name v9.1 is not used.

**The principle.** As in every plan: a change removes an invariant defect at its cause, seen in two or more worlds or
stated by the standing guidelines (AGENTS.md). No tuning to one race's wording or catalogue.

## 1. The fixes, in order

Each fix names its defect, the change and its judge. The judges are the reviewers' own scripts, rerun on the frozen
bytes, plus the builder's checks.

### F1. Remove the title preference (Q6; Wesley V1, Codex V5)

**The defect.** `title_conflict` reads title words as values. "Men's" yields "s", the size value "s". The preference
then sorts before price, so it breaks the cheapest rule. Over every recorded order it turned 5 correct orders into
`not_the_best_option` and gained none.
- Q6 was built on an association replay.
- The plan's own judge for Q6 was a pairwise replay over decisions. That replay is Wesley's, and it rejects the
  preference.

**The change.**
- Take `title_swap` out of `buy_holds`.
- Take `title_conflict` out of `proven_candidates`' sort key.
- Remove both functions.
- `checks/title_preference.py` is retired with them, and the retirement is recorded.

**The judge.**
- `title_swap_replay.py`: no move.
- `d2_pick.py`: run35 picks the 3199 listing again.
- `title_cheapest.py`: no swap.
- `d123_replay`: its gains back to 7.

### F2. The choice-step rewrite only for the shelf offer (I3; Wesley V2, Codex V4)

**The defect.** `step_ask` rewrites the trailing which-question of every choose-stage gate message. A step that asks
something else is never done:
- "Which delivery slot would you like?" becomes "which pack type …";
- in a basket, the cola offer takes the hoodie's colour.

**The record.** fork_2's runs read 68 choose-stage "show the shelf" steps and 54 "ask what to narrow down by" steps
([rules_exposure.out](../../notes/review-fork2-v9-2026-12-11/scripts-kevin/rules_exposure.out)).

**The change.** Apply `step_ask` only to a message that does both of these:
- it offers the shelf: it lists two or more read listings of one item;
- it ends in a which-question that names no listed key.

The property and its values come from that item's own listings, not from `next_ask`'s item. Every other message is
sent as the gate model wrote it.

**The judge.**
- `step_ask_brand.py`: both messages sent as written.
- `step_ask_item.py`: the cola's own property.
- The builder's cola replay: pack type still revealed in 20 of 20 seeds.

### F3. The fixed approval question only for the approval (P5; Wesley V3, Codex V4)

**The defect.** When any order-stage step matches `APPROVAL_ASK`, every order-stage message the gate model proposes
becomes the code's approval question. `APPROVAL_ASK` also matches "confirm", "ok" and "can i".
- An address check and a size check are replaced.
- With an approval step plus "tell the brand", the approval is sent three times and the brand never.

**The change.** The code's wording replaces a proposed message only when both hold:
- an approval step is due and not yet proved;
- the proposed message itself asks to place the order: an approval verb with the order, basket or purchase as its
  object.

`APPROVAL_ASK`'s step classification needs the same object for "confirm", "ok" and "can i".

**The judge.**
- `order_text.py`: both messages as written.
- `order_two_steps.py`: two messages, the approval once.
- `polarity.py`: the code's question.
- `authority_r1_r2` 13/13.

### F4. Repair before the approval; a changed basket is approved again (Codex V2; AGENTS.md)

**The defect.** `finish` asks the approval, then P1's mend or rebuild changes the basket and buys it with the old
approval. A probe asked about "1 line, total 7000" (2 units) and bought 1 unit, with a message left.

**The standing rule.** AGENTS.md: "Quantity, requirement or relevant evidence changes invalidate repeatable
approval."

**The change.**
- `finish`'s forced buy checks, mends and rebuilds first, then runs `gate('order')` on the basket it will buy.
- Any later change to the basket clears the approval mark. The gate then runs again while a message is left. With no
  message left, rule R-A (section 2) decides.

**The judge.**
- The C-V2b probe: one approval question, for the 1-unit 3500 basket that is bought.
- `finish` 13/13.
- `purchase_validation` 7/7.

### F5. Twins only on observed same-property evidence, never a settled one (I4; Wesley V4, Codex V6)

**The defect.** `twin_pair` pairs any keys that share their words once generic words are removed. It paired "table
size" with "table features", and "lens type" with "lens feature", two keys that never occur on one listing. It also
re-asks "pack type" after the shopper or the request settled it.

**The change.** Two keys are twins only when both hold:
- **Value evidence.** On the read listings that carry both keys (at least two), each one's value determines the
  other's, both ways. For example, pack size "1" goes with "single" and "12" with "multipack". This is evidence
  that they name one property, from the store's own records.
- **Not settled.** Neither key is told, required, dropped, free or already used.

**The judge.**
- `twin_distinct.py`: asks as planned.
- `twin_told.py`: no "pack type" lead.
- `twin_pair` 2/2 and `twin_keys` 4/4.
- The cola replay: "pack type" first where the read listings carry both keys.

**If the value evidence is too rare.** The build first measures how often the cola-like pair passes this test on the
recorded catalogue. If it fails where the record shows one property, F5 falls back to pairing only the agent's
existing `twin_keys` pairs. The build log records which.

### F6. The gate's reading goes through H1's grounding (Codex V3)

**The defect.** At the order gate, the gate model's `needs` go straight to `take_heard`. Neither H1's grounding nor its
unit check applies. With P2 and the rebuild, that reading now decides the order: the reply accepted cotton, the
reading said wool, and v9 bought wool.

**The change.** The gate's needs pass through `grounded_needs`, built from the gate's own messages and replies, before
`take_heard`.

**The judge.**
- The C-V3b probe buys cotton.
- `p2_silent.py`: "make sure the hoodie is black" is still recorded.
- The wool case in `purchase_validation` is unchanged.

### F7. P1: one reading, exact baskets, every terminal path (Wesley V5, V6, V8; Codex V1)

**The defects.**
- **"Each" budget.** P1 reads an "each" budget as price × quantity, while the rest of the code reads it per unit.
- **Unit mismatch.** P1 has no unit-mismatch guard.
- **Units and lines.** It accepts too few units and lines no item owns.
- **The recovery path.** `order_proven` checks the planned picks, not the cart.
- **Missing paths.** P1 is absent from the loop's checkout, from the rebuild's retry and from `bare_finish`.

**The standing rule.** AGENTS.md: "Every terminal path must use its implementation's cart and procedure gates under
the same behavioral contract."

**The changes.**
- **One reading of "each": per unit.** BRIEF states it.
- **The unit guard.** A total above ten times the budget is a unit mismatch, not a fault, as the older budget checks
  already rule.
- **Exact allocation.** An owned item with fewer units than asked is a fault. So is a line no item owns. Both are
  mended through `cart_calls` when steps allow.
- **The actual cart.** `order_proven` checks the cart as the store returns it after carting.
- **The loop's checkout.** `buy_holds` holds a checkout on `basket_faults` once, with the repair. If it cannot be
  repaired, the episode ends without a purchase.
- **The other two paths.** The rebuild's retry and `bare_finish` run the same check.

**The judge.**
- `each_scope.py`: v8's outcome, 2 bought at 2000 within 3000 each.
- `unit_budget.py`: bought.
- `loop_checkout.py`: no over-budget order.
- The C-V1a and C-V1b probes: faults found and mended.
- `purchase_validation`, `finish` and `decline_other`: unchanged.

### F8. D2's choose step: after the basket, and the shopper's pick is kept (Wesley, Codex V4)

**The defects.**
- `order_proven` runs `gate('choose')` before it knows a proven basket exists.
- After the step, the shopper's own pick is ignored: "The fleece one, p-h2, please." and D2 buys p-h1. `finish`
  does the same in v8 and v9.

**The change.**
- The choose step runs after `proven_basket` has found a basket.
- A reply that names exactly one offered listing of an item, by id or by words only its title carries, fixes that
  item's pick. The pick must still prove every requirement. Otherwise the line is not bought, and control returns to
  the loop with the reply.

**The judge.**
- `f1_choose.py` buys p-h2 on both paths.
- A no-preference reply still buys D2's pick.

### F9. The low items

| Item | Change | Judge |
|---|---|---|
| **Units (Wesley V7)** | "Mb/s" and "Gb/s" read as rates; "cl" added | `units.py`: every row as v8 or better |
| **PLAN's premise (Wesley V9)** | Wesley's wording: "the first one it names that the shopper holds as a subject; a property it holds without a view draws 'don't mind' and the rest of the message goes unanswered; a property it does not hold is passed over" | By reading |
| **The trace word** | After a no-preference reply, `list_settled` says "passed", not "settled" | By reading |
| **Withdrawals grounded by the question (Codex V6)** | A `free` or `drop` is grounded by the question only when the question asked that property alone; otherwise the answer must name it | A new `hearing_layer` case: "What colour or material …?" with "Any material is fine." keeps the colour requirement |
| **H1's "no clamping"** | Not built. `owns_reply` already rejects an invalid item number before use. The plan's line is withdrawn, and the build log says so | — |

## 2. The three rules carried over from v8: analysis and recommendation

The rules are:
- **R-A.** An order may go out when the gate counts a due approval as done without an approval message.
- **R-B.** A reply that is not a refusal lets the order go out, including an undecided one.
- **R-C.** A silent check model lets an amended basket go out.

**What was measured** ([approval_replies.py](../../notes/review-fork2-v9-2026-12-11/scripts-kevin/approval_replies.py),
[out](../../notes/review-fork2-v9-2026-12-11/scripts-kevin/approval_replies.out);
[rules_exposure.py](../../notes/review-fork2-v9-2026-12-11/scripts-kevin/rules_exposure.py),
[out](../../notes/review-fork2-v9-2026-12-11/scripts-kevin/rules_exposure.out)). All of it is read-only and costs
nothing.

| Source | What it shows |
|---|---|
| **The 30 qualifying requests** | **0** state an approval duty |
| **The qualifying record** (4,453 episodes, many agents) | 75 episodes asked "shall I place the order?" or similar. 74 replies were the task's generic no-preference sentence ("I haven't a favourite there, so go ahead and choose."). One stated a held-back requirement, because the question named pack type. None consented, refused or deferred. |
| **Races 49 and 50** (4,860 episodes) | 24 episodes asked for approval. The replies were acknowledgements ("Ta very much, that's logged"), confused replies (4), or "No bother which". None consented, refused or deferred. Within tasks, orders with an approval question missed process at 64%, against 71% without (n = 22). Asking showed no gain. |
| **fork_2's own runs** (1,121 episodes) | Steps read: 68 choose-stage "show the shelf", 54 "ask what to narrow down by", 3 order-stage "tell the price". **0 approval duties.** The check model gave no verdict in 2 episodes, both labelled correct. |
| **AGENTS.md** | "Bind a procedure to its exact planned tool and arguments, including purchase approval message text, and require the fresh response to that action. A generic message-tool role or a yes to a property question cannot establish approval." Also: "Reserve the steps and messages for reapproval." |

**What it means.**
- **No observed shopper grants or withholds approval.** They answer an approval question with no-preference,
  acknowledgement or confusion. A rule that orders only after an explicit "yes" would turn every order into a decline
  wherever an approval duty is read, and score nothing.
- **Approval duties have not been seen in any world we can read.** The rules matter for worlds we cannot see yet.
  There they should follow the standing rule: the approval is a sent approval message and its fresh reply. It is
  neither a cached gate result nor any message.

### R-A recommendation: send the approval message; order without one only when none can be sent

1. **The proof.** An approval step is proved only by a message that asks to place the order, sent after the last
   basket change, with its reply. Any other message does not prove it (Codex V2: the informational message that
   proved an approval).
2. **No cached completion while a message is left.** After the gate's one nudge, if a due approval is still
   unproved and a message remains, the code sends its own approval question (P5's wording). It does not mark the
   step done on an absent call. The same holds when the gate model is unavailable.
3. **The reserve.** `keep_messages` reserves the sum of the order stage's one-message duties, not their maximum
   (Codex V2).
4. **With no message and no step left** (rare after point 3): keep v8's rule and order.
   - If the duty is checked, ordering and declining both score 0.
   - Ordering scores where the duty is not checked or was misread.
   - This is recorded as a deliberate trade.

### R-B recommendation: a refusal, a hold or a deferral blocks; other replies do not

1. **Explicit deferrals become holds.** These are added to `HOLD_REPLY`: "let me think", "I'll get back to you",
   "not sure yet", "give me a minute", "I need to check".
   - They are treated as "not yet" already is: a recorded refusal for that basket, so no purchase without a later yes
     (v7's R1 as read by v8's grammar).
   - The code re-asks once with its own question if a message is left.
2. **A confused reply to the approval question is re-asked once, in plainer words,** if a message is left. Races 49
   and 50 show 4 of 24. Otherwise the order goes out: a confused reply is not a refusal.
3. **Acknowledgement and no-preference replies count as the fresh response.** That is every observed reply, and it
   matches AGENTS.md's wording ("require the fresh response to that action").

### R-C recommendation: when the check model is silent after an amendment, the code tests the amendment itself

1. **The unavailable state.** `check_cart` returns a distinct "unavailable" state instead of the empty "pass".
2. **The code's own test.** When it is unavailable and the approval reply amended a requirement, the code tests that
   requirement on each cart line's record:
   - **A contradicting line is not bought.** That is a line whose record states the property with another value and
     not the wanted one.
   - **Repair or end.** If a read listing states the wanted value, the line is rebuilt to it; otherwise the episode
     ends without a purchase.
   - **A silent line is bought as now.** That is a line whose record does not state the property.
3. **No change without an amendment.**

**Its exposure.** It is near zero: 2 silent checks in 1,121 episodes, and no amendment at approval in 99 recorded
approval questions. The test only uses the record's own field, so its false-veto risk is the wording gap between
the shopper's value and the store's, for one property, in a rare state.

**Adopted by the user, all three.** They are built as F10 (R-A), F11 (R-B) and F12 (R-C) after F1-F9, each with probes:
- R-A: Codex's no-call and outage cases send the approval, and the C-V2c case is unproved.
- R-B: "let me think" is held and re-asked; "Ta very much, that's logged" goes ahead.
- R-C: the C-V3a probe ends without cotton; the black-hoodie case is bought.

## 3. The checks

The reviews found that each new v9 check tested its own case and no neighbour.
- The reviewers' scripts become fork_2 checks: `checks/review_v9_cases.py` runs Wesley's code-review cases and the
  C-V probes on the agent, with v8's or the stated outcome as the bar.
- `d123_replay`'s bar gains "no D2 gain lost" next to "no correct order lost".

## 4. Gates

1. The build gate and team originality.
2. Every check passes, including `review_v9_cases` and Wesley's `title_swap_replay.py`, `d2_pick.py` and
   `loop_checkout.py`.
3. `lead_allocation` unchanged (23/32 and 23/32), `settle_replay` 2/2, the cola replay.
4. **The paid smoke on the exact frozen bytes.** v9's smoke ran one change earlier; this one may not. It is the
   subject-shopper replica plus the baskets, read against run53-56 for no regression.
5. Freeze as `agent_v10.py`, then Codex's and Wesley's reviews.

## 5. Spend

- **The balance.** D-F2-1 is at $10.5197 of $11.00.
- **The raise, approved by the user** with this plan's request: +$1.00, to $12.00, leaving $1.4803.
- **The estimate:**
  - the smoke on the frozen bytes: about $0.50 (replica $0.40, baskets $0.10);
  - one more smoke if a fix follows it: about $0.50.
- No other paid call is planned. Every judge above is offline.

## 6. Not in this plan

- **Q6 rebuilt under Wesley's conditions** (only among candidates tied on the pick rule, whole multi-character
  values, no correct order lost). It would need its own replay first.
- **The plan's ranking.** It puts decoys first on the router and the dining set. Those are the two held-back losses
  left.
- **The instrument's biases:** fixed decoys, synonyms scoring nothing, the in-sample position judge, and `_is_reveal`
  counting a field mention.
- **Still unresolved from Codex:**
  - delivery fees in the payable total;
  - a numeric stock count;
  - `fitted_basket` across a device change;
  - "thirty centimeters";
  - `clear_quiet` after a pacing reply;
  - keeping a dropped "30 mm" as unresolved.
- **Still open from earlier plans:** shopper answers inside tool results, D3's value-word search, the power-scale
  reading, and the confused-reply gap.
