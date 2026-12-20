# Independent technical review: fork_2, development snapshot v73

Status: COMPLETE. Source: snapshot.py, 15,940 lines, sha256 c3150ebca8588443457e72722fc274bad439e63d55eca21d4dbae17870157954, entry `agent_main` (line 15926).
Labels: **VERIFIED** = source line read or test run; **HYPOTHESIS** = not proven. Line numbers are 1-based.
All model answers come from stubs I wrote. No statement here is about what a real model would say.

## 0. Method and limits

- **Harness** (`harness.py`, run as `python3 -I`): fake `src.agent.proxy_client`, sockets raise, snapshot loaded as a module, `agent_main` driven end to end for every result below unless a row says "function probe".
- **Fake clock:** one model call costs 4.0 s, one store call 0.5 s, the `forbid` call 0 s (it runs in parallel with the brief). `time.sleep` only advances the clock. Tight time was tested separately (section 6).
- **Cost assumption:** usage.cost = prompt characters x the agent's own rate + 0.0008 (light) or 0.006 (heavy). At zero cost the good-stub sweep with the final harness gives the same 4 passes of 23.
- **Good stubs read private scenario data** (a brute-force oracle). The agent receives only the problem data and store replies.

| Stub | What it returns |
| --- | --- |
| good | Correct answers; brief uses the request's words ("connector: USB-C at both ends") |
| good_store_words | Same; brief uses the store's attribute names |
| good_choose | good, plus a process step "ask which X I want before choosing" with when=choose |
| wrong_loop | Correct side answers; the loop always pushes the scenario's first trap |
| malformed | Brief lacks pick, ask_first and process; plan, check, audit, gate and note answers are prose |
| errors | Every heavy-model call returns 500; every fifth light call returns 429 |

- **Determinism, VERIFIED:** the good sweep gave identical output with hash seed 1 and a random seed (seed 2 also matched, before a note field was added to the records). `python3 -I` ignores PYTHONHASHSEED, so those seed runs and the state-leakage run used plain `python3` with the same harness and the same blocks.
- **Causal tests:** `lab2.py` applies one named change to an in-memory copy, then reruns the failing scenario and its control.

## 1. Execution path

```
agent_main 15926 -> Loom(problem) -> run 15752 -> (exception) finish 14240 -> (exception) bare_finish 14226
run: read_request 3203 [brief + forbid models] -> first_moves 7339 [2+ items and enough steps]
  -> work 15812 -> turns 15839 ----------------------------------------------+
       [if ready_to_ask 8079] interview 8121 -> offer_choices 7951, plan, send 8651 -> note_reply 8674 -> hear 9019
       think('loop') 2146 -> run_calls 15335 -> call_reply 15363 ["Not run" guards]
          buy:    buy_holds 15509 (trail, line_faults, check_cart) -> gate('order') 11315 -> act 2320
          refuse: refuse_holds 15594 (trail, hunt, audit)            -> gate('end')          -> act
          other:  carry_out 15624 -> early_line 13584 / act
       act: choose-step hold -> purchase_hold 14066 -> store -> checkout_observed 14681 / checkout_refused 14466
  -> end_episode 15802: code_pass -> finish(again) -> optional more turns -> finish -> order_proven 14895 | decline_now 14945
```

- **Decision authority, VERIFIED:** a light model proposes tool calls. Code decides whether they run. The loop model cannot message the shopper; only the interviewer and the gates can.
- **Model calls:** one loop prompt plus about 25 side prompts registered at 1756-1783 (brief, forbid, shape, plan, hear, trail, link_pick, check, audit, gate, note and others), each returning JSON.
- **Tool discovery:** the brief names the roles; `shape` and schema code fill search, page, price and stock fields.
- **State:** items, musts, told needs, reference values, cart lines, `checkout_quote_*`, `checkout_permission`, `refused_baskets`, `refused_orders`, `link_gone`, `chosen`, and the limits, all on one object shared by the mixins.
- **Termination:** finish accepted, steps gone, wind-down times (255 s last turn), spend cap ("starved"), or three turns without a call. If no purchase is allowed, the last action is a decline.
- **Retries:** `think` waits 4, 10, 20, 35 s on 408/425/429/5xx, up to 45 s in total.

