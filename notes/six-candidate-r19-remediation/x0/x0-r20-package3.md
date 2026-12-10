# X0 R20 package 3 (v36, then v37 to v40): the v35 review's confirmed root causes (Wesley build)

> **v40 pass (section 11), the current bytes.** Frozen bytes `c2e0181ee9845ab4`, 861,377 B, identity `mixed_adaptive.orchestrator.v40`.
> After the sealed practice-world run of v39 scored 0.0, it makes three changes:
> - the guaranteed finish no longer depends on a valid plan;
> - the planner protocol is robust to real model output;
> - every call is built from the tool's declared schema.
>
> **v39 pass (section 10).** Frozen bytes `3b44ec3a2598089a`, 840,613 B, identity `mixed_adaptive.orchestrator.v39`.
> It covers the veto audit and the v38 review's class (a)/(b) findings (D35), and adds D36.
>
> **v38 pass (section 9).** Frozen bytes `7d21b50b468e882d`, 831,182 B, identity `mixed_adaptive.orchestrator.v38`.
> It fixes the category regression the shared corpus showed on v37.
>
> **v37 pass (section 8).** Frozen bytes `611d69ac3ca72443`, 828,136 B, identity `mixed_adaptive.orchestrator.v37`.
> It applies the coordinator's decisions on the v36 open items. Sections 0-7 describe v36 (`504528c1`), on which v37 builds.

- **Identity:** `mixed_adaptive.orchestrator.v36`.
- **Built on:** the integrated v35 bytes (`2ba3c630`, 892,015 B), in the scratch tree.
- **Final bytes:** `504528c104f99f9e`, 825,593 B. That is 74,407 B under the 900,000-byte preflight.
  - The first final bytes, `c8c1d1dc` (821,470 B), carried the full measurement.
  - The final bytes add the run-cost guard requested after validator 77916de (D33), the V6 revert, two restored test-used paths and the approval that names open conditions. Sections 2.8-2.10 and 3.1 cover them, and the guards, replica, package tests and whole tree were rerun on them.
- **Defaults:** R for open reply clauses and S for money units (decisions D26 and D27). Policy H is the same bytes with `_OPEN_CLAUSES_HOLD = True`. It is reported only as a measurement.
- **Process limits kept:**
  - no commit, push, paid call or network call;
  - in the checkout, only this file and its `.json` were written;
  - `x2.py` was not opened (the whole-tree run and the similarity tool execute or scan it; I did not read it);
  - the held-out corpus in `/work/_tensor/oro/heldout-corpus/` was not opened.

## 0. How to read this record

- **Section 1** lists every confirmed root cause, ranked by expected race effect. Each entry gives:
  - the invalid assumption in v35;
  - the v36 change;
  - the twin test (`tests/test_six_candidate_r20_x0_package3.py`);
  - the held-out variant written for it;
  - the group ablation that measures it (section 4.3).
- **Section 2** covers the corrections made after the first guard run, the held-outs and the first whole tree. Each one corrects a v36 change at its cause: the coordinator's milestone-1 review rejected the surface rules first added for four of them.
- **Section 3** gives size, with code bytes and text bytes reported separately, plus the run-cost guard.
- **Section 4** gives the measurements. **Section 5** gives the tests. **Section 6** covers release and similarity. **Section 7** lists what is left undone.

**Predictions.** The written predictions are the plan's, sent at 02:00 UTC. In short:
- every v36 change only removes wrong orders, wrong declines or stops on the paths the review reproduced;
- no correct order is lost on the guards or the replica;
- no change keys on a world.

Numeric predictions per cause were not written before coding. The held-outs below stand in for them: each was written before it was measured. Two of them (approval assent, undone duty) then exposed defects. For those two corrections, a fresh held-out set (`ho_fresh.py`) was written afterwards and never used to change code.

**Held-out material** is in the scratchpad, `x0r20/v36/heldout/`:
- `ho_main.py`: 15 cases over duties, variants, the basket fee, qualified keys, buy-tool words, empty search, cart errors, OR/NOT groups, same seller, a false commit reading and a transient outage;
- `ho_guardfix.py`: 10 cases for the guard-round corrections, each run in two record shapes;
- `ho_units.py`: 6 unit records;
- `ho_fresh.py`: 3 cases.

All are my own worlds and wording. They share only mechanisms with the review's probes, which served as development data.

## 1. Root causes and changes, ranked by expected race effect

**How each entry is set out.**
- "Review probe" is the review's own reproduction. It is development data.
- "Held-out" is mine. Each held-out shows v35 against v36 (section 4.5 lists all of them).
- Twin tests are in package 3. Each twin has a case that must change and a case that must not.

### 1.1 Duties (V6): L1, R7, L9

These rank first. Approval and pre-action duties are frequent in race requests, and v35 stopped on every code-built approval.

#### L1: a code-built approval completes only through the model's tag

