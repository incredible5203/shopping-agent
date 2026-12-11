# fork_2 v8 after qualifying: the builder's assessment of the two reviews

**Written.** December 11, 2026, about 16:20-16:45 UTC, by Kevin's builder session, for the user, Wesley and the next
fork_2 plan.

**The reviews assessed.**
- **Wesley's** [README.md](README.md) in this folder (`7454e021d`): Q1-Q6.
- **Codex's (KevinC)** [post-qualifying-review_KevinC.md](../review-fork2-v8-2026-12-11/post-qualifying-review_KevinC.md)
  (`8d8f6be36`): Q1-Q2 and C1-C5.

**The method.** Each finding is assessed as AGENTS.md's review section asks: confirmed, partially supported, rejected
or unresolved, with its evidence.
- Wesley's four scripts were rerun. They match his saved outputs, apart from a header line in `settle_replay`.
- Codex's review came without scripts. Its controller findings C1-C3 were reproduced with the builder's own probes
  on v6, v7 and v8 ([scripts-kevin/c123_probe.py](scripts-kevin/c123_probe.py),
  [out](scripts-kevin/c123_probe.out)). The others were checked in v8's code.
- No paid call was made, and no agent file was changed.

## 1. The two reviews agree on the main finding

The qualifying losses are an interview defect against a shopper rule that holds in any world:
- each message is classified to one subject, the first listed property the shopper holds;
- a held-back property gets its reveal;
- a decoy gets a no-preference reply;
- a property the shopper does not hold is passed over.

Wesley measured the rule on 2,744 recorded question and held-back property pairs
([position_law.out](out/position_law.out)):

| The held-back property | Revealed |
|---|---|
| Named alone | 99.0% |
| Named first of several | 87.6% |
| Named after others | 45.4% |

The property in front decides that last row: material, set pieces, max upload speed, capacity and flavour block (0
of 6 to 0 of 26); table height, ports and occasion are passed over (18/22 to 26/31).

Codex reaches the same mechanism from v8's code (Q1) and adds the caution that the first written property does not
always control: a property the shopper does not hold is skipped. Wesley's rule ("the first listed property the
shopper holds") already states that.

## 2. Verdicts

| Finding | Verdict | Evidence |
|---|---|---|
| **Wesley Q1.** The replica's shopper is position-blind and credited v8's losing questions | **Confirmed.** | [replica_vs_record.out](out/replica_vs_record.out) reproduced. Against the record, the replica gives 59.0% for a property named alone (record 99.0%), 50.8% first of several (87.6%) and 48.9% after others (45.4%). It under-credits a lead and credits a trailing property as much. It cannot tell a good layout from a bad one. |
| **Wesley Q2 = Codex Q1.** A no-preference reply settles every property of a short question | **Confirmed.** | v8 lines 8019-8022: when a reply is not confused and the list has three properties or fewer (`list_short`), every label is marked used. `settle_replay` reproduces v8's qualifying questions exactly, and with the rule "only what the reply tested is settled" it recovers the router's network. The dining set needs Q3 as well. |
| **Wesley Q3.** The lead allocation rests on a rank that does not find held-back properties | **Confirmed as a measurement.** The countermeasure needs Q1 first. | [split_rank.out](out/split_rank.out) reproduced. Neither coverage nor candidate split ranks the held-back key high (table base 6th and 11th, network 8th and 13th, pack type 6th). D6's plan ranks give 16 of 32 at ranks 1-3. Choosing the allocation by measured yield on a rule-faithful replica, held out by world, is the right judge. Switching to v0's layout because it won three tasks is not (Wesley 4.3, agreed). |
| **Wesley Q4.** A choose-step message named no property and cost a message | **Confirmed** from the record. | The cola step asked "which would you like?" in both runs and drew no-preference replies. Under the rule a message without a held property cannot reveal one. |
| **Wesley Q5.** Twin keys named by coverage ("pack size" for "pack type") | **Confirmed** from the record. | [position_law.out](out/position_law.out): pack type named first of several is revealed 60 of 90 (66.7%), the only held-back property below 100% in that row. The record attributes the gap to "pack size" leading (52/82), against "pack type" leading (8/8). |
| **Wesley Q6 = Codex Q2.** `t-6d9462687c`: a listing whose record states the requirement was labelled wrong | **Unresolved**, as both reviews say. | Price (2 against 2012 cents) and the title's "Metal Legs" coincide across the 12 listings, so the record cannot separate an implicit cheapest choice from a title conflict. A trace is needed. |
| **Codex C1.** Terminal checkout bypasses current transaction constraints | **Confirmed. Pre-existing in v6, v7 and v8.** | **Probe.** With a held line at 5000 against a 4000 budget, `finish` buys it. With 2 units held where 1 is asked, `finish` buys 2. **Code.** `proven_basket` (D2) chooses item by item and has no joint check (`fit_faults`, `bound` or `link_plan`), so a basket of individually proven but incompatible lines can be ordered. Not probed here. |
| **Codex C2.** Missing required approval is accepted as approval | **Partially supported.** | **Not reproduced.** "A reader outage … permitted checkout with no approval message." With the gate model failing and messages left, `code_gate` sent the approval question and bought on "yes" (v6, v7 and v8). **Confirmed and pre-existing.** With no message available, checkout proceeds without approval. That is the old trade (an order without approval and a decline both fail the process, and only the decline is certain to). The real gap is that no message is reserved for a due approval. The proof matcher (`unproven_steps`) accepting log references is a source finding, not probed. |
| **Codex C3.** A late new requirement is recorded and then ignored at `finish` | **Confirmed in its exact scope. Not a regression from v6.** | **When a listing meets the new requirement.** "It has to be wool" at approval, with a wool listing read: v6, v7 and v8 all swap to it and buy it, correctly. **When no listing meets it.** Wesley's `model_gate_told` "wool" row: v6 and v8 buy the cotton line, which the code itself rules out under the new requirement (`ruled_out` returns "material: wool"). v7 held it only through its told-as-refusal rule, which caused the v7 review's F1. **The cause.** `finish` buys after a gate "no" without re-running the code's rulings on the amended requirements. |
| **Codex C4.** Reply grounding loses ownership, units and the authority to withdraw | **Confirmed as mechanisms; frequency unmeasured.** | `_need_grounded` compares numbers and words but not units: F5 chose not to compare units, which lets a misread unit through. `grounded_needs` does not check the entry's item against the question's item, and `entry_item` (line 3274) clamps any item number into range. `free` and `drop` are applied without grounding. Each needs a model error to act; the recorded readings show none (83/83, 11/11). |
| **Codex C5.** Short relevant replies can bypass interpretation | **Confirmed as a mechanism, pre-existing.** | `quiet_reply` (line 8399) skips a reply with no digit and no word overlap with known words. A short value the agent has not seen ("oak") is skipped. |