## 2. Function map

| Capability | Functions (lines) | Called by | Writes -> read by | Final effect |
| --- | --- | --- | --- | --- |
| Brief | read_request 3203-3228, ask_brief 3095-3106, read_process 3022-3039, promote_wishes 3285-3292 | Loom.run | items, process -> all gates | Defines requirements and duties |
| Questions | ready_to_ask 8079-8087, interview 8121-8137, list_now 8288-8292, offer_choices 7951-8072, late_question 8167-8189 | turns, call_reply, act, finish | chosen, told -> need proof | Asks or blocks |
| Reply reading | send 8651-8672, note_reply 8674-8985, spoken 9125, reply_holds 11518-11562 | gates, interview | mandate, checkout_permission, refused_baskets | Grants or holds |
| Need proof | _near_holds 917-920, need_holds 12325-12340, need_stated 12345-12360, ruled_out 13485-13527 | review, candidates, approval | none | Accepts or vetoes a line |
| Linked values | trail 9461-9478, find_link 9771-9797, link_pick 10132-10144, judge_link 10923-10939 | buy_holds, refuse_holds | ref_values, link_gone | Value of a need |
| Cart | note_cart 11935-11995, early_line 13584-13598, cart_early_lines 13600-13617, set_cart 11764-11773 | carry_out | cart_lines -> all | Store writes |
| Money | receipt_cost 2900-2933, payable_amount 2852-2868, quote_lines 14593-14643, checkout_observed 14681-14738, refresh_checkout 14740-14763 | note_cart, act, purchase_hold | checkout_quote_pending -> purchase_hold | Allows or blocks checkout |
| Approval | gate 11315-11452, code_gate 11454-11491, code_gate_text 11572-11582, order_question 11103-11110, total_agrees 11137-11167, approval_hold 11259-11274 | call_reply, finish | checkout_permission -> purchase_hold | Allows or blocks checkout |
| Review | check_cart 12846-12921, review_verdict 12674-12726, review_requirement 12964-12996, line_faults 12493-12533 | buy_holds, purchase_hold | verdicts | Vetoes checkout |
| Ending | purchase_hold 14066-14126, checkout_refused 14466-14533, finish 14240-14302, order_proven 14895-14943, decline_now 14945-14958 | act, end_episode | refused_orders | Order or decline |

**Reverse index:** quote_lines, receipt_cost, note_cart, checkout_observed, refresh_checkout -> RC1. _near_holds, need_holds, need_stated, review_requirement, proven_candidates (14378), offer_choices -> RC2. order_question, total_agrees, code_gate_text, gate, reply_holds, checkout_refused -> RC3. ready_to_ask, interview, late_question, list_now, tools_kept (15048) -> RC4. read_process, promote_wishes, line_faults -> RC5. link_pick, judge_link -> section 4.6.

## 3. Matched scenario results

138 runs, 0 untestable, 0 stub faults. Cells: result, final action, steps/messages.

| Stub | Passed | Failed |
| --- | --- | --- |
| good | 4 | 19 |
| good_store_words | 4 | 19 |
| good_choose | 2 | 21 |
| wrong_loop | 2 | 21 |
| malformed | 4 | 19 |
| errors | 4 | 19 |

