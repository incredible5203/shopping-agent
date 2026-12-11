# fork_2 update plan: `agent_v9.py` (confirmed)

**Status.** Confirmed by the user on December 11, 2026, about 16:35 UTC, with the spend raise of section 7 ("The v9
plan is confirmed and the budget raise is approved. Start the build.", translated). The build is recorded in
[build-log-agent-v9.md](build-log-agent-v9.md). The draft was written about 16:30 UTC. The user's instruction:
"Write the v9 update plan draft in that order. For the items that need an execution trace, the paid evaluation is
approved; proceed with it." (translated). "That order" is the order proposed in the
[assessment of the post-qualifying reviews](../../notes/fork2-v8-qualifying-defects-2026-12-11/assessment-kevin.md),
section 3.

**Builder and author.** Kevin's session. **Reviewer.** Wesley.

**Baseline.** v8 (`agent_v8.py`, `1dab23ef…`), submitted for race 51 as `train` version 2 (qualifying 0.8834). The
next submission is allowed from 2026-12-12 09:38 UTC.

**The sources.**
- Wesley's [post-qualifying defects](../../notes/fork2-v8-qualifying-defects-2026-12-11/README.md) (Q1-Q6).
- Codex's [post-qualifying review](../../notes/review-fork2-v8-2026-12-11/post-qualifying-review_KevinC.md) (Q1-Q2,
  C1-C5).
- The builder's [assessment](../../notes/fork2-v8-qualifying-defects-2026-12-11/assessment-kevin.md) of both.

**Method (binding, as in v4-v8).**
- A package removes an invariant defect at its cause.
- Each package is judged by an exact decision replay.
- No rule depends on one race's rates, wording or catalogue.
- The build rules hold: the $0.0377 ceiling with its pre-call check, the size limit, no explanatory text, no code
  from other lines, and D44.

**One addition.** The interview is judged on a replica whose shopper follows the measured rule (step 1). The old
replica's shopper credits what the qualifying shopper does not answer.

## 0. The invariant this plan rests on

**The shopper's rule.** It was read in the practice world's code (D44) and measured on the qualifying record (2,744
question and held-back property pairs).
- Each message is classified to one subject: the first listed property the shopper holds.
  - A held-back property gets its reveal.
  - A decoy gets a no-preference reply.
  - A property the shopper does not hold is passed over.
- The measured rates: a held-back property named alone is revealed 99.0%, named first of several 87.6%, and named
  after other properties 45.4%. The property in front decides that last rate.

**Its consequences:**
- a message yields at most one held-back property;
- a property listed behind a decoy goes unanswered;
- a no-preference reply proves only that the first listed property is not held back.

## 1. The instrument (first; no agent change)

### I1. The replica's shopper follows the rule (Wesley Q1)

**The defect.** `Shopper.reply` (`tests/r20_replica_world.py`) reveals a held-back property a new question touches
at a band's average rate, wherever it stands.
- Against the record: 59.0% alone (record 99.0%), 50.8% first of several (87.6%), 48.9% after others (45.4%).
- It scored v8 29/30 where qualifying lost three tasks.

**The change.**
- **A question the record holds keeps its recorded reply.** That reply is real data.
- **A new question follows the rule.** The subjects are the task's held-back properties plus its decoys. The first
  listed subject answers, and the rest of the message is ignored.
  - Decoys come from the recorded answers where the record measures them.
  - Elsewhere they are drawn per episode from the category's properties, so no layout can learn a fixed list.
  - A property is recognised by its name and the shopper's own aliases (the task's `aliases`), so a twin such as
    "pack size" behaves as the record shows.
- **A race variant adds pacing replies** to stacked questions at the race-measured rate, for race judgement only.

**The judges (offline, then paid).**
1. Offline, it reproduces the record's reveal rates by position (section 0), within a stated tolerance.
2. Offline, given v8's qualifying questions, it loses the three tasks; given v0's, it wins them.
3. **Paid, the calibration.** The real qualifying measured v0 (0.9333) and v8 (0.8834) on the same 30 tasks. One
   run of each on the new replica must rank them the same way on those tasks, with v8's three held-back losses
   reproduced.
4. **Paid, the new baseline.** The old smoke range (runs 27-51) no longer applies. The calibration runs and one v6 run
   start the new range.

## 2. The interview (judged on I1's replica)

### I2. One settle rule for every question (Wesley Q2 = Codex Q1)

**The defect.** `settle` (v8 lines 8019-8022) marks every property of a short question as asked after a
no-preference reply. `reorder_lane` already applies the rule to longer lists.

**The change.**
- One rule for every question length:
  - after a reveal, the properties listed before the answered one are settled (passed over), and those behind it
    stay open;
  - after a no-preference reply, only the first listed property is settled.