## 3. What this means for the next plan

**The order, by expected effect on the main-race score and by what each step needs to be judged.**

1. **Q1, the instrument.** Rebuild the replica's shopper on the measured rule.
   - Its subjects are the held-back properties plus decoys. Decoys come from the record where measured, and are
     drawn per episode elsewhere.
   - It answers the first listed subject and ignores the rest. Race pacing replies can be added for race
     judgement.
   - **Its judge:** it reproduces the position table, loses v8's three tasks from v8's questions, and wins them from
     v0's.
   - It changes no agent file. Every interview change after it depends on it.
2. **The interview, on Q1's replica:**
   - Q2: one settle rule, and PLAN's premise corrected;
   - Q4: a step message names the property the choice is about;
   - Q5: twin keys named together, the categorical twin first;
   - then Q3: the lead allocation chosen by measured yield on known-point requests, held out by world.
3. **Purchase validation, judged by offline decision replays:**
   - C1: one validation of the transaction at every purchase: quantities, budget, stock and joint fit, including
     `finish` and D2;
   - C3: `finish` re-runs the code's rulings after a gate "no" that stated a requirement;
   - C2: a message reserved for a due approval.

   These are correctness fixes with no recorded race case, unlike the interview's measured losses. They are cheap
   and testable offline, so they can be built alongside step 2.
4. **The hearing layer (C4, C5).** Units compared when both sides state them, item ownership kept, withdrawals
   grounded, and short values read. Each acts only on a model error, so these come after steps 1-3.
5. **Q6.** Open until a trace separates its two readings.

**Not proposed** (agreeing with Wesley's section 6):
- a decoy word list;
- v0's layout copied for its three wins;
- one property per message as a fixed rule;
- a better hint reader judged without Q1.

## 4. Q6's trace (December 11, about 16:30-16:45 UTC; paid, approved by the user)

**The trace.** run52: four replica episodes of `t-6d9462687c` with v8, $0.0369 in all.
- All four ordered a 2-cent Qidor set, labelled correct.
- The replica's search showed the Qidor sets first; the live run 0's showed the Dean set first. The choice follows the
  search's order.

**The cause in our code, found by reading.** CHECK's reading rule makes a field that names the required property
decide whenever it states the wanted value, whatever the title says. The Dean set's field says "table base: solid"
and its title "Wood Metal Legs". The check therefore passes it by design.

**The rule tested.** A field value is not proof when the title states another observed value of the same key and not
the wanted one. It was replayed over every labelled replica order
([title_conflict_replay.py](scripts-kevin/title_conflict_replay.py), [out](scripts-kevin/title_conflict_replay.out)).
- It flags 13 `request_not_met` listings, both Dean sets among them.
- It also flags 8 listings labelled correct. In `t-56b3551396` shoes titled "Red" with a black field are labelled
  correct.
- The labels follow the field in some tasks and the title (or something unseen) in others.

**The verdict on Q6.**
- The "implicit cheapest" reading is excluded: there is no cheapest rule, and a dearer valid order would be labelled
  `not_the_best_option`.
- A hard title-over-field rule is rejected: it would refuse correct orders.
- What stays is a soft preference among equally eligible candidates, to be judged by replay
  ([v9 plan](../../forks/fork_2/update-plan-agent-v9-2026-12-11.md), section 5).