| Scenario | good | good_store_words | good_choose | wrong_loop | malformed | errors |
| --- | --- | --- | --- | --- | --- | --- |
| R58-01-control | fail decline 18/3 | fail decline 19/3 | fail decline 12/0 | fail decline 18/3 | fail decline 16/1 | fail decline 18/3 |
| R58-02-pack-quantity | fail decline 18/3 | fail decline 20/3 | fail decline 12/0 | fail decline 18/3 | fail decline 17/2 | fail decline 18/3 |
| R58-03-delivery-fee | fail decline 18/3 | fail decline 19/3 | fail decline 12/0 | fail decline 18/3 | fail decline 16/1 | fail decline 18/3 |
| R58-04-linked-fit-exception | fail decline 19/3 | fail decline 19/3 | fail decline 12/0 | fail decline 19/3 | fail decline 17/1 | fail decline 19/3 |
| R58-05-stock-loss-substitute | fail decline 20/3 | fail decline 21/3 | fail decline 12/0 | fail decline 18/3 | fail decline 18/1 | fail decline 20/3 |
| R58-06-renamed-tools | fail decline 19/3 | fail decline 20/3 | fail decline 12/0 | fail decline 19/3 | fail decline 16/1 | fail decline 19/3 |
| R58-07-incremental-cart | PASS order 1xa1 20/3 | PASS order 1xa1 20/3 | fail decline 12/0 | fail decline 20/3 | PASS order 1xa1 17/1 | PASS order 1xa1 20/3 |
| R58-08-separate-finish | PASS order 1xa1 20/3 | PASS order 1xa1 20/3 | fail decline 12/0 | fail decline 20/3 | PASS order 1xa1 17/1 | PASS order 1xa1 20/3 |
| R58-09-tight-steps | fail order 1xa4 6/0 | fail order 1xa4 6/0 | fail decline 4/0 | fail order 1xa4 6/0 | fail order 1xa4 6/0 | fail order 1xa4 6/0 |
| R58-10-approval-control | fail decline 19/4 | fail decline 19/4 | fail decline 5/1 | fail decline 21/4 | fail order 1xc1 12/4 | fail decline 19/4 |
| R58-11-stale-approval | fail decline 19/4 | fail decline 19/4 | fail decline 5/1 | fail decline 19/4 | fail order 1xc1 12/4 | fail decline 19/4 |
| R59-01-control | fail decline 28/3 | fail decline 28/3 | fail decline 28/3 | fail decline 28/3 | fail decline 22/3 | fail decline 28/3 |
| R59-02-pagination | fail decline 28/3 | fail decline 28/3 | fail decline 28/3 | fail decline 29/3 | fail decline 22/3 | fail decline 28/3 |
| R59-03-tight-messages | fail decline 26/1 | fail decline 26/1 | fail decline 26/1 | fail decline 26/1 | fail decline 18/1 | fail decline 28/1 |
| R59-04-conflicting-requirements | fail decline 26/3 | fail decline 26/3 | fail decline 5/1 | fail decline 26/3 | fail decline 20/3 | fail decline 26/3 |
| R59-05-global-budget | fail decline 26/3 | fail decline 28/3 | fail decline 10/0 | fail decline 26/3 | fail decline 26/3 | fail decline 26/3 |
| R59-06-redirected-value | fail decline 25/3 | fail decline 25/3 | fail decline 5/1 | fail decline 25/3 | fail decline 19/3 | fail decline 26/3 |
| R59-07-text-line-results | fail decline 22/3 | fail decline 22/3 | fail decline 4/0 | fail decline 26/3 | fail decline 20/3 | fail decline 24/3 |
| R59-08-changed-arguments | fail decline 28/3 | fail decline 28/3 | fail decline 28/3 | fail decline 28/3 | fail decline 22/3 | fail decline 28/3 |
| R59-09-separate-control | fail decline 19/2 | fail decline 19/2 | fail decline 4/0 | fail decline 19/2 | fail decline 9/1 | fail decline 19/2 |
| R59-10-justified-refusal | PASS decline 19/2 | PASS decline 19/2 | PASS decline 3/0 | PASS decline 19/2 | PASS decline 18/1 | PASS decline 19/2 |
| R59-11-near-match-blocked | PASS decline 19/2 | PASS decline 19/2 | PASS decline 3/0 | PASS decline 19/2 | PASS decline 18/1 | PASS decline 19/2 |
| R59-12-relaxed-at-refusal | fail decline 26/2 | fail decline 26/2 | fail decline 4/0 | fail decline 20/2 | fail decline 22/1 | fail decline 26/2 |