- "Asked" means tested in that sense.
- PLAN's premise ("a property the shopper has no view on gets 'don't mind'") is corrected: one message answers one
  subject.

**The judge.** `settle_replay.py` (Wesley) as a check:
- the router recovers network;
- then I1's replica, on all known-point requests.

### I3. A step message names the property the choice is about (Wesley Q4)

**The defect.** The cola step asked "which would you like?", naming no property, and spent one of three messages.

**The change.** A gate or step message that asks for the shopper's choice names the property the shelf's options
differ in: the listed key whose values split the options, in the shopper's categorical form ("which pack type would
you like: single cans or 12-packs?").

**The judge.** A decision replay of the cola step: the message names the property, and on I1's replica it reveals
pack type.

### I4. Twin keys named together, the categorical twin first (Wesley Q5)

**The defect.** The plan named "pack size", the key more listings carry, where the shopper's subject is "pack type".
With "pack type" first the record reveals 8 of 8; with "pack size" first, 52 of 82.

**The change.**
- When two listed keys name one property (the agent's `twin_keys` pairs), both are named, adjacent, in one question.
- The categorical twin comes first: the one whose values are kinds, not counts or measures.

**The judge.** The recorded answers, and I1's replica.

### I5. The lead allocation chosen by measured yield (Wesley Q3)

**The defect.** Every message's lead goes to the plan's top three ranks, which do not find held-back properties: D6
ranks them 1st-3rd in 16 of 32 point-runs. The common properties that rank highest are the decoys the record shows
blocking.

**The change.** Choose among allocations by expected yield under the rule. The candidates:
- A' (ranks 1-3 lead);
- consecutive blocks;
- promoting a property that sat behind a no-preference lead (made possible by I2).

**The judge.**
- I1's replica, on every request whose held-back properties and decoys are known: the 7 qualifying and the 6
  practice-world requests.
- Chosen on one world and confirmed on the other.

**Not decided by:** the three tasks v8 lost.

## 3. Purchase validation (offline decision replays; built alongside section 2)

### P1. One validation of the transaction at every purchase (Codex C1)

**The defect.** Each purchase path checks a different subset. Probed on v6, v7 and v8:
- `finish` buys a held line over the budget, and 2 units where 1 is asked;
- D2's `proven_basket` chooses item by item, with no joint-fit check.

**The change.** One `basket_valid(lines)` used by every purchase entry point before the buy call:
- **The paths.** The loop's checkout, `finish`'s forced buy and its rebuild, D2's `order_proven`, the review
  purchase and `swap_checkout`.
- **What it checks.** The exact quantities against each item's quantity; the budget, for each item and in total;
  stock; the caps; and joint fit, the agent's own `fit_faults` and bound pairs.
- **On a failed check.** The path does not buy. It repairs through the existing cart paths when steps allow, or goes
  on to end without a purchase.

**The judge.** The builder's probes ([c123_probe.py](../../notes/fork2-v8-qualifying-defects-2026-12-11/scripts-kevin/c123_probe.py))
and a joint-fit case:
- an over-budget line is not bought;
- excess units are corrected or not bought;
- an incompatible pair is not ordered by D2.

The valid fast checkout and the decline controls stay unchanged.

### P2. A requirement stated at approval is checked before `finish` buys (Codex C3)

**The defect.** After a gate "no" that stated a new requirement, `finish` buys the cart even when the code's own
ruling rules it out ("it has to be wool" with only cotton in the cart). When a listing meets the requirement, the
code already swaps to it.

**The change.** After a gate "no", `finish` re-runs the code's rulings on the cart under the requirements in force
(`ruled_lines(read=True)`):
- a ruled-out line goes through the existing swap paths;
- if none can replace it, the episode ends without a purchase;
- v8's rule stays: only a recorded refusal vetoes a basket that passes.

**The judge.** Wesley's `model_gate_told` "wool" row becomes a judged case: no purchase of cotton. The controls stay:
a met requirement is bought, a neutral hold is bought, and a refusal is not.

### P3. A message is reserved for a due approval (Codex C2)

**The defect.** With no message left, a due approval is skipped and the order goes out without it.
- The outage case Codex reported was not reproduced: with messages left, `code_gate` asks.
- The proof matcher `unproven_steps` accepts log references; Codex reported it and it is not yet probed.

**The change.**
- The interview's message budget keeps one message when an approval step is due at the order stage. The PLAN's
  message count accounts for it.
- `unproven_steps` is probed first and changed only on a reproduced case.

**The judge.** An approval task with three messages: the approval is always sent. The interview's message use is
replayed on the known-point requests to show the cost.

### P4. D2 runs the choose-stage step when due (B7 / R3)

**The change.** `order_proven` runs `gate('choose')` before carting when it is due, under the same room rule.

**The judge.** The v5 review's `f1_choose`.

### P5. The code writes the approval question (Wesley G2)

**The change.** At the order stage the approval message is the code's fixed yes/no question
(`code_gate_text`), so the reply grammar always reads an answer to a known polarity. The gate model still judges
whether the step is due and done.

**The judge.** Wesley's `polarity.py`: "No, just make sure it is black." to a reversed question cannot occur. The G1
controls stay.

## 4. The hearing layer (Codex C4, C5)

### H1. Grounding keeps units, item ownership and the authority to withdraw (C4)

**The changes.**
- **Units.** Compared when both the value and the answer state one, by unit family and conversion. F5 left units
  out.
- **Item ownership.** A need's item is the sent question's item, unless the reply names another item.
- **No clamping.** `entry_item` no longer clamps an invalid item number into range.
- **Withdrawals.** `free`, `drop` and budget changes are grounded in the reply that makes them.

**Measurement (paid, approved).** A probe of the HEAR reader on recorded and constructed replies:
- unit pairs, multi-item baskets, and replies that decline one property while another stands;
- it gives each error's rate before and after the change.

### H2. The quiet path only for a positive no-preference reading (C5)

**The change.**
- `quiet_reply` skips the reader only when the reply matches a no-preference reading.
- A short unseen value goes to the reader.

**The judge.** Codex's oak and bamboo cases, and the recorded no-preference replies, which must still skip.

## 5. `t-6d9462687c` (Q6): the trace and its result

**Found without a paid call.**
- The request has no cheapest rule (`cheapest: false`), so a valid but dearer order would be labelled
  `not_the_best_option`.
- The two 2012-cent "Dean … Wood Metal Legs …" listings are labelled `request_not_met`, while their field says "table
  base: solid". The aisle observes "solid", "legs" and "trestle" under that key.
- CHECK's own reading rule makes the field decide when it states the wanted value. So the check passes the Dean set,
  whatever its title says.

**The paid trace (approved; run52, four replica episodes with v8, $0.0369).**
- All four ordered a 2-cent Qidor set, labelled correct.
- The replica's search showed Qidor first; the live run 0's search showed the Dean set first.
- The choice therefore follows the search's order. The check model never saw the Dean set in the replica.

**The rule tested and rejected.** "A field value is not proof when the title states another observed value of the
same key and not the wanted one", replayed over every labelled replica order
([title_conflict_replay.py](../../notes/fork2-v8-qualifying-defects-2026-12-11/scripts-kevin/title_conflict_replay.py),
[out](../../notes/fork2-v8-qualifying-defects-2026-12-11/scripts-kevin/title_conflict_replay.out)):
- it flags 13 `request_not_met` listings, including both Dean sets;
- it also flags 8 listings labelled correct. In `t-56b3551396` shoes titled "Red" with a black field are correct, so
  there the field decided.
- The labels follow the field in some tasks and not in others. As a hard rule it would refuse correct orders. This
  agrees with H5 ("no general mechanism found").

**What stays a candidate (not built until judged).** A soft preference, never an exclusion: among candidates that
are equally eligible, prefer one whose title does not state another observed value of a required key.
- In `t-6d9462687c` it picks the Qidor set.
- **Its judge.** A replay over the labelled orders: where a flagged and an unflagged eligible candidate coexist, is
  the unflagged one labelled correct more often?

## 6. Gates

1. **The build gate** and team originality.
2. **Every decision replay above passes.** The existing checks pass or are adjudicated, among them
   `authority_r1_r2`, the review cases, `d123_replay` and `no_wrong_decline`.
3. **I1's offline judges and paid calibration** (section 1).
4. **The paid smoke** on I1's replica against the new baseline. It reads no regression and, for section 2, the
   held-back reveal rate.
5. **Freeze,** then Wesley's review.

## 7. Spend

- **The balance.** D-F2-1 ($9.00) has $0.3003 after the Q6 trace (run52, $0.0369).
- **The estimate:**
  - I1's calibration and baseline: about $1.30 (v0, v8, v6);
  - the HEAR probe: under $0.05;
  - the smoke: about $0.55.
- **The request.** These need a raise, which needs the user's word. The plan asks for +$2.00 (to $11.00), recorded at
  confirmation.

## 8. Not in this plan

Agreeing with Wesley's section 6:
- a decoy word list;
- v0's layout copied for its three wins;
- one property per message as a fixed rule;
- a better hint reader judged without I1.

Still open:
- shopper answers inside tool results;
- D3's value-word search (its paging alternative needs I1's replica to be judged);
- the power-scale reading;
- the confused-reply gap.
