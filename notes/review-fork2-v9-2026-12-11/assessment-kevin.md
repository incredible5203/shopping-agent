# Assessment of the two v9 reviews (Kevin's session)

**What was assessed.**
- [Codex's review](review_KevinC.md) (`eba6e5969`).
- [Wesley's review](README.md) (`0e5d40e40`).
- Both review `forks/fork_2/agent_v9.py` (`84ad97c0…`, frozen at `3c0c13380`) against v8 (`1dab23ef…`, submitted for
  race 51).
- Both originals are left unchanged.

**How.** Each finding was treated as a claim and checked against the frozen bytes:
- Wesley's scripts were rerun on v8 and v9. The outputs matched his `out/` files.
- Codex left no scripts. His central claims were reproduced with
  [scripts-kevin/codex_probes.py](scripts-kevin/codex_probes.py) ([v8](scripts-kevin/codex_probes.v8.out),
  [v9](scripts-kevin/codex_probes.v9.out)).
- The rest were checked by reading the code.

Each finding is marked:
- **new** when v9 introduced it;
- **pre-existing** when v8 shows it too.

**The verdict, shared.** v9 should not replace v8. v8 stays the submitted version. Both reviews agree on this, and so
does this assessment.

## 1. Wesley's findings

| Finding | Assessment | Evidence |
|---|---|---|
| Q1-Q5 and G2, as dispositioned in his section 2 | **Agreed** | His three instrument biases are correct and are recorded for anyone reading I1's numbers. Q3: his drawn-decoy rerun (24.8 against 21.0) and the size caveat are accepted. "Not established as a gain" is the right reading. |
| Q2's trace wording (section 3.2) | **Agreed** | `list_settled` after a no-preference reply records a search policy, not knowledge about the shopper. Rename it to "passed". |
| **V1** title preference demotes the cheapest correct listing | **Confirmed, new, high** | Rerun: `d2_pick.py` (run35: v8 picks the correct 3199 listing, v9 the `not_the_best_option` 3353 one). `title_swap_replay.py`: 1 checkout move and 4 D2 orders turned from correct to `not_the_best_option`, 0 gains. The cause: `_plain_words("Men's")` yields "s", which equals the size value "s"; and the preference sorts before price. The build's evidence was an association replay (5/18 against 48/82). The plan's own judge for Q6 was a pairwise replay over decisions, and that judge was not run before building. This is the builder's error. |
| **V2** `step_ask` rewrites every choose-stage message | **Confirmed, new, high** | Rerun `step_ask_brand.py` and `step_ask_item.py`: the delivery-slot and brand questions become "which pack type …", and the cola offer in a basket takes the hoodie's colour. The plan scoped I3 to "a gate or step message that asks for the shopper's choice", but the build applied it to every choose-stage message. |
| **V3** P5 replaces every order-stage message when an approval is due | **Confirmed, new, high** | Rerun `order_text.py`: address and size checks become the approval question. `order_two_steps.py`: the approval is sent 3 times and the brand step never. |
| **V4** `twin_pair` pairs different properties and settled ones | **Confirmed, new, medium** | Rerun `twin_distinct.py`: "table features" leads and pushes "material" out; at width 1 it replaces "table size". `twin_told.py`: "pack type" leads though it was told or required. The plan said the agent's `twin_keys` pairs. The build used a lexical rule instead. |
| **V5** "each" budget read as price × quantity in P1 | **Confirmed, new, low exposure** | Rerun `each_scope.py`: v8 buys 2 at 2000 within 3000 each; v9 declines on all three paths. |
| **V6** P1 is not on the loop's checkout | **Confirmed, pre-existing behaviour; the build log overclaims** | Rerun `loop_checkout.py`: the over-budget cart is bought on the third checkout in v8 and v9. The build log's plan-items row ("one basket check on every purchase path") was wrong and has been corrected in the build log. |
| **V7** "Mb/s" read as the data unit | **Confirmed, new, low** | Rerun `units.py`: v9 drops "100 mbps" from "At least 100 Mb/s."; v8 keeps it. The other conversions are right. "cl" is missing in both. |
| **V8** no unit-mismatch guard in P1 | **Confirmed, new, low** | Rerun `unit_budget.py`: v9 declines "the total 2500 is above the budget 30"; v8 buys. |
| **V9** PLAN's premise contradicts itself | **Confirmed, low** | By reading. His wording is adopted. |
| H1's "no clamping" not built | **Confirmed** | `entry_item` still clamps. The grounding's `owns_reply` rejects an invalid item number before it is used, but the plan's stated change was not made, and the build log did not say so. |
| Reported and not reproduced by Wesley: approval before the `finish` repair | **Confirmed here, new, high** | `codex_probes.py` C-V2b: v9 asks "The basket holds 1 line, total 7000. Shall I go ahead?" for 2 units, mends to 1 and buys with that approval while a message is left. v8 buys the 2 units. The mend and the rebuild run after the gate. |
| Reported: `order_proven` runs `gate('choose')` before a proven basket is known | **Confirmed by reading, new, medium** | `order_proven` calls `gate('choose')`, then `proven_basket()`. A message and steps can be spent with no basket to buy. |
| Reported: budget grounding drops relative changes ("200 more") | **Confirmed by reading, new, low** | The budget stands only if a stated number equals it, or equals it × or ÷ 100. |
| Reported: P2's check-model veto after any gate "no" | **Accepted as the plan's trade** | P2 consults the check model by design. Its false-alarm rate is not measured. |

## 2. Codex's findings

| Finding | Assessment | Evidence |
|---|---|---|
| **V1** checkout on an invalid or superseded cart: the loop's checkout | **Confirmed, pre-existing** | The same as Wesley's V6. |
| V1: `basket_faults` accepts too few units and lines no item owns | **Confirmed, new gap in P1** | C-V1a: 1 unit where 2 are asked gives no fault. C-V1b: an extra mug line gives no fault. P1 checks excess only, and skips unowned lines. |
| V1: the recovery path validates the planned picks, not the cart | **Confirmed by reading** | `order_proven` calls `basket_faults(picks)`. A partial cart addition is not seen. |
| V1: a direct buy in `bare_finish` and after a refused forced buy plus `rebuild_cart` | **Confirmed by reading, pre-existing paths** | P1 is not applied there. The plan named "`finish`'s forced buy and its rebuild". |
| V1: a delivery fee in the payable total; a stock count read as a flag | **Unresolved** | No ORO contract with a fee has been seen. Not probed. |
| V1: `fitted_basket` ignores a device change | **Partially supported** | By reading, it tries part replacements against the original device only. A wrong decline is plausible; not probed. |
| **V2** consent inferred from gate completion: no call with messages spent, an outage, the last step | **Confirmed, pre-existing** | The v8 assessment recorded it as the accepted trade. It needs a decision, not a silent carry-over. |
| V2: an undecided reply ("let me think") leads to checkout | **Confirmed by reading, pre-existing** | Only a recorded refusal vetoes, by v8's rule. |
| V2: the proof matcher accepts an unrelated fresh message as approval | **Confirmed, partial fix** | C-V2c: an informational message after the cart change proves the approval step, in v8 and v9. P3 removed only the tool-line case. |
| V2: the approval is reused after the `finish` repair | **Confirmed, new, high** | C-V2b, as above. |
| V2: `keep_messages` reserves the stage maximum, not the sum | **Confirmed by reading, pre-existing** | Two one-message duties at the same stage get one reserved message. |
| **V3** a late amendment with no check verdict | **Confirmed, pre-existing hole, partly closed** | C-V3a: "it must be wool", only cotton stated, the check model silent. v8 and v9 both buy cotton. `check_cart` returns the same empty string for "pass" and "unavailable". |
| V3: the gate's reading is taken without H1's grounding | **Confirmed, new consequence** | C-V3b: the reply accepts cotton and the gate model reads "material: wool". v9 swaps to the wool listing and buys it; v8 buys cotton. The gate path calls `take_heard` directly. P2 and the rebuild make that reading decide the order. |
| **V4** message rewriting (choose and order) | **Confirmed, new** | The same as Wesley's V2 and V3. |
| V4: P4's choose step ignores the shopper's selection | **Confirmed, new in D2's path; pre-existing in `finish`** | `f1_choose.py` rerun: the reply "The fleece one, p-h2, please." and v9's `order_proven` buys p-h1. `finish(again=True)` does the same in v8 and v9. |
| **V5** the title cue outranks price; a costlier clean line starves the second item | **Confirmed in its mechanism, new** | The same cause as Wesley's V1. The two-item decline follows from the sort key; not separately probed. |
| **V6** a no-preference reply retires every listed label | **Accepted as the measured policy** | `blocks_i2` lost to `blocks_open` (15/20 against 23/23). Rename the trace, as Wesley asks. |
| V6: `clear_quiet` on a later pacing reply retires an earlier follower | **Unresolved** | Not probed. `clear_quiet` is v8 code. |
| V6: a twin re-inserted after being stated | **Confirmed** | The same as Wesley's V4 (`twin_told`). |
| V6: H1 drops "30 mm" and does not keep the requirement unresolved | **Partially supported** | The drop is by design. Keeping an unresolved need for a re-read is a new mechanism, to be judged on its cost. |
| V6: "thirty centimeters" passes with a wrong unit | **Partially supported by reading** | Number words and unit pairs are parsed separately. Not probed. |
| V6: a false `free` or `drop` for a property the question names and the answer does not | **Confirmed by reading, new design weakness** | H1 grounds a withdrawal in the question or the answer. When the question lists several properties, the question cannot ground which one is waived. |
| V6: a shared word in two item names misattributes | **Partially supported** | `owns_reply` uses the item name's roots. Low. |
| V6: a length answer can ground a budget (× 100) | **Confirmed by reading, low** | No money evidence is required. |
| V6: "Anything but oak." takes the quiet path | **Confirmed, pre-existing** | C-V6i, v8 and v9. `NO_PREFERENCE_CUE` matches "anything", and "oak" is below the known-word length. |
| I1's position check is in-sample, and `_is_reveal` counts a field mention as a reveal | **Confirmed by reading** | Judge 1 reconstructs the same pool it is fitted on. `_is_reveal` accepts any reply containing the field name. Both bias the instrument, not the agent. |

## 3. What the builder got wrong

These belong to the build, not to the plan:
- **Q6 was built without its own judge.** The plan said "not built until judged" by a pairwise replay over decisions,
  and the build used an association replay instead.
- **I3, P5 and I4 were built wider than the plan.**
  - I3: every choose-stage message, where the plan said a choice message that names no property.
  - P5: every order-stage message, where the plan said the approval message.
  - I4: a lexical twin rule, where the plan said the `twin_keys` pairs.
- **P1 missed paths the plan listed and the build log claimed covered:**
  - the loop's checkout;
  - the rebuild's retry;
  - `bare_finish`.
- **P1 ran its repair after the approval.** This created a new process defect (C-V2b).
- **The build log overclaims in two places:**
  - "P1 one basket check on every purchase";
  - H1's "no clamping", which was stated in the plan and not built.
- **The offline checks passed while these defects were present.** Each new check tested its own case and no
  neighbouring one: no other step, no second order-stage duty, no possessive title, no different-property twin.

## 4. What a v9.1 would need (for the user's decision)

In the order both reviews give, with each item's judge:

1. **V1 (Q6).** Remove `title_swap` and the `title_conflict` sort key. Judge: `title_swap_replay.py` with no correct
   order lost, and `d123_replay` gains back to 7.
2. **V2 (I3).** Apply `step_ask` only to the shelf-offer choice message that names no property, with the property from
   that step's item. Judge: `step_ask_brand`, `step_ask_item`, and the cola replay (pack type still revealed).
3. **V3 (P5).** Replace only the message that does the approval step, while that step is not yet done. Narrow
   `APPROVAL_ASK`. Judge: `order_text`, `order_two_steps`, `polarity.py`, `authority_r1_r2`.
4. **The `finish` repair before the approval** (C-V2b). Mend and rebuild first, then ask. Judge: C-V2b, which must
   ask once for the basket that is bought.
5. **V4 (I4).** Pair only `twin_keys` pairs or keys seen with the same values, never a told, required or settled one.
   Judge: `twin_distinct`, `twin_told`, `twin_pair`, the cola replay.
6. **The gate's reading through H1's grounding** (C-V3b). Judge: C-V3b buys cotton; `p2_silent` and the wool case
   unchanged.
7. **P1's reading and scope.** One reading of "each" (V5), a unit-mismatch guard (V8), exact quantities and owned
   lines (C-V1a/b), and a decision on the loop's checkout (V6).
8. **The low items:** "Mb/s" and "cl" (V7), PLAN's premise (V9), and the trace word "passed".

**Left as decisions, not fixes:**
- consent from gate completion with no message (C-V2a, the v8 trade);
- undecided replies;
- the silent check model (C-V3a).

They change when an order may go out, so they need the user's word.

**Budget.** D-F2-1 has $0.4803 left of $11.00. A v9.1 smoke (replica and baskets, about $0.50) does not fit without a
raise.