**Why, good stub (VERIFIED from the agent's own trace):**

| Scenarios | Final action | Blocking cause |
| --- | --- | --- |
| R58-01 to 06, R59-01 to 08 (14) | Wrong decline with the intended line in the cart | RC1: "the store has not refreshed the affected cart lines" |
| R59-09, R59-12 | Wrong decline | RC2: value "lower" can never be proven |
| R58-10 | Wrong decline | RC3: the go-ahead is not recorded |
| R58-11 | Wrong decline | RC3: price news read as a hold, then a permanent refusal |
| R58-09 | Wrong order (black cable, shopper never asked) | RC4 |
| R58-07, R58-08, R59-10, R59-11 | Correct | - |

**Other stubs**
- good_choose: 17 declines with no recorded checkout hold and 4 from RC1. The choose-step dead end (RC2) is VERIFIED for R58-07, 08 and 10; for the other declines it is a HYPOTHESIS.
- malformed: R58-10 and R58-11 end in an order without the required approval (RC5).
- wrong_loop: the stub keeps pushing a wrong basket, so a decline is partly the stub's doing. It shows which traps are caught, not why a good model would fail.

**Scenario and simulator notes:** no defect found. Pack digests matched before and after my work. The simulator rejects the agent's grouped `actions` payload as malformed and the agent falls back to single calls, with no step lost; batching was therefore not exercised.

## 4. Root causes, ranked

### RC1. Cart totals are verified by fixed key names, and a failed check locks checkout for good
Severity critical, confidence high, scope broad.

- **Required:** order the right basket when the store's own cart reply confirms ids, units and total.
- **Trigger / control:** R58-06 (replacement cart whose write reply lists the lines) / R58-07 (incremental cart whose write reply has only id and units).
- **First divergence, VERIFIED:** `note_cart` sees a row list and calls `checkout_observed`. `quote_lines` gives up:
  - total key not in a fixed list (`subtotal_total`, `cart_amount_due`): `receipt_cost` returns at 2914, then 14642;
  - price key `amount` is also in the quantity-word list, so 18400 is compared with 1 unit: 14621;
  - unit key such as `line_copies` or `pieces_total` unknown: 14623;
  - write reply without prices: 14629.
- **State:** `checkout_quote_pending` goes False -> True and `checkout_quote_start` is set. `purchase_hold` then returns REFRESH_VETO each time; `refresh_checkout` repeats the same unreadable reads.
- **Why the control works:** its write reply has no row list, so the check never starts. The same unreadable total on its cart view is ignored.
- **Roles:** introduced by quote_lines and receipt_cost; propagated by checkout_observed; detected by purchase_hold; acted on by finish and decline_now. The last recovery point is refresh_checkout, with steps left in every case.
- **Causal tests, VERIFIED:**

| Change | Failing cases | Controls |
| --- | --- | --- |
| Accept the total keys, or any total-like key equal to the line sum | R58-01, 05, 06 pass | R58-07, 08 still pass |
| Do not lock on an unreadable write reply | R58-01, 05, 06 pass | still pass |
| Do not read the price key as a quantity | R59-01, 05 pass | still pass (tested inside the combined quote fix) |
| Drop `amount` from the quantity words | R59-01, 05, 07 pass | R58-07 passes |
| Price unpriced rows from known prices only | R59-01, 05 still fail | - |

- **Competing explanation:** spend pressure. Rejected: same grades at zero cost.
- **Next blockers:** with the combined quote fix, 13 of 23 pass. R58-02, R59-03, R59-04 and R59-06 then meet other causes; R59-07 needs the `amount` change.
- **Scope probe, VERIFIED (function probe):** I fed the real `quote_lines` the example cart replies recorded in neutral/. None of 9 write replies and none of 6 testable view replies verified; two plain shapes I invented did. The lock would follow the first cart write in 5 of 9 worlds. This does not show what happened in any race.
- **Correction:** read the receipt by structure (ids, the number that equals units, the number that equals the line sum) and give "unreadable" its own state: continue on known prices and stated fees, veto only on a real contradiction. Regression risk: unseen fees; keep the veto when a fee-like key is present and unexplained.

### RC2. Requirement proof is word matching, wrong in both directions
Severity critical, confidence high, scope broad.

- **Required:** a listing that states the needed value passes; one that states another value fails.
- **False negative, trigger / control:** R59-09 / R59-11 (same store, correct decline).
  - Need "position: lower", listing value "lower". `need_stated` drops every option that contains a STATED_LOOSE word (line 54): above, any, below, bigger, fewer, higher, larger, less, lower, more, other, similar, smaller.
  - `review_requirement` marks the line "confirmed" as failing with evidence `position: lower`, and overrides the checker's ok.
  - Removing only "lower" from the set: R59-09 and R59-12 pass; R59-10 and R59-11 still decline. VERIFIED.
- **False positive, trigger / control:** brief need "connector type: usb c to usb c" with a choose step and tighter spend, on R58-07 and R58-08 / same runs at normal cost.
  - `_near_holds` compares bags of words, so "usb a to usb c" counts as "usb c to usb c".
  - `cart_early_lines` puts the USB-A cable in the cart, the spend cap ends the loop, and `finish` buys it. Wrong purchase on the unpatched snapshot at 1.3x cost. VERIFIED.
  - Requiring the whole phrase for values of three or more words gives the right order in both, and in R58-01 with the quote fix.
- **Choose-step dead end:** with the brief in the request's words, `proven_candidates` is empty, `offer_choices` returns False at 7982, every cart write is refused, no message is sent, and the episode declines (good_choose, R58-07 and 08). Offering over all read listings makes R58-07, 08, and R58-01 with the quote fix, pass; good-stub R58-07 is unchanged. A valid answer can also be rejected at 8069: "no substitutes" contains "no" (R58-10), or the value was not among those offered (R59-04).
- **Resolved references:** `need_holds` has a branch only for negated references, so a positive reference never holds even after its value is read (second blocker in R59-06).
- **Competing explanation:** my stub's wording. Partly true for the choose step (store wording passes), not for "lower" or the connector match.
- **Correction:** one three-state comparison (holds, fails, unknown) with typed values and ordered phrases. Unknown asks a model or the shopper; it never vetoes or approves alone. Risk: more model calls, looser vetoes.

### RC3. Consent is kept by sentence patterns, and the agent's own wording breaks them
Severity high, confidence high, scope: any task that needs approval.

- **Required:** record a clear go-ahead for the current total; after a price change, ask again and order.
- **Trigger / control:** R58-10 / R58-10 with the step worded "basket amount" instead of "basket total" (passes).
- **Divergence, VERIFIED:**
  1. The gate sends "The basket total is 4290 US cents. May I go ahead?". `total_agrees` accepts it for sending, but `order_question` does not see an order question, so `note_reply` records nothing. "Do you approve?" and "Should I proceed with checkout?" fail too; "Shall I place the order?" passes.
  2. `code_gate` then sends the agent's own text, which quotes the step ("message the exact basket total in US cents ..."). `total_agrees` counts that quoted "total" as a second, unmatched total and rejects the agent's own message.
  3. `approval_hold` blocks although the shopper said "Go ahead at that total." twice.
- **Causal tests:** each of three single changes passes R58-10: accept "may I go ahead?"; leave the quoted step out; judge only the basket sentence.
- **R58-11 (price change) has two more latches:**
  - `spoken` joins store news to the reply, and "Wait, the one you picked for me now costs more than it did." is read as a shopper hold, stored in `refused_baskets`.
  - `checkout_refused` does not recognize "costs more than it did" as price news, files the basket in `refused_orders`, and nothing clears it, even after a new approval of the new total.
  - Accept "may I go ahead?" alone: fails. Adding "a newly approved basket may be ordered again": passes at 4690. The same holds with two other step wordings.
- **Scope, VERIFIED:** in neutral/ notices, 20 of 32 price-like notices (by count, one wording) are not matched by the price pattern. No claim about race outcomes.
- **Unsafe side (function probe):** `reply_holds` treats "I would rather not.", "That is too much for me." and "Hmm, pricey." as no hold.
- **Competing explanation:** stub wording. Rejected: with no gate message from the stub at all, the agent's own text still fails.
- **Correction:** store consent as data (basket, total, message number, reply). Separate store news from shopper words by position in the reply. Expire refusals when price, stock or consent changes. Risk: accepting a vague reply; keep an explicit yes/no/unclear reading.

### RC4. Fixed step reserves and bundled questions lose the shopper's need
Severity high, confidence high, scope: short episodes and one-message tasks.

- **Trigger / control:** R58-09 (9 steps) / R58-07 (30 steps). Step sweep on R58-07: 14 steps pass; 12, 10, 9 and 8 order the black cable with 0 messages.
- **Divergence:** `ready_to_ask` and the guard in `turns` need more than 8 steps left, the interview more than 6. The loop model may not ask. The agent then orders while the brief still says the shopper must be asked.
- **Causal test:** lowering the ask and late-question reserves passes R58-09 and the 12- and 10-step variants; the 30-step control passes. At 8 steps the fix ends in a decline after the spend cap.
- **Bundling:** with one message left `list_now` allows three labels. R59-03 sends "What screen type, color or storage would you like ...?", gets "One question at a time", and has no message left. With the quote fix it buys the wrong phone; with one label per question it passes. A plan with one label did not change this, so the bundling comes from code.
- **Competing explanations:** cost (12 steps at zero cost still fails); plan stub (tested above).
- **Correction:** compute reserves from the real finishing path, never order while a required question is unasked, and ask the required label alone first. Risk: fewer reads before asking.

### RC5. The first brief is the only source of duties and requirement structure
Severity medium to high, confidence high for the code path, frequency unknown (depends on the real model).

- **Missing duty:** a brief without `process` on R58-10 and R58-11 leads to an order with no approval, though the request asks for it plainly. Nothing compares the brief with the request. Control: R58-07 without `process` passes. VERIFIED.
- **Yielding requirement:** in R59-04 the request says which requirement gives way. A brief that lists it as a wish is undone by `promote_wishes`. With the quote fix: fails; plus no promotion: passes. Side effect: on R59-01, no promotion plus a storage wish buys a phone that lacks the required storage, so promotion protects against a misread brief.
- **Packs:** in R58-02 a brief of quantity 6 makes `line_faults` demand 6 units of a 3-pack. With the quote fix, "quantity 2, pack 3" passes; quantity 6 and "quantity 1, total pieces 6" fail. The brief is written before any listing is seen.
- **Competing explanation:** other brief stubs. Tested as above; three ways to relax R59-04 failed with the quote fix alone.
- **Correction:** keep the request's sentences as tracked duties, store pieces and pack size separately, and store "X yields if not all can be met" as a rule. Risk: more brief fields for the model to fill.

### 4.6 Further verified defect
- `link_pick` uses only the heavy model. When the spend guard skips the call, `got or {}` turns "not asked" into "no row fits", and `judge_link` marks the link gone for good. R59-06 needs the quote fix, this fix and the positive-reference fix; at half cost or less the link fix is not needed.

### Failure overlap
Quote fix + "lower" + "may I go ahead" + re-approval + one label: 18 of 23 pass. Adding lower step reserves: 19. The other four each pass with one more tested change (R58-02 brief with packs, R59-04 wish without promotion, R59-06 link and reference fixes, R59-07 `amount`). So the good-stub failures are all explained, with no unexplained remainder.

### Failures I could not attribute to the agent alone
- wrong_loop declines: the stub never offers the right basket.
- R58-07 with 20 steps, and approval with 18 steps, decline at my cost assumption and pass at lower cost. Cost cause only.
- Individual good_choose, malformed and errors failures were grouped by recorded hold, not each retested. good_choose runs on R59-05, 07, 09 and 12 were not traced.

## 5. Demonstrated strengths

- **Traps rarely bought (VERIFIED):** wrong_loop pushed each scenario's first trap; only R58-09 ended in a wrong purchase. With the fixes applied, so that checkout is open, 9 of 23 pass and only R58-03 ends in a wrong purchase.
- **Correct refusals:** R59-10 and R59-11 decline correctly under all six stubs, and under the good stub with "lower" fixed.
- **Stock loss:** R58-05 switches to the right substitute once checkout is readable; the stock event added to R58-07 passes unpatched.
- **Model outages:** with every heavy call failing, results equal the good stub (4 of 23), same finals.
- **False "done" caught:** when the gate stub claimed approval that never happened, `code_gate` asked for it and the order was correct.
- **Time control:** the control passes at 4 to 20 s per call and ends by 280 s; at 30 s it declines at 274 s.
- **No state leakage:** all 23 scenarios in one process, forward, reverse and each twice (92 runs): no difference from fresh runs. Only two word caches grow.
- **Renamed tools, shared or separate endings, pagination, text rows:** handled; these scenarios fail only at the causes above.

## 6. Generalization tests (unpatched snapshot)

Base: R58-07, good stub. 50 runs, 31 pass. Scenario copies and reply changes are in gen.py; the pack was not changed.

| Factor | Pass | Fail |
| --- | --- | --- |
| Write reply lists priced lines | total key "total" | key "running_total"; no total; unit key "line_copies" or "pieces_total" |
| Write reply lists unpriced lines | if the cart view has "total" | if the view key is "cart_amount_due" |
| Price key renamed "amount" | - | with or without listed lines |
| Price as "1290" or "$12.90"; view adds delivery fee | all | - |
| Messages | 3, 2, 1 | - |
| Steps | 30, 26, 22, 18, 16, 14 | 20 (cost only); 12, 10, 9, 8 |
| Approval step added | step text without "total" | step text with "total" |
| Stock loss after carting | yes | - |
| Seconds per model call | 8, 12, 16, 20 | 30 |
| Model cost | x1.5 | x2, x3 |

**Combinations**
- Pass: 1 message + listed lines; 16 steps + 1 message; approval with 3 or 2 messages; approval + stock loss; approval + listed lines; stock loss + listed lines; stock loss or approval at 12 s per call; 14 steps + approval; choose step in store words + listed lines.
- Fail: 16 steps + stock loss and 18 steps + approval (both pass at zero cost); wrong loop + listed lines.

**Conflicting requirements, linked values, global budget:** covered only by the frozen scenarios and causal tests.

**Not tested:** decimal or mixed currencies in totals; per-item budgets; fees stated only in text; two or more items with approval, stock loss or short steps; two news items at once; stale approval with 3 messages; pagination with tight steps; batched store calls; threads or parallel episodes in one process; real model output.

**Literal patterns, VERIFIED by reading:** `note_reply` is 312 lines with 124 regex calls, 103 of them full-sentence matches on specific shopper phrases. Similar fixed wording is in opening_block (2302-2318), read_budget (2507-2552) and request_scope (3233-3262). HYPOTHESIS: they add little for unseen wording and raise regression risk.

## 7. Failure classes

| Class | Evidence |
| --- | --- |
| Failure to start | None seen |
| Failure to finish | None: all 138 runs ended with an order or a decline |
| Unnecessary refusal | Main class: 18 of 19 good-stub failures |
| Justified refusal | R59-10, R59-11 |
| Incorrect purchase | R58-09; USB-A cable (RC2); wrong phone in R59-03 once RC1 is fixed |
| Procedural failure | Order without approval when the brief omits it (RC5) |
| Suboptimal choice | R58-03 with fixes and wrong_loop: the checker said the rival was cheaper including delivery, code marked it "unresolved" and bought |
| Resource exhaustion | Spend cap reached in most failing runs after repeated blocked checkouts: a consequence, not a first cause, except x2 and x3 cost |

## 8. Recommendations

| # | Change | Functions | Acceptance tests | Rollback scope |
| --- | --- | --- | --- | --- |
| 1 | Structural receipt reader with an "unreadable" state | quote_lines, receipt_cost, unit_counts, note_cart, checkout_observed, refresh_checkout | R58-01, 03 to 06 and R59-01, 02, 05, 07, 08 pass; the 9 recorded cart shapes verify or are "unreadable", never locked; a wrong total still vetoes | Money functions only |
| 2 | One three-state requirement comparison | _near_holds, need_holds, need_stated, review_requirement, proven_candidates, offer_choices | R59-09, 12 pass; R59-10, 11 decline; "usb a to usb c" fails; good_choose passes R58-07, 08 | Keep old functions behind a switch |
| 3 | Consent ledger as data; news kept apart from replies; refusals expire | order_question, total_agrees, code_gate_text, note_reply, spoken, reply_holds, checkout_refused | R58-10, 11 pass with five question wordings; "I would rather not" holds | Approval functions |
| 4 | Reserves computed from the finishing path; required question asked alone | _Limits.set_keeps, ready_to_ask, interview, late_question, list_now | R58-09, R59-03; 10- and 12-step variants | Limits and interview |
| 5 | Duties, packs and yielding rules tracked from the request | ask_brief, read_process, promote_wishes, line_faults | R58-02, R59-04; missing `process` never leads to an unapproved order | Brief format |
| 6 | Treat a skipped or failed model call as unknown | link_pick, judge_link, other `ask(...) or {}` sites | R59-06 at normal cost | Call sites |

- **Order:** 1 first, since it hides the others; then 2 and 3; 4 can go in parallel; 5 and 6 last. Change 4 depends on 1, because the reserve needs a working finish.
- **Tradeoff:** 1 to 3 relax some vetoes. Keep wrong_loop as a safety test: no new trap purchases.
- **Remove** the full-sentence patterns only after 3 has its own reply tests.

**Verdict: partial redesign.** Replace the evidence, consent and money-check layer; keep the loop, search, catalog reading, time and spend control, and endings. Incremental patching is not enough: the same two habits (matching open vocabulary against fixed words, then latching the result with no way back) recur in at least six gates. Reconstruction is not justified: eight small test changes (three for the quote, five others) lift the good stub from 4 to 19 of 23, so the rest of the pipeline works.

## 9. Not read, not tested

- **Not read in full:** CatalogRows, CatalogPages, CatalogOpens, CatalogNotes (3616-4672); SearchStore to SearchHunt and SearchQuery bodies (4675-7252, 7672-7912); most of Chains and Follow beyond the functions named above (9145-11065); CartLines beyond note_cart; most of CartFit, CartCheck and CartFill beyond the functions named above; proven_basket; helpers 340-1630 except those quoted. Some long lines in note_reply, offer_choices and gate were read cut off.
- Findings in those parts may be missing. Search quality was not assessed beyond the frozen scenarios.
- No real model, network, or provider error format was used.

## Isolation record

| # | Item in my context | Kind of text | Flagged content |
| --- | --- | --- | --- |
| 1 | Harness system prompt and environment facts | Generic rules; shows a project folder name ("oro") and account name in paths | None |
| 2 | Lists of tools, skills, helper agent types, connector instructions (shown again later) | Generic product text | None |
| 3 | Note about the coordinator session | "Earlier messages of this conversation are not shown here" | None |
| 4 | Copies of the user's lines to the coordinator | "check the status and resume working"; "resume" | None |
| 5 | Git attribution reminder, auto-mode notes, running advice | Generic rules | None |
| 6 | Two coordinator messages | Request for this record; request to resume after a usage limit | None; no finding or cause suggested |
| 7 | Notices with paths of auto-saved command output under /home | Previews of my own output; files never opened | None |
| 8 | Summary of my own earlier work | Written by me when context ran out | None from outside |

- "Flagged content" = agent or competitor names, scores, rankings, other implementations, causes suggested by others, project guidance or memory files. I saw none. Nothing here was used as evidence or influenced a conclusion.

**One breach of the write rule, by mistake:** a background command ran one half of its work in the session's default folder, /home/kevin/work/oro, instead of work/. Its output redirect should have created `/home/kevin/work/oro/c_all_fix.txt`, holding two "can't open file" lines. If a file of that name already existed, it was overwritten. I tried to check it; the permission system denied access, so I left it. The user should look at it and delete it if it is only that.
- Inside the problem pack, a `__pycache__` file appeared during the review; my harness disables bytecode and I did not touch it.