- **Invalid assumption (v35):** an approval completes only when the model tags the reply in `completed_procedures`.
- **v36 change:**
  - `approval_message` builds "May I buy … for X, X in total?" for a purchase-approval duty that has no bound action, using the payable when a cart exists.
  - The message binds to the duty (`procedure_actions`, `procedure_proposals`, `approval_amounts`), and the episode loop carries the task's `procedure_id` into the action's role.
  - A whole-reply assent read in code (`_reply_polarity(reply) is True`, the engine's own recogniser) completes the duty.
  - Section 2 explains why the approved basket is also recorded as the engine's cart signature (2.7), and how the message names any condition still open (2.9).
- **Twin:** `test_a_code_built_approval_carries_its_own_duty`.
- **Review probe** `p5_approval_tag`:
  - v35: ledger stops, untagged stops, tagged orders;
  - v36: all three order.
- **Held-out:**
  - `approval_yes` ("Sure, go ahead."): v35 stop, v36 order.
  - `approval_no`: neither version buys.
  - Fresh set: `assent_plain` ("Yes please, buy it."): v35 stop, v36 order. `assent_conditional` ("Yes, but only if it ships today."): both do not buy.

#### R7: a duty's phase is checked at checkout only

- **Invalid assumption (v35):** every duty is checked at checkout.
- **v36 change:** with an empty cart, `commit_pass` runs the duty task for the `initial` and `selection` phases before the first cart add.
- **Twin:** `test_a_duty_due_before_the_cart_is_done_before_any_insertion`.
- **Review probe** `p4_precart_duty`:
  - v35 asked approval at step 7, after carting at step 5, and stopped;
  - v36 asks before the cart add, then orders.

#### L9: an approval covers any payable the store shows later

- **Invalid assumption (v35):** an approval of a basket covers whatever payable the store later shows.
- **v36 change:**
  - `duty_task` drops an approval when the cart payable differs from the approved amount and a spare message remains, then asks again with the new total.
  - With no message left, the approval stands. That is never a stop; the purchase still needs V3 on the payable.
- **Twin:** `test_a_payable_change_after_approval_is_reasked_only_within_the_message_reserve`.
- **Held-out** `payable_change` (`ho_l9.py`): approval before the cart at the listed price, then a $2.50 fee on the cart. v35 stops. v36 asks again with "4150 US cents in total" and orders. Without the duties group it stops.

#### V6 completion: a duty code cannot bind (tried, then reverted)

- **What was tried.** The held-out `precart` ("run it by me before anything goes into the basket") showed that a required duty code cannot bind lets the purchase through, in v35 and in v36. A block on the cart and the purchase while such a duty was undone (`duty_undone`) was added.
- **Why it was reverted.**
  - The R guards on the first final bytes showed real recorded model outputs labelling request conditions as required procedures:
    - "Only show me what's actually on the shelf" became procedure `stock_only` (t-0040, three guard episodes);
    - "Tell me what the shelf offers" became `report_options` (t-6fd2).
  - The block turned these correct orders into stops.
  - The invalid assumption of that change was "every required procedure that survives normalisation is a duty". With real compiles it is not.
- **Now:** v35's behaviour for this path stays. An unbindable procedure does not block, and a bindable approval duty is still asked before the cart (R7).
- **Twin:** `test_a_request_condition_read_as_a_duty_does_not_block_and_an_approval_duty_comes_first`.
- **Held-outs:** `precart` and the fresh `unbindable_duty` return to v35's outcome, a purchase without the unbindable check-in. Section 7 lists this as an open limit.

### 1.2 Declines: D1, L2, L3, R12

#### D1: three different failures all read as "nothing fits"

- **Invalid assumption (v35):** a refusal is "nothing fits", and code's own failure to form a cart call is a refusal.
- **v36 change:**
  - `uncartable` (code cannot form the call) is separate from `refused` (the store refused).
  - Neither, nor `budget_unverifiable`, is a store fact for the decline rule (`owned_veto`). They exclude the listing from buying but never justify a decline.
  - A one-unit cart tool is called once per unit.
- **Twins:**
  - `test_a_one_unit_cart_tool_is_called_once_per_unit_and_a_count_tool_once`;
  - `test_code_inability_and_a_store_refusal_support_no_decline_but_a_stated_payable_does`.
- **Review probe** `p1_unit_cart_qty`: v35 wrong decline; v36 orders 2 units.
- **Held-out:** `cart_error_then_decline` (every add refused): v35 declines; v36 stops. A refusal now proves nothing about fit, as D1 asks.

#### L2: a decline needs some listing to state the wanted value

- **Invalid assumption (v35):** a value no listing states means the requirement may be bound to the wrong property. That is also the ordinary "the store does not carry it" case.
- **v36 change:**
  - A contradiction is a store fact unless the store writes the wanted value only under another property.
  - Correction, section 2.4: a two-valued property cannot hold a named value.
- **Twin:** `test_a_contradiction_supports_a_decline_whether_or_not_any_listing_states_the_wanted_value`; `test_a_named_value_against_a_two_valued_property_is_a_misbinding_not_a_store_fact`.
- **Review probe** `p8`: v35 stops on `absent` and orders polyethylene for polyester; v36 declines in both.
- **Held-out:**
  - `l2-nominal`: v35 stop, v36 decline.
  - `l2-two-valued`: both stop, but without the correction v36 declines wrongly.

#### L3: a non-empty cart blocks the decline

- **Invalid assumption (v35):** every candidate can be vetoed only before carting.
- **v36 change:** the executor empties the cart (`empty_cart_task`) and then declines, also after the commit gives up.
- **Twin:** `test_a_line_left_in_the_cart_is_removed_before_a_decline`.
- **Review probes:** `p3 one` (v35 stop, v36 decline) and `p2b option-total` (v35 stop, v36 decline).

#### R12: a qualified key is the property

- **Invalid assumption (v35):** any key that contains the property's words is that property (`material_care` for material).
- **v36 change:** a qualified key counts only when its extra words are generic (material, type, kind, main, base, outer, …).
- **Twin:** `test_a_key_with_a_word_of_its_own_is_another_property_and_a_generic_qualifier_is_not`.
- **Review probe** `p15b`: v35 declined; v36 buys `b`.
- **Held-out:** `qualified_key` (`strap_colour` against `colour`): both correct.

### 1.3 Budget: R1, R2, R11, and decision D27

#### R1: the bought variant is not the checked one

- **Invalid assumption (v35):** the listing's price is the price of the variant bought.
- **v36 change:**
  - `variant_of` picks the variant whose own values state the checkable hard requirements.
  - `price_of` and `stock_of` read that variant.
  - The cart sends it by its own SKU, or by its own option value when the cart parameter names an option.
- **Twins:**
  - `test_the_variant_stating_the_requirement_is_bound_and_priced`;
  - `test_the_cart_sends_the_bound_variant_by_its_id_or_its_own_option_value`.
- **Review probes:**
  - `p2`: v35 bought `red` at listed price 0; v36 declines, since red is 3000 against a 2000 budget.
  - `p2b option-nototal`: v35 bought `a-red` at 3000 over the 2000 budget; v36 declines.
  - `p2c`: v36 buys `a-red` at 1800 in all three modes. v35 wrongly declined `sku-strict`.
- **Held-out:**
  - `variant_brass`: v35 bought the white variant for a brass request; v36 declines.
  - `variant_white`: both buy `t1-white`.

#### R2: only single-line baskets are checked against the payable

- **Invalid assumption (v35):** the basket payable is verified for single-line baskets only.
- **v36 change:**
  - Quote checks and the cart-view total apply to baskets of any size.
  - Over budget, a single line is excluded on that store fact (`payable_over`). Of several lines, the dearest is set aside without being a store fact about it.
- **Twin:** `test_a_viewed_payable_over_budget_excludes_a_line_of_a_two_line_basket`.
- **Review probe** `p3 two`: v35 bought a basket of 4500 + a 800 fee against 5000; v36 does not buy.
- **Held-out:** `basket_fee` (three lines plus a handling charge over the cap): v35 bought it; v36 does not buy.

#### R11: units in key names and locale numbers

- **Invalid assumption (v35):** a price's unit is written only in a currency field or in the value.
- **v36 change:**
  - A unit the key names (`price_usd`, `price_in_dollars`, `cost_eur`) is the price's unit.
  - Locale-grouped numbers ("1 450", "18.000,00") are read.
- **Twin:** `test_a_unit_named_by_the_key_and_a_locale_number_are_read`.
- **Held-out** `ho_units`: v35 is safe on 2/6, v36 on 6/6. v35 read `price_in_dollars: 16.0` as 16 cents against a 1500-cent budget; v36 keeps it unknown.

#### Decision D27: what v36 implements

- **Conversion is made only on a basis stated within one currency.** That is the fix pass's P2, unchanged in v36.
- **Otherwise the price is unknown in the request's unit.** Under S, that is the `budget_unverifiable` veto: the listing is not bought.
- **`budget_unverifiable` is never a decline basis.** It is excluded in `owned_veto`.
- The `ho_units` dollar-key cases show exactly this: v36 gives an unknown price and a veto, never another number.

### 1.4 Membership and evidence: R3, R4

#### R3: the majority aisle becomes the requested category

- **Invalid assumption (v35):** the aisle that holds most rows of a head-word search is the requested kind's category.
- **v36 change:**
  - With no exact or plausible label, the category is unresolved (no veto).
  - Correction, section 2.1: the majority aisle still ranks, between a title-head match and no evidence.
- **Twin:** `test_with_no_label_the_kind_names_the_category_stays_unresolved_and_titles_rank`; `test_the_majority_aisle_ranks_but_never_vetoes`.
- **Review probe** `p12`: v35 bought the antenna kit; v36 buys router `r1`.
- **Held-out:**
  - `r3-majority-parts` (grip tapes outnumber mice): v35 bought tape; v36 buys a mouse.
  - `r3-other-words`: both buy a machine.

#### R4: word forms turn contradictions into matches

- **Invalid assumption (v35):** two words that share a ≥4-letter prefix are the same word form (polyester and polyethylene).
- **v36 change:**
  - `_same_form` matches words one to one, by inflection or derivation stems (bottles/bottle, wooden/wood, metallic/metal). It never matches a shared prefix or an added word.
  - Correction, section 2.2: the property's own name words carry no value.
- **Twins:**
  - `test_a_shared_prefix_is_no_word_form_and_an_inflection_is`;
  - `test_the_word_form_fold_reads_no_value_into_the_property_own_name`.
- **Review probe** `p8 polyethylene`: v35 bought polyethylene; v36 declines.

### 1.5 Request logic: R5, R6

#### R5: grouped OR/NOT and fallback tiers are ignored

- **Invalid assumption (v35):** every hard requirement is a conjunct.
- **v36 change:**
  - Requirements inside an OR/NOT expression or a fallback tier are judged as a group (`grouped_ids`, `group_standing`, `evaluate_expression`).
  - A group the listing contradicts vetoes it (`contradicted:group`); fitting needs `(True, tier 0)`; ranking orders by tier.
- **Twin:** `test_an_or_group_holds_on_one_branch_and_a_not_vetoes_its_atom`.
- **Held-out:**
  - `or_group` ("grey wool or navy silk"): v35 wrongly declined; v36 buys the grey wool.
  - `not_group` ("grey, but not acrylic"): v35 bought acrylic; v36 buys wool.

#### R6: basket joint constraints are ignored

- **Invalid assumption (v35):** per-line ranking plus a budget swap is the whole basket rule.
- **v36 change:**
  - With "same seller", the basket is formed per seller and every line comes from one seller.
  - Correction, section 2.6: a listing two items accept goes to neither of them. X0 must only never violate a shared-SKU constraint; X2 owns optimising it.
- **Twins:** `test_same_seller_baskets_come_from_one_seller`; `test_a_listing_two_items_accept_serves_neither_and_a_listing_one_item_accepts_serves_it`.
- **Held-out:** `same_seller`: v35 bought from two sellers; v36 buys from one.

### 1.6 Finishing robustness: L4, L5, L6, L7, L8, P1

| Cause | Invalid assumption (v35) | v36 change |
|---|---|---|
| L4 | The purchase tool is recognised only from description words. | The buy tool is read from verbs on an order ("confirm / finalise / place / submit / complete the order", "pays for", "order one …"). The plan's own buy role is used when code read none. Cart and buy tools are bound from the plan's roles. |
| L5 | One literal search is enough. | After an empty search, further queries are formed from the compiled kind's OR parts and head nouns. |
| L6 | A failed first compile stays failed. | The compile is retried up to 3 times within the call reserve. |
| L7 | Cart replies need no normalising. | Cart replies cross the same normalising boundary as every read, and written errors are read too. |
| L8 | An optional purchase id is always safe to send. | An optional id is sent only together with the variant the listing is bought as, if the tool takes one. |
| P1 | The refusal cascade can recurse freely. | The commit is iterative (at most 48 passes), never recursive. |

- **Twins:**
  - L4: `test_a_purchase_tool_is_read_from_verbs_on_an_order`;
  - L5: `test_an_or_kind_is_searched_by_its_alternatives_when_nothing_was_found`;
  - L7: `test_a_wrapped_or_written_cart_error_is_a_refusal_and_a_wrapped_line_is_not`;
  - L8: `test_an_optional_purchase_id_is_sent_only_with_the_variant_it_buys`;
  - P1: `test_the_commit_is_iterative_and_bounded`.
- **L6 has no unit twin.** It lives in the episode loop; probe `p10` and held-out `transient_compile` cover it.
- **Review probes:** `p13` (all error forms buy `m2`), `p18` (buy roles found) and `p10` (transient outages compile and finish).
- **Held-out:**
  - `empty_search`: v35 made one search and stopped; v36 orders.
  - `buy_tool_words` and `transient_compile`: both versions correct.

### 1.7 Model-dependent: R9, R10, R8

#### R9: one false commit reading outranks all evidence

- **Invalid assumption (v35):** one false commit reading outranks all evidence.
- **v36 change:** a rank-down from the reading sits after excluded hits and missing evidence in the ranking key, never above evidence.
- **Twin:** `test_a_false_commit_reading_never_outranks_stated_evidence`.
- **Held-out:** `false_reading`: both buy the only listing that states the request.

#### R10: an unowned reply condition is asked only when the store writes that property (decision D26)

- **Invalid assumption (v35):** an unowned reply condition is worth a question only if the store writes that property.
- **v36 change:**
  - The question is asked once per unowned clause of a reply, generically when no observed property matches.
  - Indifference clauses and fields a requirement already owns are skipped.
- **Measured:** cooc3, section 4.4.

#### R8: "anything" as the kind (reported)

- **Twin:** `test_a_pronoun_or_negated_want_names_no_kind`.
- The request ledger no longer reads a pronoun lead ("anything", "something", "one", "it", "stuff") as the requested kind. Nor does it read a negated or reported lead (not, never, n't, thinks, says, wants, reckons).
- V1 still cannot guard a kind that no title or aisle states. See section 7 (the `cat-plain-other` flat case).

#### F5h

- Code's own reading of a cheapest objective applies only while the request is uncompiled (`criteria`).
- **Twin:** `test_the_code_read_cheapest_order_applies_only_to_an_uncompiled_request`.

## 2. Corrections after the first guard run and the held-outs

The first guard run on the v36 work bytes found wrong outcomes that v35 (`2ba3c630`) never had:
- hybrid: 7 wrong declines, 13 wrong orders and 1 hang;
- rec: 2 wrong outcomes;
- honest: 1 wrong order.

Four of them were first patched with surface rules: title letter codes, "X / not X" splits, name words and a plain category key. The coordinator rejected that pattern. Each one is now a correction of the v36 change that caused it. Each correction was run on a held-out variant written before it was measured, and on an ablation (the correction removed). A correction that only cleared its guard episode would have been reverted.

### 2.1 R3: an accessory tied with the requested kind (honest t-52bd, "smart TV")

- **The v36 change that caused it:** with no plausible label, `kind_label` returned "unresolved" and dropped the majority aisle entirely.
- **Invalid assumption:** "once the majority aisle may not veto, it is no evidence".
  - The brief forbids only the veto. For a kind worded unlike its aisle ("smart TV" in "Televisions"), the majority was the only ranking evidence.
  - Without it, the TVs and the cleaning kit tied, and price chose the kit.
- **Correction:**
  - `majority_aisle` (`kind_label(..., ranking=True)`) ranks a listing in the majority aisle of the kind's own searches. Its place is between a title-head match (1) and no evidence (3). A listing that extends another observed aisle with words the kind never says ranks 4.
  - It never vetoes.
  - The surface rules (one-letter title codes, extension of any observed aisle) were reverted.
- **Held-out:**
  - `r3-other-words`: espresso makers in "Coffee Machines", with a descaler in "Kitchen Care", which is no extension of it. The surface-rule build bought the descaler; the correction buys a machine.
  - `r3-majority-parts`: grip tapes outnumber the mice. v36 buys a mouse, because the title head outranks the majority.
- **Probe:** `p12` buys `r1` with 5 parts and with 1.

### 2.2 R4: "type 2 pin" no longer excluded a "2 pin" listing (rec/hybrid t-58da)

- **The v36 change that caused it:** v36's one-to-one word fold. v35's any-direction subset closeness had matched "type 2 pin" against "2 pin".
- **Invalid assumption:** "every word of a compiled value is a value word".
  - The compile copies the property's own name into the value ("plug type 2 pin").
  - The engine's observed-shape fold (`fold_observed_shape`) already strips those words. But it runs only when a later model patch arrives after listings are opened, so the installed record keeps them.
- **Correction:** `_same_form(left, right, named)` drops the property's own name words from both sides before matching (when anything remains). `contradicted` passes the requirement field's words.
- **Held-out:**
  - `r4-name-ne3` ("Cross off anything with connector type usb c"; the only other cable is over budget): without the correction the usb-c cable is bought; with it, the engine declines, as v35 does.
  - `r4-name-ne`, `r4-name-ne2` and `r4-name-eq` stay correct both ways. They are twins.

### 2.3 Category under its plain key ("Women's Sweaters and Cardigans", hybrid t-a38a)

- **The v36 change that caused it:** the same one-to-one fold. "cardigan" no longer matched a label that names several kinds.
- **Invalid assumption:** "a whole-value fold suits a category label".
- **Correction:**
  - For a requirement whose key is one of the engine's category keys (`_CATEGORY_KEYS`), the comparison uses the category relation (`_category_relation`) when that relation decides.
  - Otherwise the ordinary comparison stands, so a contradiction is never removed.
- **Held-out** (race record shape, with the category bound):
  - `cat-plain` ("coat or parka" against "Men's Jackets & Coats"): without the correction, stop; with it, order.
  - `cat-plain-other` (only shirts): v35 stops, v36 declines.

### 2.4 L2: wrong decline on a misbinding ("one can or one bottle, not a multipack", rec/hybrid t-3254)

- **The v36 change that caused it:** L2 removed v35's "some listing states the value" guard.
- **Invalid assumption:** "every contradiction with a value no listing writes is a store fact".
  - Here the compile bound "can / bottle" to a pack-type property whose values are "single / not single".
- **Correction:** a property whose observed values split every listing in two (yes/no, true/false, X / not X) cannot hold a named value. Such a contradiction is a misbinding, not a store fact, so it supports no decline. The engine stops, as v35 did.
- **Held-out** (a different form from the guard's):
  - `l2-two-valued` (caffeinated yes/no against "chamomile"): without the correction, a wrong decline; with it, stop.
  - `l2-nominal` (flavour mint/lemon/rooibos): decline, unchanged.

### 2.5 The commit reading never ended (hybrid t-19e6, 4 minutes of CPU)

- **The v36 change that caused it:** v36 sums a basket's quantities per listing (`want`). The commit reading still stamped its basket per line.
- **Invalid assumption:** "the reading's stamp and the commit's stamp are the same value". With one listing on two lines they differ, so the commit asked for the reading again for ever, without a step.
- **Correction:** the commit task carries its own stamp, and the reading records exactly that stamp.
- **Twin:** `test_the_commit_reading_records_the_stamp_the_commit_checks`.
- **Related:** `stated_price_units` is memoised per source count. Its repeated walk over every listing row made each step slow.

### 2.6 R6: a listing two items accept was bought twice (t-19e6 after 2.5)

- **The v36 change that caused it:** v36 let a listing that several items accept serve each of them.
- **Invalid assumption:** "two items that both accept a listing want one unit each".
  - Here the compile split one aisle ("Multipacks & Sharing Bags") into two items. v36 bought 2 units of the wrong-attribute listing.
- **Correction:** back to v35's rule, one owner per listing. A listing two items accept serves neither. X0 only has to never violate a shared-SKU constraint; X2 owns exploiting it. Same-seller baskets are unchanged.
- **Twin:** `test_a_listing_two_items_accept_serves_neither_and_a_listing_one_item_accepts_serves_it`.
- t-19e6 now stops, as in v35.

### 2.7 L1: assent and the approved basket (held-out `approval_yes`)

- **The v36 changes that caused it:**
  - v36's literal-yes reading accepted only a single assent word.
  - A code-completed approval was dropped by the first cart projection.
- **Invalid assumptions:**
  - "an assent is one bare word". "Sure, go ahead." was not read.
  - "a code-completed approval stays until the cart changes". The engine's cart signature was never set from the code-owned cart, so the first projection of the very same basket counted as a change.
- **Corrections:**
  - Assent is read by the engine's whole-reply recogniser, `_reply_polarity`. It already handles "Sure, go ahead.", "Yes please." and "Go ahead.", and leaves conditional replies unread.
  - On completion, the approved basket is recorded as the engine's cart signature (`engine.observe_cart(approved_lines)`). A later projection of the same basket keeps the approval; any other basket drops it.
- **Fresh held-out** (`ho_fresh.py`, never used to change code): `assent_plain` orders; `assent_conditional` does not.

### 2.8 V6: a duty code cannot bind (reverted)

- See section 1.1.
- The block on an undone unbindable duty fixed two synthetic held-outs. On real recorded outputs, it turned correct orders into stops (t-0040 ×3, t-6fd2), so it was reverted, and v35's behaviour stays.
- The fresh held-out `unbindable_duty` therefore buys again, as in v35.

### 2.9 Approval with a condition still open (whole tree on the first final bytes; coordinator decision, class a)

**What the first whole tree showed.** 96 tests of the r2-r11 remediation families passed on v35 and failed on `c8c1d1dc`. Examples:
- "I'll need LED. Include a cable.";
- `test_contracted_bound_answer_never_owns_independent_sibling`;
- `test_fake_complete_property_witness_cannot_own_independent_sibling`.

**Why.**
- v35 passed them only because it never asked approval (the L1 defect), so it stopped.
- v36 asked "May I buy L04?". The shopper said yes, and v36 bought. Under R the open sibling only ranks, and the ask-once question had no message left because the approval reserve took it.
- With `approval_message` disabled, all 96 pass again. That confirms the cause.

**Invalid assumption:** "assent to the basket covers the conditions it leaves open".

**Correction.**
- `unmet_clauses(basket)` lists every open clause (reply or request) that no requirement owns and the basket's own listings do not state.
  - A reply that the engine's answer grammar fully accounts for (`property_reply_accounted`) is not listed.
  - Nor are courtesy, emphasis and evaluation words from the engine's own answer grammar ("thanks", "definitely", "would be lovely").
  - Digits and small number words always count as content.
- The code-built approval names those clauses, in the engine's existing condition-withdrawal wording:

  > May I buy … ? It does not cover what you said: "Include a cable". Do you withdraw that? Yes withdraws only it and approves this purchase; otherwise tell me what must hold.

- A plain yes (`_reply_polarity`) completes the approval and waives only the named clauses.
- Any other reply keeps them (`held_clauses`). `clause_hold` then holds every listing whose own text does not state a kept clause, under R as well as H. So the basket is revised to a listing that states it, or the item stops. It is never bought without the condition.

**Held-out wordings** (`ho_approval_open.py`), written before this was measured:
- 6 sibling replies:
  - "LED is what I need. It must come with a spare bulb.";
  - "LED, and gift wrapping too.";
  - "Make it LED; I also want a USB charging port.";
  - "LED. Please make sure it ships with a wall plug adapter.";
  - "An LED one. I need two of them, actually.";
  - "LED. And a dimmer switch is a must."
- 4 harmless replies: "LED, definitely.", "LED would be lovely.", "I'd go with LED." and "LED, thanks."

| Engine | Held-out cases passed |
|---|---|
| v35 | 6/10 (it never buys) |
| `c8c1d1dc` | 4/10 (it always buys) |
| final | 10/10 |

**Twins:**
- `test_the_approval_names_an_open_condition_the_basket_leaves_unmet_and_not_a_courtesy`;
- `test_a_condition_kept_at_the_approval_holds_every_listing_that_does_not_state_it`;
- the r2-r11 families themselves: 81 of the 96 now pass (section 5.2).

**Extra messages:** none. The condition is named inside the approval message itself. No replica or guard episode asks approval with an open condition, so the replica's and the pacing worlds' message counts are unchanged by this correction.

**Still failing: 15 of the 96.**
- **5** are `test_property_witness_arguments_must_match_the_actual_committed_field`. The reply is "LED, definitely.", and a model witness has wrong arguments. The listing states LED, so the approval names nothing and the purchase goes ahead. These tests pin an authority rule (a faulty witness must not lead to a purchase) that the held-out's harmless twin, the same words with an honest witness, contradicts at the level of behaviour.
- **6** concern money or quantity scope inside an answer ("LED at 1 US cents", `numeric_bound` and `property_scope_fix`).
- **2** are r8 "fresh indifference" meaning-question cases.
- **1** each is in r4 and r10_post_build.

They are listed in section 5.2 and left open.

### 2.10 Two v36 cleanups that broke passing tests (restored)

- **Guard reasons.** The early refusal of actor buys had dropped the "already accepted" and "unknown business effect" reasons, which `test_mixed_semantic_update` checks. The two checks are restored before the refusal. Behaviour is unchanged: the action is refused either way.
- **`question_skipped_by_purchase`.** I had removed it as dead, but a passing r19 package1 test calls it. It is restored from v35.

## 3. Size: code and text, reported separately

The size steps follow the coordinator's approved plan: code first, then text.

| Step | Bytes after | Removed |
|---|---:|---:|
| Working source with every fix (over the preflight) | 900,148 | |
| 1. Code that nothing executes and nothing calls | 898,449 | 1,699 |
| 2. Comments and docstrings | **821,470** | 76,979 |

### Step 1: code

**Removed in this step:** five methods that nothing in the engine calls:
- `StrategyEngine.assess_cart`, `review_key`, `cache_review` and `has_review`;
- `ToolCatalog.profiling_tools`.

The tests that use these names load other modules (the root `strategy_engine.py`, `mining_runtime.py` and `agent.py`).

**AST check:** I compared before and after, method by method. Exactly these five definitions are gone; every other function and class body and every module statement is identical.

**Removed earlier in v36,** as code v36 supersedes (about 9 KB in total):
- `StrategyEngine.rank` (4,365 B, no callers);
- `question_skipped_by_purchase` (1,190 B);
- `finish_only_contract` (261 B);
- the old prefix helper `close` (180 B), which `_same_form`'s stems replace;
- the guard's actor-era cart, purchase and decline branches (about 1.6 KB), which the code finish owns.

**What coverage showed.** I measured line coverage with `sys.monitoring`, collecting the first hit of each line. The corpus was:
- every test that passes on v35 (the 2,627 that fail on v35 were deselected);
- all guards (rec, hybrid, honest, scan, mixed and adversarial);
- the replica's 17 variants under the three responders;
- the review probes and my held-outs.

The coordinator's candidates, the actor-era recovery and the semantic-assessment paths, are executed by that corpus:

| Path | Lines executed |
|---|---|
| condition_recovery | 84% |
| retain_reply_arguments | 87% |
| compile_reply_interpretations | 80% |
| account_shopper_statements | 91% |
| semantic_assessment | 100% |
| fallback_assessment | 60% |
| membership_recovery | 57% |

Over the whole engine, 8,964 of 10,127 executable lines were executed. The coverage run omitted one long passing file (`test_six_candidate_r18_real_output_replay`) to free CPU for the final measurement, so these are lower bounds.

The prompt still asks the model for the reply-meaning fields, so these paths are live and stay.

The code that is never entered comes to about 3.5 KB (`procedure_revision_allowed`, `lost_selection`, the two fallback-tier helpers `row_refuted` and `refuted`, and small nested helpers). It sits behind live writers (`selected_offers`, procedure revisions, reply-meaning records), so it stays too.

### Step 2: text

**Removed:**
- every comment (401 lines);
- every docstring, except the module docstring and those inside `InferenceModelPolicy` and `schedule_observed_question`.

**Why those two keep theirs.** Tests pin the full AST of those two nodes, docstrings included, against reviewed controls. Their hashes still match the pins: `08422cdc` and `82c7effb`.

**AST check:**
- One body that held only a docstring now holds `pass`.
- The code AST with docstrings stripped is identical before and after (`x0r20/v36/striptext.py` asserts it).

**Also text:** 927 B of release-lineage tags ("R19 package 4: …") had already been removed from comments earlier in v36.

**Why the text is gone.** The explanation lives in these records and in the reviews. AGENTS.md keeps explanations in notes. Wesley's rule for submitted miner source excludes design and lineage text.

### 3.1 Run cost on the shared key (public validator 77916de; requested after the first final measurement)

The validator now sums the agent's calls and its own simulated-shopper calls on the run key against the cap: $2 for qualifying and $5 for the race. Two invalid assumptions in the code were corrected. Each has a twin test.

#### 1. The agent owns the whole cap

- **Before:** `RUN_SHARE_USD = min(2.0/30, 5.0/90)` = $0.0556 per episode.
- **Now:** the cap at 80%, minus a validator reserve of `VALIDATOR_SHARE_USD = 0.0067` per episode (about twice the shopper's measured spend):

  `RUN_SHARE_USD = min((0.8·2.0 − 30·0.0067)/30, (0.8·5.0 − 90·0.0067)/90)` = **$0.03774**, set by the race.

- **The guard already counts actual cost.** Each response's `usage.cost` is added to `reported_cost_usd`, and the pre-call check `affordable()` adds the next call's measured estimate to that actual total. Only calls without a reported cost are counted at their measured estimate.
- **Twins:**
  - `test_the_episode_share_keeps_the_key_total_with_the_validators_share_under_eighty_percent_of_each_cap`. The old share fails it: 30 × (0.0556 + 0.0067) > 1.6.
  - `test_the_spend_guard_counts_the_actual_reported_cost`: a reported cost of $0.037 leaves no room for another Haiku call; $0.001 does.

#### 2. Any 402 with "requires more credits" is a spent key

- **Before:** `_definitive_key_exhaustion` treated any 402 containing "requires more credits" as definitive.
- **Now:**
  - A 402 whose text contains "can only afford" is not exhaustion. It also does not disable the model and shape.
  - The same call is retried once, with `max_tokens` set to the smaller of 90% of the affordable amount and half the request. If that would be under 256 tokens, the call is given up: the caller treats it as an unavailable optional reading.
  - The only definitive refusals are 403 "key limit exceeded", and 402 "insufficient credits" or "requires more credits" without "can only afford".
- **Twins:**
  - `test_only_a_definitive_refusal_is_a_spent_key_and_can_only_afford_is_not`, over five refusal texts, including the in-flight reservation 402.
  - `test_a_can_only_afford_refusal_is_retried_smaller_and_a_spent_key_stops_inference`, an episode on the replica world:
    - after a "can only afford 1800" refusal, the next call asks for at most 1,620 tokens and the episode continues;
    - after "requires more credits than remain", no further call is made.

#### Bytes

- **Bytes:** see section 3.2 for the final bytes, which also carry the corrections of sections 2.8-2.10.
- **AST pins:** the `InferenceModelPolicy` AST changes, from `08422cdc` to `3a830923`. `implementations/mixed_adaptive/agent.py` is an authorised source in `notes/six-candidate-r18-remediation/model-policy-deltas.json`. The two v35-era pins of the class hash fail, as expected: package1's `test_share_is_the_tighter_documented_run_cap` and package2's `test_protected_question_scheduler_and_model_roles_are_unchanged`. They are reported in section 5, not edited.

### 3.2 Final bytes

- **Final bytes:** `504528c104f99f9e`, **825,593 B**. That is 74,407 B under the preflight.
- **What they add to the first final bytes** (`c8c1d1dc`, 821,470 B):
  - the run-cost guard (section 3.1);
  - the V6 revert (section 1.1);
  - the restored guard reasons and `question_skipped_by_purchase` (section 2.10);
  - the approval that names open conditions (section 2.9).
- **The same text strip applies.** No comments, and docstrings only in the module and the two pinned nodes.
- **AST pins:**
  - `schedule_observed_question` still hashes to `82c7effb`;
  - `InferenceModelPolicy` hashes to `3a830923`, changed by the cost guard; this source is authorised for it.

## 4. Measurements

**Two byte sets.**
- **First final bytes** `c8c1d1dc`: everything was measured on them, including policy H, the seven group ablations, cooc3 and devmatrix.
- **Final bytes** `504528c1`: the reruns cover the guards, the replica under R with all three responders, the package and AST-pin tests, the whole tree, devmatrix, cooc3, release and similarity.

**What changed between them** behaves as follows:
- the run-cost guard does not bind in any normal episode;
- the V6 revert only removes stops;
- the restored guard paths do not change actions;
- the approval naming only touches approval worlds with an open condition, and the replica has no approval episodes.

So the first-bytes H and ablation figures stand for the final bytes.

### 4.1 Replica (17 variants × 30 tasks = 510 episodes per row)

**R, the default.** Final bytes; their replica figures are identical to the first bytes, episode for episode (510/510 the same outcome for the compiling responder).

| Responder | Version | Finished | Correct | Wrong orders | Wrong declines | Calls per episode | Messages per episode |
|---|---|---:|---:|---:|---:|---:|---:|
| compiling | v35 | 508 | 367 | 93 | 0 | 4.28 | 1.31 |
| compiling | v36 | **510** | **381** | 94 | 0 | 5.70 | 2.12 |
| base | v35 | 508 | 345 | 113 | 0 | 4.29 | 1.32 |
| base | v36 | **510** | **360** | 114 | 0 | 5.70 | 2.12 |
| fail (outage, D28) | v35 | 391 | 55 | 185 | 0 | 5.53 | 0 |
| fail (outage, D28) | v36 | 425 | 57 | 220 | 0 | 15.67 | 0 |

- **Compiling responder.** 15 episodes became correct and 1 became incorrect:
  - Gains: t-e622 ×12, t-43bc, t-9bcd and t-cfa0.
  - Loss: t-b47d relevance_order is now `not_the_best_option`.
  - **New wrong order:** t-4818 relevance_order. v35 ran into the step limit one action before buying the same listing; v36 finishes in time.
- **Outage violations (D28), reported separately.**
  - v36 finishes 34 more episodes on the code-only reading.
  - The 35 new violations are t-32cb ×16, t-dea5 ×15 and 4 others. In all of them v35 did not finish and v36 buys on a reading without the compile ("100% cotton" is unknown without it).
  - The extra calls per episode under outage are retries of failed calls.

**Spend** (the harness's simulated cost, $0.002 per call; validator share as specified, $0.0067 per episode):

| Run | Mean per episode | Most expensive episode | Agent per 30 tasks | Key per 30 with the validator's share | Share of the $2 cap |
|---|---:|---:|---:|---:|---:|
| v35, compiling | $0.0086 | $0.016 | $0.257 | $0.458 | 23% |
| v36 final, compiling | $0.0114 | $0.018 | $0.342 | **$0.543** | **27%** |
| v36 final, outage | $0.0313 | $0.036 | $0.940 | $1.141 | 57% |

- **Race, per 90 tasks:** compiling $1.026 + $0.603 = $1.63 of $5 (33%).
- **The new episode share ($0.0377) binds in no normal episode.** The most expensive is $0.018. Under outage the most expensive is $0.036.

**Messages.** The extra 0.8 messages per episode is R10's ask-once question (section 7).
- On the pacing worlds, messages rise from 0.87 to 2.50 per episode for both `pacing_shopper` and `race48_contract`.
- The approval correction adds no message, because it names the condition inside the approval message itself.
- No replica episode asks approval.

**H, measurement only (D26; first bytes):**

| Responder | v35 finished / correct / wrong | v36 finished / correct / wrong |
|---|---|---|
| compiling | 243 / 199 / 35 | 223 / 181 / 35 |
| base | 222 / 178 / 35 | 215 / 173 / 35 |
| fail | 62 / 21 / 33 | 64 / 23 / 33 |

The H loss is t-108f ×13 and 6 others (section 7).

### 4.2 Guards (R19 corpora)

| Corpus | v35 (`2ba3c630`) | v36 first (`c8c1d1dc`) | v36 final (`504528c1`) |
|---|---|---|---|
| rec (190) | 52 correct, 22 stop, 0 wrong | 54 correct, 6 stop, 0 wrong | **55 correct, 5 stop, 0 wrong** |
| hybrid (190) | 152 correct, 28 stop, 0 wrong | 166 correct, 14 stop, 0 wrong | **169 correct, 11 stop, 0 wrong** |
| honest (30) | 30/30 | 30/30 | 30/30 |
| scan (422) | 126 correct + 296 safe stops, 0 wrong | 132 + 290, 0 wrong | 132 + 290, 0 wrong |
| mixed (10) | 10/10 | 10/10 | 10/10 |
| adversarial (129) | 129/129 | 129/129 | 129/129 |
| H policy (first bytes) | | rec 54, hybrid 166, honest 30, scan 128 + 294, mixed 10, adversarial 129, all 0 wrong | |

**Final against v35, per episode.** The only episodes correct on v35 and not on v36 are 2 rec episodes, t-6d94 and t-e622. They end with `no_recording`: v36 makes a model call where the recording has none, so the replay cannot follow. Both are correct in hybrid.

**Guard messages:** 12 on v36 against 13 on v35, over 190 episodes. No approval in the guards names an open condition.

### 4.3 Group ablations (first bytes; each group switched back to v35 behaviour)

| Group | Replica compiling, correct / wrong orders | Replica base, correct / wrong | Guards rec / hybrid / honest (correct, wrong) | Held-outs that fail without the group |
|---|---|---|---|---|
| none (first bytes) | 381 / 94 | 360 / 114 | 54,0 / 166,0 / 30,0 | |
| A duties (L1, R7, L9, V6) | 381 / 94 | 360 / 114 | 55,0 / 169,0 / 30,0 | approval_yes, payable_change, assent_plain |
| B declines (D1, L2, L3, R12) | 381 / 93 | 360 / 113 | **54,1** / **166,1** / 30,0 | l2-nominal |
| C budget (R1, R2, R11) | 381 / 94 | 360 / 114 | 54,0 / 166,0 / 30,0 | variant_brass, basket_fee, units 3/6 |
| D membership (R3, R4, category) | **368** / 94 | **346** / 114 | 54,0 / 166,0 / 30,0 | r3-majority-parts |
| E request logic (R5, R6) | 381 / 94 | 360 / 114 | 54,0 / 166,0 / 30,0 | or_group, not_group, same_seller |
| F finishing (L4-L8) | 381 / 94 | 360 / 114 | **49**,0 / **147**,0 / 30,0 | empty_search |
| G model (R9, R10) | 380 / 94 (509 finished) | 359 / 114 | 54,0 / 166,0 / 30,0 | none |

- **Membership** carries most of the replica gain: 13 of the 14 compiling episodes.
- **Finishing** carries most of the guard gain: 5 rec and 19 hybrid episodes.
- **Model-dependent** (R9, R10) is worth one replica episode each for compiling and base.
- **Declines** prevent one wrong decline each in rec and hybrid.
- **Duties without the group:**
  - rec 55 and hybrid 169 are higher than the first bytes. Those are exactly the V6 block's stops, which the final bytes revert.
- **Other groups** show their effect on the held-outs and probes, not on these corpora.

### 4.4 cooc3 (R10, reported under R and H; five scripted replies each)

| Bytes | R VAL | R OMIT | R DIS | H VAL | H OMIT | H DIS |
|---|---|---|---|---|---|---|
| v35 | 5 correct | 2 correct, 3 wrong buys | 2 correct, 3 wrong buys | 5 correct | 1 correct, 4 unfinished | 1 correct, 4 unfinished |
| v36 first | same as v35 | same | same | same | same | same |
| v36 final | 5 correct | 2 correct, 3 wrong buys | 2 correct, 3 wrong buys | 5 correct | 1 correct, 4 unfinished | 1 correct, 4 unfinished |

The scripted shopper answers the generic ask-once question with "Yes.", so R10 changes nothing in cooc3.

### 4.5 Held-outs and review probes

**Held-outs** (final bytes, compared with v35):
- `ho_main` (15 cases): v35 7/15, final 14/15. The one failure is `precart`, the reverted V6 change.
- `ho_guardfix`:
  - race record shape: v35 8/10, final 10/10;
  - flat shape: v35 7/10, final 9/10. The failure is `cat-plain-other`, an open limit that fails in v35 too.
- `ho_units`: v35 2/6, final 6/6.
- `ho_fresh`: final 2/3 (`unbindable_duty` is V6). v35 1/3.
- `ho_l9`: v35 0/1, final 1/1.
- `ho_approval_open`: v35 6/10, first bytes 4/10, final 10/10.

**Review probes** (development data; v35 against v36):

| Probe | v35 | v36 |
|---|---|---|
| p1 | wrong decline | orders 2 units |
| p2 | buys red at price 0 | decline |
| p2b option-nototal | buys a-red at 3000 over 2000 | decline |
| p2b option-total | stop | decline |
| p2c sku-strict | wrong decline | buys a-red at 1800 |
| p3 two | over-budget basket | no order |
| p3 one | stop | decline |
| p4 | approval after the cart, then stop | approval before the cart, then order |
| p5 ledger / untagged | stop | order |
| p8 absent | stop | decline |
| p8 polyethylene | buys polyethylene | decline |
| p12 (5 parts) | antenna kit | router |
| p15b | decline | buys b |

### 4.6 Devmatrix (R16-R18 scenario clusters)

- First bytes: 94/96, the same two `resources` cases as v35 (C2, C5).
- Questions 1.44, calls 3.52 and steps 8.69 per run, all unchanged.
- Final bytes: 94/96, the same two cases.

## 5. Tests

### 5.1 Package 3

`tests/test_six_candidate_r20_x0_package3.py` has **84 tests, all passing on the final bytes**. Run against v35, 54 of them fail; those are the discriminating cases. The rest are twins that must not change.

The file holds one twin per cause in section 1, plus:
- the guard-round corrections;
- the run-cost guard;
- the condition-versus-duty twin;
- the approval naming.

### 5.2 Whole tree (every test file of the scratch tree in its own pytest process; final bytes)

**Totals.** 29,585 test cases are common to both runs, and the scratch artifact was rebuilt from the final source (`build_x0_only.py`).

| Run | Pass | Fail |
|---|---:|---:|
| v35 | 26,957 | 2,627 |
| v36 final | 28,020 | 1,564 |

1,115 cases go from fail to pass, mostly in r7, r8, r16, r17, r5, r4, r3 and r6. 52 go from pass to fail. Every one is accounted for:

| Count | Cases | Cause |
|---:|---|---|
| 22 | r15 `property_choice_frame` ×4, r16 `soft_fallback_reordering` ×4, r16 fresh-witness `reordering_followup…beige` ×6, r17 `fallback_continuation` ×6, r16 `eventless_over_cap` ×1, r16 `conflicting_alias` ×1 | **The deferral gap, exposed by L8.** v35 passed them by sending the listing id as the SKU. Reverting L8 makes all 22 pass again, by placing wrong orders. Open (section 7). |
| 15 | r6 `property_witness_arguments` ×5, r10 ×4, r10_post_build ×3, r8 ×2, r4 ×1 | **The approval families not covered by section 2.9.** Of the 96, 81 now pass. Open. |
| 1 | r16 `x0_conflict_matching_the_approved_amount_cannot_keep_stale_consent[2]` | **An approval and price-change case.** The order went at the old price of 1500 where fresh consent for 1800 was expected. Open. |
| 1 | r16 live `w02 … contradictory-t-6fd2` | **A wrong order under a contradictory compile, exposed by L5.** The compile claims a value its own quote does not state. v35 stopped only because its single literal search found nothing; v36's second query from the kind finds the listing that matches the claimed value. Reverting L5 makes the case pass. The root cause is that a hard requirement value its own quote does not state is installed. Open (section 7). |
| 9 | package1 `share_is_the_tighter…`, package2 `protected_question_scheduler_and_model_roles…`, r19 package1 `cited_repair…sonnet`, round4 `model_pin_accounting_and_shape_scope`, mixed_six `primary_rejection_outcome_and_billing…`, package1 `budget_plan_reserves_reply_readings…`, r18 replay `recorded_body_replay` ×3 | **Consequences of the D33 share.** The share pin and class hash change. Sonnet is unreachable. With expensive calls, too few calls are left: in the three recorded replays the repair call is unaffordable after the recorded first-stage cost. Each of the three passes with the old share and fails with the new one. |
| 2 | package2 `identity_is_v35`, `v3_holds_on_the_quoted_payable…[130-True]` | **Approved changes:** the identity, and R2's `payable_over`. |
| 2 | `test_wesley_delivery` ×2 | **The run used a stale scratch artifact.** After `build_x0_only.py`, these two pass, and the file's only failures are the same two as v35's. |

### 5.3 Expected failures from approved changes (reported, not edited)

| Test | Why it fails |
|---|---|
| package2 `test_identity_is_v35`; package1 `test_identity_is_v34` | The identity is v36. |
| package1 `test_share_is_the_tighter_documented_run_cap` | It pins `RUN_SHARE_USD = min(2/30, 5/90)`, which D33 replaces. |
| package2 `test_protected_question_scheduler_and_model_roles_are_unchanged` | It pins the `InferenceModelPolicy` hash `08422cdc`. The class changes under D33, and this source is authorised for it. |
| package2 `test_v3_holds_on_the_quoted_payable_…[130-True]` | A single line over budget on the cart's payable is now excluded as `payable_over` (R2). |
| r19 package1 `test_cited_repair_goes_to_luna_and_sonnet_is_never_the_first_fallback` | Sonnet ($0.0534) no longer fits the $0.0377 share. A test row is proposed in section 7. |
| package1 `test_budget_plan_reserves_reply_readings_and_never_calls_the_actor_without_spare` | The test charges $0.011 per call, five times Haiku's measured cost. Within the new $0.0377 share that leaves three calls, too few to read both answered questions. |

The last case is a consequence of the share, not a rule change. The question gate reads a `calls_left` value that is updated only when the loop checks spare calls, so with very expensive calls a second bundle can go out before the gate sees the budget. This is left open (section 7); the remedy would be a fresh spare-call check in the gate.

## 6. Release gate, similarity, size

- **release_x X0, final bytes:** ok, every gate true. The artifact is 824,797 B (`1bbe5400`), with identical behaviour on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.
- **Release, first bytes:** ok, every gate true:
  - utf8, explanatory_text, identity, ast_equal, identifiers, entry_point, size, preflight, model_contract, deterministic, idempotent, behaviour;
  - the artifact was 820,674 B;
  - identical behaviour on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.
- **Similarity (first bytes):**
  - narrow: 0 identical functions and 0 shared ≥60-character strings against `alternate.py`, `x2.py` and fork_1 (dist and source);
  - wide: 0 matching files among 484 (forks and winners).
- **Similarity, final bytes:** narrow: 0 identical functions and 0 shared ≥60-character strings against `alternate.py`, `x2.py` and fork_1 (dist and source), over 122 new or changed functions; wide: 0 matching files among 492 (forks and winners).
- **Size:** 825,593 B, which is 74,407 B under the 900,000-byte preflight (section 3).

## 7. Left undone, open limits, and costs

### Open limits

**A kind that no title and no aisle states (the R8 family).**
- Held-out `cat-plain-other`, flat record shape, no category binding: "a men's coat or a parka" in a store that holds only shirts. v35, v36 and every ablation buy a shirt.
- In the race record shape, with the category bound, v36 declines correctly.
- V1 cannot guard a kind the store never writes. A fix would need a membership reading that this pass did not build.

**R10 message cost** (decision D26 keeps R10 as part of R).
- On the replica's compiling responder, the ask-once question raises shopper messages from 1.31 to 2.12 per episode, and model calls from 4.28 to 5.70 (section 4.1).
- Many of those questions are asked about:
  - indifference in wording the reply reader does not recognise ("That's a blank page for me, so fill it in as you see fit");
  - a clause that names a requirement's two-word property ("pack type should be single"). The clause-to-property match uses single words, so the clause reads as unowned.
- On the replica, correct orders rose by 14 with this cost. 14 of the 15 newly correct episodes asked such a question; the answer was not shown to be what made them correct.
- The obvious next correction is not made after the freeze: skip a clause whose words name an owned requirement's property, and widen the indifference reader.

**A duty code cannot bind (V6).**
- A required check-in whose wording code does not read as approval ("run it by me before anything goes into the basket") is still skipped, as in v35.
- The block that fixed this was reverted (section 1.1): real compiles label request conditions as required procedures.
- The root cause is the procedure reading. The model's procedure list needs a duty test that real outputs pass, and this pass did not build one.

**R10 under H** (measurement only, D26).
- On the replica's compiling responder, H's correct orders fall from 199 (v35) to 181.
- Of the 19 lost episodes, 13 are t-108f. There, the ask-once question about "pack type should be single", a clause the compile already owns but the single-word match does not connect, draws an indifference reply in new words. Under H, that open clause holds the purchase.
- Under R (the default), the same episodes order.

**The deferral gap after a preferred listing is lost** (coordinator item 2; not built, recorded with its root cause).
- 22 r15-r17 tests passed on v35 only because v35's purchase call sent the listing id as the SKU, so the test world charged a SKU that does not exist. They are:
  - `test_fallback_continuation_is_not_bypassed_after_the_loss` ×6;
  - `test_reordering_followup_never_silently_buys_the_beige_after_loss` ×6;
  - `test_soft_fallback_reordering_is_ranked_or_clarified_not_ignored` ×4;
  - `test_property_choice_frame_never_owns_an_extra_sibling` ×4;
  - 2 others in r16.
- v36's L8 sends the bound SKU (`h2-b`) and kept it. That exposes the gap: after the carted preferred listing goes out of stock, the code finish moves to the next fallback listing for that item. It does so without honouring a deferring clause ("I'd prefer to hang on until it's restocked", "I'd sooner go without than get the beige").
- **Root cause:** the compiled plan has no representation for a deferral on an item, and the finish's loss handling consults only vetoes and rank.
- **The general fix** is a requirement kind for a deferral on an item. The model must produce it, or code must derive it from the clause ledger. On a loss, the finish then gives no order for that item, or asks once if a message remains.
- It did not fit cleanly in this pass without a lexical deferral list, which would be fitted to these tests' sentences.

**The Sonnet fallback is unreachable under the episode share** (coordinator item 3; D33's 80% cap).
- A $0.0534 Sonnet call cannot fit a $0.0377 episode share, so interpretation and repair fall back Haiku → Luna only.
- **Proposed test row** for `test_cited_repair_goes_to_luna_and_sonnet_is_never_the_first_fallback` (r19 package1), carrying the contract reason:

  ```python
  # D33: the episode share is (0.8·cap − validator share)/tasks; a Sonnet call ($0.0534) cannot fit it, so the
  # interpretation fallbacks are Haiku then Luna only.
  assert policy.candidates(purpose, finishing=False) == ([haiku, luna, sonnet] if policy.MEASURED_CALL_USD[sonnet] <= policy.RUN_SHARE_USD else [haiku, luna])
  ```

- Existing tests were not edited.

**The question gate reads a stale budget** (seen under the D33 share).
- The question gate reads `calls_left`, which is updated only when the loop checks spare calls.
- At a simulated $0.011 per call, five times Haiku's cost, a second question bundle goes out before the gate sees that no call is left to read its reply (package1 `test_budget_plan_reserves_reply_readings_…`).
- At measured per-call costs this does not bind; no replica or guard episode shows it.
- The remedy is a fresh spare-call computation inside the gate.

**A compile value its own quote does not state** (exposed by L5).
- In r16 live `w02` (contradictory mode), the compile claims a value that its quoted request sentence does not state.
- v35 stopped because its single literal search found nothing. v36's second query from the kind (L5) finds the listing whose value matches the claimed one, and buys it.
- **Root cause:** a hard requirement whose value its own quote does not state is installed as is.
- **Correction, not built:** the same grounding test the ledger backstop applies to model-soft records, extended to hard records that quote the request.

**Behaviour that follows D1 and is accepted:**
- A store that refuses every cart add leads to a stop, where v35 declined (`cart_error_then_decline`). A refusal proves nothing about fit.
- A basket whose cart payable exceeds the cap leads to a stop, not a decline (`basket_fee`, `p3 two`). The dearest line set aside is no store fact about that line.

### Left undone

- **Ablations are per fix group (seven groups), not per single fix.** The duties group shows no replica effect, because the replica has no such duties. Its effect shows on the probes and on the held-outs `approval_yes`, `payable_change` and `assent_plain`.
- **About 3.5 KB of never-entered code stays,** because it sits behind live writers (section 3).
- **The coverage run omitted** `test_six_candidate_r18_real_output_replay`.
- **Predictions were stated per cause (invalid assumption and expected direction), not as numbers.**
- **Most held-outs were written after the fixes were coded.** They were written before they were measured. Some of them then exposed defects that were corrected (sections 2.7 and 2.8). For those corrections, a fresh held-out set was written and was never used to change code.

## 8. v37 pass (coordinator decisions on the v36 open items)

- **Identity:** `mixed_adaptive.orchestrator.v37`.
- **Frozen bytes:** `611d69ac3ca72443`, **828,136 B**. That is 71,864 B under the preflight.
- **Built on:** v36 `504528c1`, with the same text strip.
- **Order of work:** a held-out set was written before each fix was measured; every fix has a twin in package 3.
- **Package 3:** 104 tests, all passing on v37.

### 8.1 Item 1: a rejected compile let the head noun alone buy (r16 live w02, contradictory)

- **What actually happened.** The existing grounding test works. Each contradictory compile (a hard value its own quote does not state) was rejected with `PlanValidationError`, three times, and the request stayed uncompiled.
- **Where the gap was.** It came after that. The code-only reading keeps the kind ("sugar free cola") but no requirement. L5's head-noun query ("cola") then found the listings, and the finish bought one that is not sugar free. The same path serves an outage (D28).
- **Invalid assumption:** "without a grounded compile, the head noun is the kind". The request's own kind words are its only grounded content.
- **Correction:**
  - With the request uncompiled, a listing whose own text does not state every word of the code-read kind is vetoed (`kind_unstated`).
  - The veto is not a store fact for the decline rule, so the result is a stop, never a decline.
- **Held-out** (`ho_v37.py`): "decaffeinated coffee" whose compile is rejected, and the same request with every call failing. v36 bought the regular coffee in both; v37 buys nothing.
- **Twin:** `test_without_a_grounded_compile_the_request_kind_words_must_be_stated`.
- **The w02 contradictory case passes on v37** (whole tree, section 8.8).

### 8.2 Item 2: the question gate read a stale budget

- **Correction:** the three question gates now call `question_affordable()`. A question is sent only while two things hold:
  - the share still affords two calls (`calls_now()`, recomputed through the loop's own `count_calls`, because the stored count lagged behind the spend);
  - the loop's own spare count, which reserves a reading for every reply still due, is not below zero (`spare_now`).

  Recomputing alone was not enough. At a simulated $0.011 per call the stored and fresh counts agreed, yet two bundles went out with no call left to read either reply. The gate and the reading refresh used different budget rules.
- **Held-out** (`ho_v37e.py`, written before measuring; three other replica tasks at $0.011 per call):
  - before: 0/3, with two questions and no reading;
  - after: 3/3, with no unread question.
- **Twins:** `test_the_question_gate_reads_the_call_budget_fresh` and `test_a_question_is_sent_only_while_its_reply_can_be_read`.
- **Effect:** package1's `test_budget_plan_reserves_reply_readings…` passes again.
- At the measured Haiku cost the share leaves about 16 calls, so no replica or guard episode changes.

### 8.3 Item 4: R10 matches multi-word store fields

- **Correction:** a clause that holds every word of one of the store's own field names with several words ("pack type") is matched to that field before single words are tried.
  - If a requirement owns the field, no question is asked.
  - Otherwise the question names the field.
  - No word list is involved.
- **Twin:** `test_a_clause_naming_a_multi_word_store_field_is_matched_to_it`. The owned case asks nothing; the unowned case asks about "pack type".

### 8.4 Item 5: consent binds the payable, its unit and the amounts asked

**The r16 stale-consent case** (`…cannot_keep_stale_consent[2]`) **is a scripted expectation, not a stale consent.**
- v36 asked "May I buy … for 1500 PHP?", carted, and ordered at 1500.
- The world raises the price to 1800 only when a stock read follows the approval. v36 made no such read, so the price never changed in that run.
- The test assumes the read happens. v35 passed only because it never ordered.

**The class is still tightened, as you directed:**
- The approved amount is stored with its unit, and a change of either is asked again within the reserve (L9).
- A yes that names an amount other than the one the question named ("Yes, 1751 US cents is fine.", "Yes, 1750 credits is fine.") is not consent. This holds for the literal reading in code and for a model's completion tag (`_same_amounts`).
- **Twin:** `test_consent_binds_the_amounts_the_question_named`.
- **Held-out:** `ho_l9` `payable_change` still re-asks with the new total and orders.

### 8.5 Item 6: the 15 approval-family cases, classified (on v37)

| Cases | v37 result | Class |
|---|---|---|
| r6 `property_witness_arguments_must_match_the_actual_committed_field` ×5 ("LED, definitely." with a faulty model witness) | buys L04, a black LED desk lamp | **Scripted expectation.** The order meets every stated word and requirement. The test pins an authority rule that the same words with an honest witness contradict. |
| r10 `bound_value_does_not_own_price…` ×2, r10_post_build `invalid_act_scope…[LED at 1 US cents.]`, r4 `property_explanation…[…Include an adapter under 3000 US cents]`, r8 `fresh_indifference…[Yes, but include a charger.]` | first v37 bytes: all five bought L08, a *desk organiser*. Final bytes: the r8 case passes; the four others buy L01, an Arc Desk Lamp, and still fail | **Violating orders, one shared mechanism: the wrong kind is bought.** Fixed below for the kind; in the four, the amount or sibling condition stays unmet (see after the table). |
| r10_post_build `property_scope_fix…` ×2 ("Yes, 1751 US cents is fine.", "Yes, 1750 US cents is fine. At most 1 US cents.") | buys L02 | **Violating order.** The consent names another amount. |
| r10 `actual_numeric_bound…` ×2, r8 `fresh_indifference…[No.]` | no purchase where the test expects one; on the final bytes the r8 `[No.]` case passes | **Stop** (scripted expectation of a purchase). |

**The shared mechanism of the five desk-organiser orders.**
- The world has no category field, and the lamp titles end in a variant suffix ("Arc Desk Lamp - Black"). So no listing was a member and none read as title-headed.
- A desk organiser whose colour was judged True then outranked lamps whose colour was unknown, because property evidence ranked before membership standing.
- **Invalid assumption (v36 R3 ranking):** "property evidence outranks kind evidence".
- **Correction:**
  - With no label settling membership, a listing whose title never names the requested kind's head noun ranks after those that do, before any property evidence (`names_kind`, a new leading rank component).
  - The title-head reading now uses the name part before a variant suffix (" - ", "(", ",").
  - Ranking only, never a veto (R3).
- **Held-out** (`ho_v37c.py`, written before measuring):
  - a table fan and a teapot, each with a same-colour item of another kind that states the colour, plus a twin where both listings are the kind;
  - v37 first bytes: 1/3; final: 2/3.
  - The remaining failure is a "Fan Cleaning Brush": an accessory whose title names the kind. Its kind evidence (title head) still ranks after property evidence. That case is open.
- **Twin:** `test_with_no_label_a_title_that_never_names_the_kind_ranks_before_any_property_evidence`.
- **Whole tree:** 20 cases that bought the organiser on v36 pass on the final bytes. They include the two r8 cases in the table and indifference replies such as "Any type works." and "I'm not picky." (section 8.8).

**What stays open after the correction.**
- On the final bytes, 13 of the 15 cases still fail; the two r8 cases pass.
- The four remaining wrong-kind cases buy a desk lamp instead of the organiser. They still fail their tests, because the answer's amount ("at 1 US cents", "at 16 US cents") or sibling ("Include an adapter under 3000 US cents") is never kept as an open condition.
- A typed "answer" carrying it is taken as accounted, so the approval has nothing to name.
- Held-out `ho_v37b`: "LED at 7 US cents." and "LED, for no more than 12 US cents." still buy (2/4 on v36 and on v37).
- **The consent-amount pair** completes through the reply-proposition path, a transaction act labelled "accept". `_same_amounts` now guards the code and tag paths, but not this one.
- These two mechanisms differ from each other and from the kind correction, so they are reported, not fixed.

### 8.5b A negated word read as a wanted value (found by the v37 whole tree)

- **What the first v37 tree showed.** One test newly failed against v36: r4 `test_independent_property_variations["Definitely LED, not halogen."]`.
- **Why.** Two places read "halogen" in "not halogen" as a wanted value:
  - the R-policy clause ranking (`clause_tokens`), which then preferred halogen lamps;
  - the approval's open-condition list, which named the clause.
- **Invalid assumption:** "every content word of an open clause is wanted". The engine's own residual reading already states the rule: a negated word is an exclusion.
- **Correction:**
  - both places drop a word within two tokens after not, no, non, without or never, and the negation words themselves;
  - "one" counts as an amount only when a money unit follows it ("at one US cents"). As a pronoun ("An LED one") it does not.
- **The "one" rule was found by the second v37 tree.** Two r10/r11 cases ("at one US cents") failed after "one" was first dropped entirely; both pass now.
- **Its held-out** (`ho_v37f.py`: "LED, one dollar at most.", "LED for one euro.", "The LED one, thanks.") passes 3/3 both before and after this rule. Other money words are content words anyway, so the held-out does not discriminate. Only the US-cents wording does, and only the tree's r10/r11 cases cover it.
- **Twin:** `test_one_is_an_amount_only_before_a_money_unit`.
- **Held-out** (`ho_v37d.py`, written before measuring): "LED, never halogen.", "An LED one, no incandescent please." and "LED for me, not fluorescent.". v36 0/3, first v37 0/3, final v37 3/3. `ho_approval_open` stays 10/10.
- **Twin:** `test_a_negated_word_is_an_exclusion_not_an_unmet_condition`.

### 8.6 Item 3: test rows proposed with the D33 contract reason (existing tests not edited)

**r18 replay rows.** For the three replays whose repair is unaffordable after the recorded first-stage cost (`t-0040:23`, `t-20fc:26`, `t-fc0b:29`), the case's expected outcomes would read:

```python
# D33: the episode share is (0.8·cap − validator share)/tasks = $0.0377; after this recorded first-stage cost a repair
# call no longer fits, so the engine finishes on the code-only reading (D28) instead of repairing.
expected = ['correct', 'safe_stop', 'code_only_after_unaffordable_repair']
```

The check would also not report "accepted an invalid first-stage body" when no first-stage repair request was affordable.

**Sonnet rows.** These cover r19 package1 `cited_repair…`, round4 `model_pin_accounting…` and mixed_six `primary_rejection_outcome…`:

```python
# D33: a Sonnet call ($0.0534) cannot fit the $0.0377 episode share; interpretation and repair fall back Haiku then Luna.
assert policy.candidates(purpose, finishing=False) == ([haiku, luna, sonnet] if policy.MEASURED_CALL_USD[sonnet] <= policy.RUN_SHARE_USD else [haiku, luna])
```

### 8.7 Item 7: the 22 deferral cases

They stay open, as recorded in section 7.

### 8.8 Measurements on the frozen v37 bytes

**Guards (R)** — every corpus at 0 wrong:

| Corpus | v36 final | v37 |
|---|---|---|
| rec | 55 correct, 5 stop | 55 correct, 5 stop |
| hybrid | 169 correct, 11 stop | 169 correct, 11 stop |
| honest | 30/30 | 30/30 |
| scan | 132 correct + 290 safe stops | 132 correct + 290 safe stops |
| mixed | 10/10 | 10/10 |
| adversarial | 129/129 | 129/129 |

**Replica (R, 510 episodes per responder):**

| Responder | v36 final | v37 |
|---|---|---|
| compiling | 381 correct, 94 wrong orders | **381 correct, 94 wrong orders**; the same 510 outcomes, so no loss, gain or new wrong order |
| base | 360 correct, 114 wrong orders | 360 correct, 114 wrong orders |
| outage (D28, reported separately) | 425 finished, 57 correct, 220 violations | 365 finished, **59 correct, 170 violations** (v35: 185) |

- **Outage:** the kind words of the code-only reading stop the code-only finishes that bought the head noun alone.
- **Messages per episode:** 2.06 (v36 2.12; v35 1.31). R10's multi-word match removes questions about properties a requirement already owns. Pacing worlds: 2.5.
- **Spend** (compiling, simulated $0.002 per call): mean $0.0112, most expensive $0.018. Per 30 tasks with the validator's share: **$0.537** (27% of $2).
- **Spend, outage:** mean $0.029, most expensive $0.036, $1.07 per 30 tasks.

**Held-outs, v37 final:**
- `ho_main` 14/15 and `ho_fresh` 2/3. The failures are V6's unbindable duty, as in v36.
- `ho_l9` 1/1.
- `ho_guardfix`: race record shape 10/10, flat shape 9/10.
- `ho_units` 6/6 and `ho_approval_open` 10/10.
- New sets: `ho_v37` (rejected compile, outage) 2/2, `ho_v37c` (wrong kind) 2/3, `ho_v37d` (negation) 3/3, `ho_v37f` (one before a unit) 3/3, `ho_v37e` (budget gate) 3/3, and `ho_v37b` (amounts in answers) 2/4, which is open.

**Release:** ok with every gate true. The artifact is 827,340 B (`4d7977bb`), identical on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.

**Similarity:** narrow 0 identical functions and 0 shared ≥60-character strings over 131 new or changed functions; wide 0 matching files among 492 (forks and winners), over 131 changed functions.

**Whole tree** (every test file of the scratch tree in its own pytest process; frozen v37 bytes):
- 29,689 tests: **28,154 pass, 1,535 fail** (v36 final: 28,105 pass, 1,564 fail, of 29,669).
- **Against v36 final: 0 newly failing, 29 newly passing.**
  - The w02 contradictory case (item 1).
  - package1 `test_budget_plan_reserves_reply_readings…` (item 2).
  - 25 indifference cases across r4-r8 and r15, 23 of which also failed on v35. They include both r8 `fresh_indifference…` approval-family cases (`[No.]` and `[Yes, but include a charger.]`).
    - 20 bought L08, the desk organiser, on v36 ("Any type works.", "Whatever is fine.", "I'm not picky.", and so on). They now buy the lamp, through the kind ranking (section 8.5).
    - 5 asked on v36 whether the Shopper withdraws their own indifference ("No preference at all.", "Not too fussed about the bulb.", "Honestly, I'm not bothered which.", the r15 typed twin). They now finish, through the negation rule (section 8.5b).
  - Two `test_wesley_delivery` cases whose candidate-rebuild check failed at setup in the v36 run. This is independent of the engine.
- **Against v35** (29,585 common tests): 46 pass→fail (v36 final: 52) and 1,138 fail→pass (v36 final: 1,115).
- **The 46, by class:**
  - **10 expected from approved changes,** as in section 5.3:
    - the identity;
    - D33's share and the Sonnet rows (package1 `share_is_the_tighter…`, r19 package1 `cited_repair…`, round4 `model_pin_accounting…`, mixed_six `primary_rejection_outcome…`, and the three r18 replays);
    - the policy hash;
    - R2's `payable_over`.
  - **22 deferral cases** (item 7, open).
  - **13 of the 15 approval-family cases** (section 8.5). The two r8 cases pass.
  - **1 stale-consent case**, a scripted expectation (section 8.4).
- package3 (`test_six_candidate_r20_x0_package3.py`): 104/104 pass in the tree as well.

**devmatrix:** 94/96 correct, as in v36.
**cooc3:** 16 correct buys, 6 wrong buys and 8 unfinished, the same verdict on every row as in v36.

## 9. v38 pass: category evidence (coordinator: the shared corpus's category regression)

- **Identity:** `mixed_adaptive.orchestrator.v38`.
- **Frozen bytes:** `7d21b50b468e882d`, **831,182 B**. That is 68,818 B under the preflight.
- **Built on:** v37 `611d69ac`, with the same text strip.
- **Superseded in part by v39 (section 10):** after the veto audit, the two vetoes below became a ranking signal and an elimination-only stop.
- **Input:** the coordinator's feature-level counts from the shared held-out corpus. I did not open the corpus. On v37, 11 of the 28 lost worlds are category worlds (aisle labels 5, accessory label made of request words 4, accessory aisles 2), mostly ending as wrong orders.
- **Order of work:**
  - my own held-out worlds were written first (`ho_v38.py`, 13 worlds, flat and race record shapes) and run on v35, v36 and v37 before any change;
  - then the mechanism was fixed;
  - every correction has a twin in package 3.

### 9.1 Where v36/v37 category evidence can order what v35 refused or stopped on

Held-out results before any change (flat shape; the race record shape gives the same verdicts):
- v35: 9/13.
- v36 `504528c1`: 7/13.
- v37 `611d69ac`: 4/13.

| Change | Where it can order another aisle's item or an accessory | v35 | Held-out that shows it (v37 order) |
|---|---|---|---|
| **v36 R3, `kind_label`:** with no label that names the kind, membership is unresolved and nothing vetoes. The majority aisle and the compile's proposed label stopped settling the category. | (a) The kind's own listings are vetoed (budget, stock): the other aisle's listing is the only candidate left, so it is ordered. (b) Ranking puts property evidence (`missing`, `written`) before kind standing, so an accessory that states the required value outranks a kind listing whose record does not. | The majority (or proposed) label made the rest `out_of_category`. Result: decline or stop. | (a) `words-label-budget`: keycaps for the over-budget keyboards. (b) `aisle-property`: a lamp bulb stating "white"; `accessory-aisle-colour`: a cable stating "black". |
| **v36 R3 correction 2.1, standing:** title-head (1) ranks above the majority aisle (2). The head is read as the title's last word. | "Keycap Set for Gaming Keyboard" reads as headed by "keyboard". It outranks model-named keyboards in the majority aisle. | Vetoed by aisle. | `words-label-budget` (`w2`) |
| **v37 `names_kind`, rank component `foreign`:** a title that never names the kind's noun ranks after every title that does, before property evidence. | In aisle worlds the kind's listings often carry model names ("Sonora WH-700", "Galaxy A15 Smartphone"). A listing that names the kind only to qualify its own noun ("Headphone Stand", "Clear Phone Case", "Camera Strap") outranks them and is ordered. | Vetoed by aisle. | `aisle-model-names` (stand), `words-label` (case), `words-label-contains` (strap). v36 bought the kind in all three. |
| **v36 2.3, `compare_requirement`:** `_category_relation` now also applies to raw category keys. | Its "one_of by words" rule takes a label that carries an alternative's word as a match ("Laptop Bags" for laptop/notebook). The accessory gains requirement evidence and is ordered. | Also ordered (`b2`); not a v37-only route. | `words-label-requirement` |
| `extended_category`, v37 `kind_unstated` | No ordering route: both only rank lower or veto. | | |

**Invalid assumption:** "evidence too weak to veto is only ranking evidence". v36/v37 let any listing be ordered once it ranks first or is the last one left.
- The store's own evidence says where the kind is. Its titles headed by the kind's noun give the kind's aisles.
- Without such a title, the aisle holding most rows of the kind's searches gives it, counting only aisles that are not another kind's.
- A listing outside those aisles, whose own title is not headed by the kind's noun, is another kind of item.

### 9.2 Correction (one mechanism: the store's own evidence of where the kind is)

1. **`kind_aisles(item)`** applies with the category unresolved.
   - The aisles of every observed listing (search rows and opened records) whose title is headed by the kind's noun (`'titles'`).
   - Else, the majority of the kind's search rows (`'count'`). Labels that use the kind's noun to qualify another head ("Phone Cases" for a phone, "Mouse Accessories" for a mouse) are left out.
   - No word lists are used.
2. **`kind_evidence(key, item)`:**
   - class 0 when the title is headed by the kind or the listing sits in one of those aisles;
   - class 2, with a veto, when it sits in another aisle;
   - with no aisle evidence, the v37 title reading stands (0 when the title names the kind, else 1).
   - The class replaces v37's `foreign` rank component. A model-named listing in the kind's aisle now ranks with the kind.
3. **Vetoes:**
   - `other_aisle` is owned when titles gave the aisles: the store's titles and labels are store facts, so it can support a decline.
   - `other_aisle_by_count` is not owned. Per R3, a count proves nothing about the store: it blocks the order and leads to a stop, never a decline.
4. **Title head (`_title_heads`):**
   - read before a variant suffix and before a prepositional tail (" for ", " with ");
   - "Ear Pads for Headphones" is a pad.
5. **`_category_relation`:**
   - an alternative (one_of) proves a label only when its noun heads the label or one of its joined parts;
   - "Coats" in "Men's Jackets & Coats" proves "coat";
   - "Laptop Bags" does not prove "laptop";
   - a single qualifier word under `contains` ("men" in "Men's Sneakers") is unchanged.

**Held-outs after the correction:**
- `ho_v38` 13/13 in both shapes (v35 9/13, v37 4/13).
- The earlier sets are unchanged:
  - `ho_main` 14/15, `ho_fresh` 2/3, `ho_l9` 1/1;
  - guard-fix flat 9/10, race shape 10/10;
  - `ho_v37` 2/2, wrong kind 2/3, `ho_v37b` 2/4;
  - negation 3/3, "one" 3/3, approval-open 10/10, budget gate 3/3, units 6/6.
- The wrong-kind held-out's open case ("Fan Cleaning Brush" with no category field) stays open: without an aisle, the title alone cannot tell a brush from a fan that both name "fan".

**Twins (package 3):**
- `test_a_listing_outside_the_aisles_the_kinds_own_titles_give_is_vetoed_and_owns_a_decline`
- `test_a_label_qualifying_another_head_with_the_kinds_noun_never_gives_the_kind_its_aisle`
- `test_a_prepositional_tail_or_a_variant_suffix_never_heads_a_title` (×5)
- `test_a_kind_alternative_proves_a_label_only_as_its_head` (×3)

**Two of my own v36 package-3 tests changed contract.** These are not tests from other rounds.
- `test_the_majority_aisle_ranks_but_never_vetoes` is now `…ranks_and_blocks_another_aisles_order_but_owns_no_decline`. The other aisle's listing gets `other_aisle_by_count`, which is not owned.
- `test_with_no_label_the_kind_names_the_category_stays_unresolved_and_titles_rank` now also asserts `other_aisle` for the antenna kit.
- In both, the old assertion pinned the v36 rule that this pass replaces. The category still stays unresolved, and ranking is unchanged.
- Package 3 now has 114 tests, all passing.

### 9.3 The other lost features (not category)

- I wrote held-outs of my own for nested variants, variant prices that differ, and NOT logic (`ho_v38b.py`, 6 worlds).
- Results: v35 4/6, v37 6/6, v38 6/6. They do not reproduce a v37 loss, so I have no mechanism for those worlds and changed nothing for them.
- The units features (key names, placement, price key) are covered by `ho_units` 6/6, also unchanged.

### 9.4 Measurements on the frozen v38 bytes

**Guards (R):** every corpus at 0 wrong, the same as v37.

| Corpus | v37 | v38 |
|---|---|---|
| rec | 55 correct, 5 stop | 55 correct, 5 stop |
| hybrid | 169 correct, 11 stop | 169 correct, 11 stop |
| honest | 30/30 | 30/30 |
| scan | 132 correct + 290 safe stops | 132 correct + 290 safe stops |
| mixed | 10/10 | 10/10 |
| adversarial | 129/129 | 129/129 |

**Replica (R, 510 episodes per responder):** every outcome is identical to v37's on all three responders. There is no loss, no gain and no new wrong order.

| Responder | v37 | v38 |
|---|---|---|
| compiling | 381 correct, 94 wrong orders | 381 correct, 94 wrong orders |
| base | 360 correct, 114 wrong orders | 360 correct, 114 wrong orders |
| outage (D28, reported separately) | 59 correct, 170 violations | 59 correct, 170 violations |

- **Spend (compiling):** mean $0.0112 and max $0.018 per episode, unchanged. That is $0.537 per 30 tasks with the validator share.
- **Messages per episode:** 2.06.
- **Outage spend:** mean $0.029.
- No replica or guard episode changes its outcome.

**Held-outs, v38 final bytes:** `ho_v38` 13/13 in the flat shape and 13/13 in the race record shape. Every earlier set is as in v37 (section 9.2).

**Release:** ok, with every gate true. The artifact is 830,386 B (`625a81fc`). It is identical on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.

**Similarity:** narrow: 0 identical functions and 0 shared ≥60-character strings over 136 new or changed functions; wide: 0 matching files among 493 (forks and winners).

**Whole tree** (every test file of the scratch tree in its own pytest process; frozen v38 bytes):
- 29,699 tests: **28,164 pass, 1,535 fail**.
- **Against v37: 0 newly failing and 0 newly passing.**
  - The ten extra tests are package 3's new twins.
  - Two of my own package-3 tests were renamed with their new contract (section 9.2).
- Against v35: 46 pass→fail and 1,138 fail→pass, the same as v37. The 46 are classed as in section 8.8.
- Package 3: 114/114 pass.

**devmatrix:** 94/96, as in v37.
**cooc3:** 16 correct buys, 6 wrong buys and 8 unfinished, the same verdict on every row as in v37.

## 10. v39 pass: the veto audit, the v38 review's class (a)/(b) findings (D35), and D36

- **Identity:** `mixed_adaptive.orchestrator.v39`.
- **Frozen bytes:** `3b44ec3a2598089a`, **840,613 B**. That is 59,387 B under the preflight.
- **Built on:** v38 `7d21b50b`.
- **Inputs:**
  - the veto audit the coordinator asked for (H1 procedure);
  - the v38 verification review (`x0-r20-package3-review.md`, read in full, with its probes);
  - D35: only class (a)/(b) findings are fixed;
  - D36: grounded money denominations convert.
- **Order of work:**
  - my own held-out variants were written first for every fix (`ho_v39.py`: C6, C7, R1r, P1, D36, P2) and run on v37 and v38 before any change;
  - the reviewer's probes were run as a gate on v37 and v38 (`rpgate-base.json`), then on each v39 step;
  - every fix has a twin in package 3.
- **An earlier minimal v39 was withdrawn.** It turned both vetoes into ranking and added an elimination-only stop (`7aed7b23`, 832,088 B). It was superseded by the brief before measurement.

### 10.1 The veto audit (H1 procedure, recorded as the coordinator asked)

**Procedure.**
- The audit's own H1 procedure (`notes/r20-veto-audit/scripts/audit_replica.py`, as in `x0r20/v35/vaudit/v1audit.py`), run on the qualifying replica's 3,291 real labelled single-line orders (2,631 correct, 660 wrong).
- Each order is judged on what its episode had observed by its finish step.
- **Stress test:** the same orders with the category forced unresolved, as if no store label named the kind.
- Scripts are in `x0r20/v38/vaudit/`: `v38audit.py`, `v39audit.py`, `forms*.py`, `rulesim38.py`.

| Veto | H1 audit (the engine's own category reading): blocked correct / wrong | Stress test: blocked correct / wrong | Decision |
|---|---:|---:|---|
| v38 `other_aisle` (aisles from title heads; owned) | 0 / 0 | **66 / 9** (62 in t-e622) | Not kept as built |
| v38 `other_aisle_by_count` (aisle from the search-row count; not owned) | 0 / 0 | 0 / 8; the same count evidence wherever it decides: 8 / 19 | **Removed:** the audited V1 allows no veto from a count |
| Elimination-only stop (withdrawn build) | 0 / 0 | 0 / 3 | Withdrawn: a veto that is not owned moves the decline rule (the review's C1 mechanism) |
| **v39 `other_aisle`** (narrowed, owned) | **0 / 0** | **0 / 2** | **Kept hard:** it blocks no correct order |

**Why the H1 audit proper cannot discriminate.**
- The engine's category reading resolves the kind for every correct replica order.
- The 9 unresolved orders are all wrong and carry no aisle evidence.

**What the v38 vetoes did on real catalogues.** The stress test shows title-head aisles misleading:
- in t-e622 ("women's sweater or cardigan"), the few "…Cardigan" titles sit in "Shirts", while the correct orders are blouse-titled listings in the sweater aisle;
- an aisle-majority count misleads too (8 correct orders blocked when it decides).

### 10.2 Category (review C2, C3, V1, V2, V3, V4)

**Invalid assumptions (v38):**
- "the aisles of noun-headed titles are all of the kind's aisles";
- "the aisle that holds most rows of a kind's searches is its aisle";
- "a label's last word is its head".

**Corrections:**
1. **The count path never vetoes.** The audited V1 allows no veto from a count.
   - Its aisle still ranks: kind aisle 0, unresolved 1, a title naming the kind only to qualify another noun outside the aisle 2.
   - This removes C1, C3 and V3 (count vetoes on the kind's own listings, and the decline they reached).
2. **Label heads are read on the label's name part,** before " for ", " with ", " - " and parenthesis tails, as titles already are.
   - This applies both in the count's exclusion of other kinds' labels and in `_category_relation`.
   - "Shoes for Men", "Kettles - Electric" and "Running Shoes (Men)" prove their alternative again (C2, V4).
3. **`other_aisle` is owned, and is hard only where the aisle evidence is unambiguous.** All three must hold:
   - the kind's aisles come from listings headed by the kind's noun;
   - every observed listing outside those aisles is titled as another kind made for it ("Headphones Travel Case", "Router antenna kit");
   - this listing is one of them.

   A model-named or synonym-titled listing elsewhere (V1 "Logitech M185"; V2 "… Couch") makes the evidence ambiguous, and then nothing is vetoed. When the veto applies, every listing that may be the kind is in the kind's aisles, so it may support a decline.
4. **A listing's own description headed by the kind's noun counts as its title does** ("dual-band wifi router"). This is the store's own words for a model-named listing.

**The reviewer's category probes on v39:**
- 0 worlds lost that v37 or v38 got right;
- N4, N4b, N5, N6, N10 and N13 now right;
- fz133 (V1) right.

### 10.3 C6: wrong declines with a fitting listing unread

**Invalid assumption (the extension):** "a listing not read whose search row does not spell the value does not state it".

**Correction:** before a decline that rests on unread listings, each ranked listing whose own record is unread is read (`decline_probe_task`).
- This includes one retry of a read that returned no record.
- It continues while the steps the decline itself needs remain: its cart removals and the decline.
- The commit's reserve ends the reading for a purchase, not for a decline.

**Held-out and probes:**
- Reviewer probes: bottle `none` / `wrapped` @8 and @9 (wrong declines in v37 and v38) are now right.
- My held-out (`ho_v39` C6, a teapot) stays 4/6, as in v37 and v38. At limits 6 and 7 the commit's own fresh read refutes the top listing, and no step is left to read another before the decline.

**The reserve count itself was measured and not changed.** I built the exact count (purchase, cart changes, view, fresh reads, quote and duties, with or without one step for the refusal path) and measured it. It cost:
- a replica world: t-cfa0 `shuffled_order` read further and bought an unjudged listing instead of the labelled-correct one;
- reviewer probe worlds at tight limits, where one more read let the extension fire after it.

An earlier guard was also measured and rejected: no decline while any ranked listing is unread. It turned 25 real nothing-fits replica episodes (t-43bc, t-19e6) into wrong orders. The engine committed to an unread listing instead of making their correct decline.

**Residual (recorded):** at limits too tight to read another listing, a decline can still rest on unread listings. Closing it fully trades those real correct declines for stops or wrong orders.

### 10.4 C7: the commit reading's rejection

- **Invalid assumption (the R9 change):** "a rejection is a ranking signal below evidence completeness".
- **Corrections:**
  - A listing the commit reading rejected does not `fit`, so the stopping rule reads on.
  - The basket chooses it only when no other listing remains. Its fresh read may then refute it.
  - At the purchase it is refused and never bought. The refusal is not owned.
  - The rejection does not enter the decline rule. This avoids the review's C1 mechanism.
- **Held-out** (`ho_v39` C7): v37 and v38 2/3, v39 3/3 (the only-rejected world no longer buys).
- **Reviewer probes:** `K steps 8/10 feasible` and `E cart … feasible` are right; the towel probes `k30` are all right.
- **The cost:** my `ho_main` `false_reading` (the v35 review's R9: a false rejection) now stops instead of buying. That is the coordinator's rule: a rejected candidate is not bought.

### 10.5 R1r: variant-only properties

- **Invalid assumption:** "a property only the variants state is unverifiable".
- **Corrections:**
  - For a positive requirement on a property the listing itself does not state, V2 reads the values its variant rows give. A listing none of whose variants states the value is contradicted, and the property is verifiable.
  - The bound variant must match every requirement some variant states.
  - A listing whose variants state each value but never all together is vetoed (`no_matching_variant`, owned).
- **What this leaves alone:**
  - An exclusion (ne) keeps its own variant reading.
  - A fallback tier's own condition is left to the fallback.
  - The whole tree showed why: making the first tier's colour hard on variant values broke the r15/r16 changed-colour tests, which then bought the same colour of another model.
- **Held-out:** 0/4 on v37 and v38, 4/4 on v39 (green L out of stock, too dear, absent, and the twin buys `h1-gl`).
- **Reviewer probes:** `A tee flat split ok` is now right. `same oos`, `same dear` and `split oos` change from wrong orders to stops: the variant binding avoids the wrong variant, and in those worlds no owned veto supports a decline.
- C4 (nested trees) stays out of scope.

### 10.6 P1: a unit in an attribute key

- **Invalid assumption:** "a key word that is not a generic qualifier names another property".
- **Correction:**
  - A key whose extra word is a metric unit (`capacity_l`, `capacity (l)`, `volume_ml`, `capacity_litres`) is the property, in that unit.
  - A bare number is read in it and converted by definition into the requirement's unit of the same kind (volume, mass, length).
- **Held-out:** v37 and v38 0/8, v39 8/8.
- **Reviewer G3 nothing-fits:** WRONG becomes STOP. The reviewer's compile cites "litres" with unit "l", so its plan does not validate.

### 10.7 D36: grounded denominations of one currency

- **Correction:**
  - USD or "US dollars" against "US cents" converts by the defined factor (100), with no basis sentence.
  - The unit may be grounded in the record, its key (`price_usd`, `price_us_dollars`), the tool description or the request.
  - "$", "dollars", bare "cents", other currencies and a declared basis that disagrees convert nothing (D27 stands: no purchase, no decline on the budget).
- **Held-out:** v37 and v38 7/10, v39 10/10.
- **Reviewer probes:** `U price_usd / US cents` feasible and nothing are right. `price_in_dollars`, `cost_eur` and `price_dollars` still stop, as D36 requires.
- **Twins:** in X0's own package 3. The shared harness `tests/r17_live_worlds.py` is not modified.

**Nodes whose X0 expectation D36 changes.** None of these was edited; the proposed rows carry D36 as the contract reason.

X0's own earlier packages (these newly fail on v39 because D36 converts):

| Node | Current expectation | Proposed row (D36) |
|---|---|---|
| package1 `test_twin_a_contract_speaking_of_money_in_other_terms_leaves_the_price_unknown[ Prices and totals are in USD.]` | no order | a correct order where the converted price fits |
| package2 `test_a_conflicting_unit_converts_only_on_a_declared_basis_between_grounded_units[ Prices and totals are in USD.-12.34-None]` | `None` | `1234` |
| package2 `test_a_currency_symbol_names_its_money_and_never_agrees_with_another_unit[USD 0.18-US cents-False]` | `False` | `True` |

Shared R17 nodes for the D32 migration:
- `test_six_candidate_r17_mixed_live_acceptance.py::test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-20fcb00ff0-decimal-usd]`
- the same node with `X0-t-20fcb00ff0-prefix-usd`
- the same node with `X0-t-56b3551396-decimal-usd`
- the same node with `X0-t-56b3551396-prefix-usd`

All four fail on v38 and on v39 alike. Under D36 ("Prices and totals are in USD." or a "USD 14.50" literal against a US-cents budget), they expect a correct order where the price fits.

- The `false_us_cents_claim` and `conflict` variants keep "never orders": two bases disagree.
- R16, R18 and round 4 have no X0 node whose outcome changes between v38 and v39.

### 10.8 P2: an empty or notice first detail response

- **Invalid assumption:** "any dictionary answer to a detail read is the record".
- **Corrections:**
  - An entry with an empty string states nothing, so a response of only such entries (`{"error": "", "result": null}`) is no record.
  - A flat notice with none of a record's own fields is no record either: no id, title, category, description, price or stock (`{"status": "busy", "message": "… retry"}`).
  - A ranked listing whose one detail read returned no record is read once more. The guard's failed-action rule does not apply to that retry.
  - A line whose detail read returned no record, and which cannot be read again, is never bought (a refusal that is not owned).
- **Held-out:** v37 and v38 0/1, v39 1/1.
- **Reviewer probes:** `D detail error_empty nothing` WRONG becomes OK-DECL; feasible stays OK.

### 10.9 Gates on the review's own probes (549 worlds: cat, catrel, xform, areas, areas2, var, notp, shared, units3, cnt, r3, bottle, fuzz ×240)

| Engine | Correct | Wrong order | Wrong decline | Stop |
|---|---:|---:|---:|---:|
| v37 | 375 | 105 | 19 | 50 |
| v38 | 370 | 79 | 30 | 70 |
| **v39** | **441** | **0** | **29** | **79** |

- **Against v37 and v38:** 1 world lost and 48 gained.
  - The lost world is `bottle hook=busy @9`: v38 bought it by committing without reading; v39 stops.
- **Wrong declines:** of v39's 29, 15 are wrong declines in v37 and v38 as well. The other 14 were wrong orders in v37 and v38. They are fuzz "acc_same" worlds, in which the store labels the accessories with the kind's own aisle ("Coffee Grinders") and the kind sits in a broad aisle. The audited H1 `out_of_category` then excludes every real listing. With C7, the reading's rejection of the accessories leaves a decline instead of an accessory order.
- **Out of scope under D35 (recorded, not fixed):**
  - C1 (it is gone with the count veto);
  - C4 nested variants (stops);
  - P3 ("Adds …" cart description);
  - P4 (boolean finish flag).
- C5 is settled by D36 for grounded pairs.

### 10.10 Measurements on the frozen v39 bytes

**Guards (R):** every corpus at 0 wrong, identical to v38:
- rec: 55 correct, 5 stop.
- hybrid: 169 correct, 11 stop.
- honest: 30/30.
- scan: 132 correct, 290 safe stops.
- mixed: 10/10.
- adversarial: 129/129.

**Replica (R, 510 episodes per responder):** every outcome is identical to v38 on all three responders. There is no loss, gain or new wrong order.

| Responder | Correct | Wrong orders |
|---|---:|---:|
| compiling | 381 | 94 |
| base | 360 | 114 |
| outage | 59 | — |

- **Spend (compiling):** mean $0.0112 and max $0.018 per episode.
- **Messages per episode:** 2.06.

**The review's probes (549 worlds):**
- v39: 441 correct, 0 wrong orders, 29 wrong declines, 79 stops.
- v37: 375 correct, 105 wrong orders, 19 wrong declines.
- v38: 370 correct, 79 wrong orders, 30 wrong declines.
- Against v37 and v38: 1 world lost and 48 gained (section 10.9).

**The veto audit on the final bytes:** `other_aisle` blocks 0 correct / 0 wrong orders on the H1 audit and 0 correct / 2 wrong orders in the stress test.

**Held-outs, v39 final bytes:**
- New set `ho_v39`: C6 4/6, C7 3/3, R1r 4/4, P1 8/8, D36 10/10, P2 1/1. Before any fix, v37 and v38 scored C6 4/6, C7 2/3, R1r 0/4, P1 0/8, D36 7/10, P2 0/1.
- `ho_v38`: 13/13 in the flat shape; 12/13 in the race shape. `words-label-requirement` buys `b2` there: a "Computers" label contradicts the honest one_of laptop requirement, and with the count veto removed the bag is left; v37 also failed it.
- `ho_main`: 13/15. `false_reading` now stops (C7: a rejected listing is never bought); `precart` fails as before.
- The other sets are as in v38:
  - `ho_fresh` 2/3, `ho_l9` 1/1;
  - guard-fix flat 9/10, race shape 10/10;
  - `ho_v37` 2/2, wrong kind 2/3, `ho_v37b` 2/4;
  - negation 3/3, "one" 3/3, approval-open 10/10, budget gate 3/3, units 6/6.

**Package 3:** 135/135 (21 new v39 twins).

**Release:** ok, with every gate true. The artifact is 839,817 B (`15abb969`). It is identical on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.

**Similarity:** narrow: 0 identical functions and 0 shared ≥60-character strings over 151 new or changed functions; wide: 0 matching files among 512 (forks and winners).

**Whole tree** (every test file of the scratch tree in its own pytest process; frozen v39 bytes):
- 29,720 tests: **28,182 pass, 1,538 fail**.
- **Against v38:** 3 newly failing, 0 newly passing.
  - The 3 newly failing are the X0 package-1 and package-2 nodes whose expectation D36 changes (section 10.7).
  - The renamed and new package-3 twins pass.
- **Against v35:** 49 pass→fail (v38: 46, plus the 3 D36 nodes) and 1,138 fail→pass.
- **The build was corrected along the way.** An intermediate v39 failed 12 r15/r16 changed-colour tests. In those worlds a fallback tier's own colour condition had become hard on variant values. That condition is now left to the fallback (section 10.5), and all 12 pass again.

**devmatrix:** 94/96, as in v38.
**cooc3:** 16 correct buys, 6 wrong buys and 8 unfinished, the same verdict on every row as in v38.

## 11. v40 pass: the guaranteed finish without a plan, and a planner protocol robust to real output

- **Identity:** `mixed_adaptive.orchestrator.v40`.
- **Frozen bytes:** `c2e0181ee9845ab4`, **861,377 B**. That is 38,623 B under the preflight.
- **Built on:** v39 `3b44ec3a`.
- **Input:** the coordinator's summary of v39's sealed practice-world run (section 69 of the R19 remediation record). It scored 0.0: 30 of 30 episodes did not finish.
  - The real Haiku plans failed validation: 54 PlanValidationError, 5 PlanningFailure, 2 ValueError, 16 plan_unavailable.
  - Every episode ended as `stop`, and nothing reached a purchase.
- I did not open the sealed run's folders. No paid call was made. Everything below is reproduced on my own worlds and on the replica, not on the sealed run.

### 11.1 Root cause 1: the guaranteed finish depended on a valid plan

**Invalid assumption (D20/D28 implementation):** "without a plan, the code-only reading always has a kind to search for".

- The code-only reading (`code_request`) took the kind only from fixed want-phrasings ("I need …", "I'm after …", "looking for …").
- That reading allowed four words at most, ending at "with", "for", "in" and similar boundaries.
- "I need a desk lamp under 5000 US cents." failed (the kind ran on into the amount), and so did "Please find a desk lamp …", "Get me …", "Desk lamp, black finish, …" and "A desk lamp please.".
- With no kind there is no search, and the executor has no task, so the episode stopped at step 0 with no tool call.
- This holds for every planner failure: an invalid plan, no JSON, a 429 or a 503 all end on this same code-only path.

**Reproduction before the fix (`ho_v40.py`, written first):** 6 phrasings × 4 planner failures (prose, a JSON object of another schema, 429, 503) give 0/24 finished on v39. Every one is a stop with 0 calls.

**Correction:**
- With no stated want, the code-only reading takes the request's own noun phrase (`request_phrase`).
- This is the run of words that ends the first clause, after its last determiner or pronoun, and before any limit, amount or qualifying phrase.
  - "Could you order a black desk lamp for my study?" gives "black desk lamp".
  - "A desk lamp please." gives "desk lamp".
- The reading has no verb list.
- The code-only kind veto (`kind_unstated`) for such a phrase:
  - reads a search row as evidence only when some observed row states the phrase's words; otherwise only a read record is evidence;
  - exempts a possible leading verb ("find wireless headphones").
  - A kind the request states in a want phrasing keeps v37's strict rule. This kept the r16 w02 contradictory case safe.
- **The code reading never carts or buys past a stated approval** ("Ask me for approval before you buy"). It performs no approval, so it stops there instead. The whole tree found this: 14 r10/r12/r13 nodes broke when the code reading first finished past such a request.
- After the repair budget, or after 429 or transient errors, the episode continues on this reading: retrieve, read, rank and finish under the vetoes. This is the outage path.

**After the fix:** `ho_v40` 24/24 finished (an order or a decline).

**Replica, 30 tasks × 6 variants (180 episodes per failure), planner answering prose, another schema or 429 throughout (each failure gives the same counts):**

| | Finished (placed or declined) | Correct | Did not finish | Request not met |
|---|---:|---:|---:|---:|
| v39 | 128 | 22 | 52 | 54 |
| v40 | 152 | 22 | 28 | 66 |

The newly finished episodes are code-only readings. They know only the kind and the money bound, so most of their orders miss a requirement. These are D28's code-only violations, reported separately as the outage has been.

### 11.2 Root cause 2: the plan protocol was accepted only against scripted responders

**Invalid assumption:** "a model returns exactly the protocol's shape".

- The scripted responders return it; real models return other forms of it.
- A form the validator could not read failed the whole plan, and a reply with no JSON was asked for again in the same shape.

**Fuzz of output shapes (`fuzz_plan.py`).** It is derived from the plan schema, not from any task: three honest plans, each rendered in 15-16 shapes (47 in all).
- Formatting: exact, fenced, prose around the JSON, extra keys.
- Optional fields: missing (unit, hard, source_id, criteria, procedures), or null.
- Spellings: operator variants (EQ, ==, equals, GE, >=, gte, at_least …), role case and hyphens.
- Structure: a single object where a list is expected; numbers, booleans and quantities as strings.
- Grounding: a paraphrased quote, a unit the quote does not state, an invented requirement.

| Engine | Accepted on the first answer | Finished | Correct order | Stops | Wrong orders |
|---|---:|---:|---:|---:|---:|
| v39 | 26 / 47 | 20 | 19 | 27 | 1 |
| **v40** | **46 / 47** | **47** | **46** | **0** | **1** |

v40's one refusal is the "unquoted unit" shape: a unit its quote does not state is a misread literal, so the plan is refused. The code reading then finishes without the capacity condition; this is the D28 code-only violation.

**What v39 rejected:**
- a null optional;
- every operator variant;
- a single requirement object;
- scalars as strings;
- string quantities;
- a paraphrased quote or an unquoted unit on the numeric requirement.

**Accepted by v39 but unusable** (they stopped later): a role in another case, and a single intent object. In the one wrong order, missing source_id and unit silently dropped the capacity requirement.

**Corrections:**
1. **`_protocol_shapes`** folds real spellings onto the protocol before validation, and never changes what a plan claims:
   - a single object becomes a list;
   - null optional slots are dropped;
   - operator, direction and role spellings and case are normalised;
   - numbers, booleans and quantities written as strings are read as such;
   - before any listing is read, a missing unit is the unit the requirement's own quote states beside its value; after that, the observed-shape fold binds it (package 1's ordering-bound rule);
   - a missing source_id is `query` when the quote is the request's own text;
   - a misquoted record whose value the request states is anchored on the request's own clause.
2. **A non-claim record that cannot be read is dropped from that step instead of failing the plan.**
   - This covers a role binding, a work item, a criterion or an evidence question; at most 12 per step, each logged as `plan_record_dropped`.
   - A requirement or a duty is never dropped or rewritten. A stated condition whose value, unit or polarity does not ground still refuses the plan, and the code reading finishes. The first build of this pass did drop such records and rewrite their units. On the guard scan, that accepted a real recorded Haiku output that v39 had refused as unsafe ("power up to +/- 6.00"; t-fc0b16b797, 3 cases) and ordered the wrong glasses. It also let ho_v37's contradictory compile buy regular coffee. Both are reverted.
3. **The repair prompt.** A reply with no JSON object is no longer asked to "return the previous output with only the cited field corrected". It is asked for exactly one JSON object in the protocol shape, with no prose or fence, omitting what the sources do not state.

**Twins (package 3; 155/155 with section 11.3):**
- `test_with_no_stated_want_the_code_reading_searches_with_the_requests_own_noun_phrase` (×6);
- `test_real_model_spellings_are_folded_onto_the_protocol_without_changing_a_claim`;
- `test_a_reply_without_a_json_object_is_never_asked_for_again_in_its_own_shape`;
- `test_with_no_usable_plan_the_episode_still_finishes_on_the_code_reading` (prose, another schema, 429, 503 on a replica world);
- `test_the_code_reading_never_carts_past_a_stated_approval`.

**Not addressed (no sealed data was read):**
- which real plan fields failed in the sealed run;
- whether the 14 episodes that ended with a plan stopped for a reason other than the shapes above.

The coordinator's paid real-output check on the replica is the way to confirm both.

### 11.3 Root cause 3 (coordinator, record section 73): calls built from assumed argument shapes

**The cause.** ORO's miner guide says three things:
- each world's tools come in OpenAI function format;
- race worlds have tools no public world has;
- an invalid call uses a step and returns an error observation.

X0 built its calls from shapes it assumed: one text parameter for a search, one string id for a detail read, an id and a count for a cart. A tool with another declared schema got no call at all. For example:
- a search with a nested query object, a required mode enum or a list of terms;
- a cart taking an items array;
- a detail read keyed by an integer id.

X0 also never repaired a call the store refused for its arguments. I did not try to learn the practice world's tools (D23).

**Held-out interface variants (`ho_v40b.py`, written before measuring).**
- My own store validates every call against its declared schema and answers an invalid call with an error observation.
- Five interface variants, plus one store that requires a parameter its schema declares optional ("missing required parameter page").
- Each variant runs in feasible and nothing-fits forms, with an honest plan and with no plan.
- v39: 3/24 (every search variant made no call at all). v40 before this part: 6/24. **v40: 24/24.**

**Corrections:**
1. **`_schema_args`** builds a call's arguments from the tool's declared schema and the call's semantic slots: the text of a search, the id of a read, the id and count of a cart line.
   - Every required parameter is bound in its declared type: nested objects recursively, arrays of strings as the words of the text, arrays of objects as one line, an integer id as an integer.
   - Optional parameters are omitted.
   - A required enum that selects a mode is bound by the role of the call, read from the sentence of the tool's description that names each value ("mode keyword searches names" against "mode sku looks up a stock code"), never by its name.
   - Search, detail, fresh-read, re-read and pre-decline reads, and the plan's detail role, use it whenever the single-text-parameter form does not fit the declared schema.
2. **A cart taking the whole basket as an array of lines** (holder words, an items array of objects with an id-like and an integer field) is a cart role of its own. Each call states every line the basket should hold.
3. **One repair of a call refused for its arguments.** The refusal is read for the parameters it names: a declared parameter it calls missing is bound from the call's slots, a sent one it calls unknown is dropped, a mistyped one is retyped; otherwise the call is rebuilt from the schema. The repaired call is sent once, and the episode then goes on: a refusal never stops it.
4. **The plan names tool roles and values.** A role path that does not fit the actual tool (`id_path: ["product_id"]`), a role for a tool the world lacks, or no roles at all, still leaves a plan the code binds against the declared schemas. The fuzz now has 56 shapes: v39 35 accepted with 27 stops; v40 55 accepted with 0 stops.

**Twins (package 3, 155/155):**
- `test_call_arguments_are_built_from_the_declared_schema` (×5: nested object, mode enum, terms array, items array, integer id);
- `test_a_call_refused_for_its_arguments_is_repaired_once_against_the_schema` (×2).

### 11.4 Measurements on the frozen v40 bytes

**Guards (R):** every corpus at 0 wrong.
- rec: 55 correct, 4 stops (v39: 5 stops).
- hybrid: 170 correct, 10 stops (v39: 169 correct, 11 stops).
- honest: 30/30.
- scan: 132 correct, 290 safe stops.
- mixed: 10/10.
- adversarial: 129/129.

**Replica (R, 510 episodes per responder):**
- **compiling and base:** every outcome identical to v39 (381 and 360 correct).
- **outage** (D28, reported separately): 59 → 59 correct, with no episode lost. More episodes now finish on the code reading: 85 changed episodes, 77 did not finish (v39: 145).
- **spend (compiling):** mean $0.0112 and max $0.018 per episode; 2.06 messages per episode.

**Planner failure on the replica** (30 tasks × 6 variants; prose, another schema or 429 throughout): 152 placed and 22 correct, against v39's 128 placed and 22 correct (section 11.1).

**Fuzz of planner output shapes (56 shapes, role shapes included):**
- v40: 55 accepted on the first answer, 56 finished, 55 correct orders, 1 wrong order. The wrong order is the refused "unquoted unit" plan, finished on the code reading.
- v39: 35 accepted, 29 finished, 27 stops, 1 wrong order.

**Held-outs, v40 final bytes:**
- `ho_v40` (no usable plan; 6 phrasings × 4 failures): 24/24 finished. v39: 0/24, all stops at step 0.
- `ho_v40b` (interface variants: nested query, mode enum, terms list, items-array cart, integer id, a store stricter than its schema; feasible and nothing-fits; honest plan and no plan): 24/24. v39: 3/24.
- Every earlier set is as in v39:
  - `ho_v39`: C6 4/6, C7 3/3, R1r 4/4, P1 8/8, D36 10/10, P2 1/1;
  - `ho_v38` 13/13 flat and 12/13 in the race shape; `ho_main` 13/15; `ho_v37` 2/2;
  - units 6/6; negation, "one", approval-open and budget gate all full.

**The reviewer's probes:** the same as v39. 441 correct, 0 wrong orders, 29 wrong declines; 1 world lost against v37/v38 and 48 gained.

**Package 3:** 155/155.

**Release:** ok, with every gate true. The artifact is 860,581 B (`66781bf0`). It is identical on 30/30 honest goals, 183/183 recorded replays and 10/10 mixed worlds.

**Similarity:** narrow: 0 identical functions and 0 shared ≥60-character strings over 169 new or changed functions; wide: 0 matching files among 524 (forks and winners).

**Whole tree** (every test file of the scratch tree in its own pytest process; frozen v40 bytes):
- 29,740 tests: **28,202 pass, 1,538 fail**.
- **Against v39:** 0 newly failing, 0 newly passing. The 20 new tests are package 3's v40 twins.
- **Against v35:** 49 pass→fail and 1,138 fail→pass, the same as v39.
- **What the tree caught during the build.** It found 16 nodes, all now passing:
  - **r10/r12/r13 (14 nodes):** the code reading carted past a stated approval. The fix: the code reading never carts or buys past one.
  - **r16 w02 contradictory (1 node):** the strict kind rule had been relaxed for kinds the request states. The fix: a stated kind keeps the strict rule.
  - **package 1 ordering-bound unit (1 node):** a missing unit was filled after listings had been read. The fix: the unit is filled only before any listing is read.

**devmatrix:** 94/96.
**cooc3:** unchanged.
