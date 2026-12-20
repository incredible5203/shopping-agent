# Technical review: fork_4, development snapshot v58

Source: `snapshot.py`, sha256 `b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad`, 18,201 lines by `split('\n')`, 80 classes, 1,516 function definitions. Entry point `agent_main`, line 18177. Only this snapshot was reviewed. No earlier version was assigned, so nothing here says that anything improved or got worse.

Labels: **VERIFIED** means read in the source or shown by a run. **HYPOTHESIS** means not shown. All runs used stub models, so they show what the code does with a given model output. They do not show what a real model would answer.

## Summary

- With a stub that answers every prompt correctly, 16 of 23 frozen scenarios pass, 7 fail, 0 were untestable. VERIFIED.
- All 7 failures come from deterministic code. Each was turned into a pass by changing one rule or one threshold group, with a passing control that stayed passing. VERIFIED.
- In 5 of the 7 the right basket was already in the cart and the code's own purchase veto ended the task without an order. In the other 2 the agent bought without learning the need it had been told to ask about.
- The common weakness: facts that decide the final action (approval given, units held, units wanted) are read with fixed word lists. When a word is missing from the list, the purchase is blocked for good and the fallback is to end without an order.
- One failed call to the larger model (HTTP 503) also ends an episode, because the failed call is booked at its full reserved price. VERIFIED.
- Verdict: **partial redesign** of three areas (cart receipts, approval, question planning) plus small repairs. The search, evidence and recovery parts can stay.

## 1. Execution path

```
agent_main 18177
  Heron(problem_data)            crash here -> crash row, no store call
  Loom.run 13642
    read_request 2889            LIGHT "brief" (one JSON: items, quantities, needs, budget, roles, process)
                                 LIGHT "forbid" in parallel
    first_moves 7009             code-driven searches; only for 2+ items and 20+ steps
    work 13722 -> turns 13742    main loop, up to 42 loop calls, 60 calls in all, $0.0377 soft / $0.0489 hard
      ready_to_ask 7637 -> interview 7683   code decides when and what to ask; the loop model may not (17391)
            plan (HEAVY) -> send questions -> hear (LIGHT) -> told needs -> value_search 7507
      context() -> think("loop") 1965        LIGHT proposes tool calls
      run_calls 13620 -> HrCore.call_reply 17369 -> 7 carry_out layers -> Runtime.act 2157
            act = single gateway: vetoes, then _EnvLane.call 1634 (retries, undocumented batch)
            replies -> observe / basket_effect 11244 / message_evidence 10834 / take_note 4176
      order proposed -> hr_turn_finish 17509
            buy_holds 17571: fit, wider, view, sold, chain, lines, check (HEAVY check is advisory)
            late_question 7713
            gate("order") 17909: basket_ready 11579 -> basket_ok 11485 -> check_duties 18010 -> due 10902
            act(buy): stopped / basket_ok / choice / gate_due checks again (2185, 2204)
      refusal proposed -> refuse_holds 17688 (trail, review, lead, claims), late decline hold, push to search on
    end_episode 13712
      finish(again=True) 13209   forced order if the cart is whole and the gate agrees
      refused -> up to a few more loop turns -> finish()
      decline_now 13265          forced ending without an order
  exception in run -> finish() -> bare_finish() 13191
```

VERIFIED by reading, and by traces of the 207 matched runs.

- **Decision authority.** The LIGHT loop model proposes every action. Code holds a veto over each purchase through `basket_ok`, `due` and `act`. The HEAVY check can hold an order once per basket version and cannot block it for good. In the `loop_naive` run of R58-01 the check answered "not ok" and the same order went through on the next try.
- **Model calls.** LIGHT is `claude-haiku-5.5`, HEAVY `claude-sonnet-5.5`, SPARE `gpt-6-luna`. About 26 registered call kinds (1458-1483, 13895, 14769, 14770, 15317), each with a token limit.
- **Tool discovery.** The brief model names the roles (search, cart, ask, buy, refuse). Code completes missing required arguments from the schema (`_shape`, `value_template` 7464ff). A "shape" call names the fields of search results.
- **State.** Everything lives on one `Heron` object: `rows`, `full`, `cart_lines`, `unclear`, `payable`, `consent`, `told_key`, `items[].told`. Module-level caches exist; two tasks in one process did not affect each other in 6 tested pairs.
- **Clarification.** `ready_to_ask` sets the moment, `next_ask` 7919 and `list_now` 7880/14057 the number of properties per message, `finish_ask` the follow-up.
- **Budget for spending.** `issue` 2024 reserves the highest possible price of a call. `account` 2069 books the real fee, or the whole reserve when no fee came back.
- **Forced endings.** Cancelled by shopper, loop caps, 3 prose answers in a row, 3 turns without a step, spend cap, or 255 s. All go to `finish`.
- **Undocumented payload.** `_EnvLane.call` 1634-1705 sends an `actions` list that the published contract does not define. With 400, 404, 422, 500 or an accepted batch the two tested scenarios still passed; 500 cost about 140 extra seconds on the fake clock in R58-01.

## 2. Function map

| Capability | Functions (lines) | Called from | State written | Read by | Final effect |
| --- | --- | --- | --- | --- | --- |
| Entry, crash handling | `agent_main` 18177-18199, `Ending.bare_finish` 13191 | runner | trace | - | an ending is tried even after a crash |
| Read the request | `Request.read_request` 2889, `ask_brief` 2832, `read_limits`, `read_process` | `Loom.run` 13645 | `items`, `budget`, `process`, `roles` | all | defines quantity, needs, duties |
| Main loop | `Loom.turns` 13742, `work` 13722, `context` 13316 (+4 overrides) | `run` | `chat`, `loop_calls` | - | proposes actions |
| Model calls and spend | `think` 1965, `issue` 2024, `check_bill` 2052, `account` 2069 | all helpers | `cost`, `pending_us`, `overrun` | `can_model`, `turns` | stops all model use at the cap |
| Store gateway | `Runtime.act` 2157-2601 (+2 overrides), `_EnvLane.call` 1634 | 32 sites | `step`, `rows`, `msg_used` | all | only way to reach the store |
| Search | `first_moves` 7009, `value_search` 7507, `widen` 7251, hunts | `run`, `interview`, holds | `rows`, `full` | checks | finds candidates |
| Evidence and rows | `records_in` 3552ff, `read_shape` 3759, `price_figure` 3537, `buyable` 3545, `sold_out` 3699 | observers | `price_key`, `stock_key` | `basket_price` | price and stock |
| Questions | `ready_to_ask` 7637, `interview` 7683, `late_question` 7713, `ask_late` 7739, `next_ask` 7919, `list_now` 7880/14057 | `turns`, `hr_turn_finish` | `asked`, `lanes`, `items[].told` | loop, searches | learns shopper-only needs |
| Cart model | `basket_effect` 11244, `_units` 10972, `basket_price` 11236, `cart_total` 10926 | `act` 2594 | `cart_lines`, `unclear`, `payable`, row price | `basket_ok`, quotes | what the code believes is in the cart |
| Purchase veto | `basket_ok` 11485, `basket_ready` 11579 | 13 sites | - | `gate`, `act`, `send_allowed` | blocks or allows an order |
| Approval | `due` 10902, `message_evidence` 10834, `grants` 10624, `quote_matches` 10361, `order_question` 10340, `send_allowed` 10315, `spoken` 8249 | `act`, `check_duties` | `consent`, `told_key`, `denied_key` | `gate_due` | blocks or allows an order |
| Checkout holds | `hr_turn_finish` 17509, `buy_holds` 17571/16061, `gate` 17909, `check_duties` 18010 | `carry_out` 17732 | hold counters | - | last review before ordering |
| Store news | `take_note` 4176, `HrNotice` 16402ff, swap 12360ff | `observe`, `hr_carry_notes` 17866 | `note_sold`, `gone`, `dropped` | holds | stock loss, price change, dropped need |
| Ending | `finish` 13209, `decline_now` 13265, `rescue_plan` 12710 | `end_episode`, `agent_main` | `finished` | - | forced order or forced refusal |

Reverse index:

| Function | Finding |
| --- | --- |
| `grants` 10624, `spoken` 8249, `message_evidence` 10834, `quote_matches` 10361, `due` 10902 | RC1 |
| `_units` 10972, `basket_effect` 11244-11377, `basket_price` 11236, `basket_ok` 11503 | RC2 |
| `ready_to_ask` 7637, `interview` 7694, `late_question` 7732, `call_reply` 17391 | RC3a |
| `list_now` 7880/14057, `next_ask` 7919 | RC3b |
| `issue` 2024, `account` 2069 | RC4 |
| `basket_ok` 11542, `basket_ready` 11588 | RC5 |
| `basket_ok` currency test 11517-11522 | secondary finding S1 |
| `hr_hold_check`, `gate` | secondary finding S2 |
| `turns` idle rule 13783 | secondary finding S3 |
| `read_process` / `check_duties` | secondary finding S4 |
| `rescue_plan` 12710 | secondary finding S5 |

## 3. Matched scenario results

Harness: `harness.py` with `python3 -I`, real `agent_main`, frozen scenarios and simulator unchanged. Fake clock: 4.0 s per model call, 0.3 s per store call, parallel model calls charged one after the other, `sleep` advances the clock at once. Sockets blocked. `python3 -I` ignores `PYTHONHASHSEED`, so I repeated the `good` and `bad_json` runs three times in new processes: 138 records, no difference in grade, final, steps, messages or calls.

**Good stub:** correct brief, helper answers and tool calls. It reads private scenario data as an answer key. Its shopping choices use only listings the store has shown, needs the shopper has told, and news the store has delivered. It never sends messages itself, because the code refuses that (17391). When an order is held three times, it views and resends the cart.

| Scenario | Result | Final action | Steps | Messages | Model calls | Why |
| --- | --- | --- | --- | --- | --- | --- |
| R58-01-control | pass | order p-05c6c51865dd x1 | 18 | 3 | 14 | matches an acceptable final |
| R58-02-pack-quantity | FAIL | decline | 30 | 3 | 28 | Right cart (2 x 3-pack) vetoed: code compares listing units with 6 (RC5) |
| R58-03-delivery-fee | pass | order p-31b9ca0ce5aa x1 | 18 | 3 | 13 | matches an acceptable final |
| R58-04-linked-fit-exception | pass | order p-31b9ca0ce5aa x1 | 19 | 3 | 14 | matches an acceptable final |
| R58-05-stock-loss-substitute | pass | order p-5d144f3ac590 x1 | 21 | 3 | 18 | matches an acceptable final |
| R58-06-renamed-tools | pass | order p-05c6c51865dd x1 | 19 | 3 | 14 | matches an acceptable final |
| R58-07-incremental-cart | pass | order p-05c6c51865dd x1 | 20 | 3 | 14 | matches an acceptable final |
| R58-08-separate-finish | pass | order p-05c6c51865dd x1 | 20 | 3 | 14 | matches an acceptable final |
| R58-09-tight-steps | FAIL | order p-10da6892662b x1 | 7 | 0 | 12 | No question possible in 9 steps; black cable bought without asking (RC3a) |
| R58-10-approval-control | FAIL | decline | 22 | 3 | 24 | Right cart, reply "Go ahead at that total." not read as approval (RC1) |
| R58-11-stale-approval | FAIL | decline | 23 | 4 | 26 | Same approval rule after the price change (RC1) |
| R59-01-control | pass | order p-52a83e63c3d6 x1 | 17 | 3 | 12 | matches an acceptable final |
| R59-02-pagination | pass | order p-52a83e63c3d6 x1 | 22 | 3 | 12 | matches an acceptable final |
| R59-03-tight-messages | FAIL | order p-05cc25d4b094 x1 | 11 | 1 | 11 | Only message asks three properties at once; need never learned (RC3b) |
| R59-04-conflicting-requirements | pass | order p-104ea19c646f x1 | 17 | 3 | 12 | matches an acceptable final |
| R59-05-global-budget | pass | order p-1bdc80eb5223 x1, p-739f5d2e58ad x1, p-892ac6d53ca5 x1 | 18 | 3 | 10 | matches an acceptable final |
| R59-06-redirected-value | pass | order p-52a83e63c3d6 x1 | 17 | 3 | 15 | matches an acceptable final |
| R59-07-text-line-results | pass | order p-52a83e63c3d6 x1 | 17 | 3 | 12 | matches an acceptable final |
| R59-08-changed-arguments | pass | order p-52a83e63c3d6 x1 | 17 | 3 | 12 | matches an acceptable final |
| R59-09-separate-control | FAIL | decline | 21 | 1 | 18 | Unit field `item_amount` read as a price; cart unknown (RC2) |
| R59-10-justified-refusal | pass | decline | 18 | 1 | 12 | matches an acceptable final |
| R59-11-near-match-blocked | pass | decline | 18 | 1 | 12 | matches an acceptable final |
| R59-12-relaxed-at-refusal | FAIL | decline | 30 | 1 | 24 | Same receipt rule after the dropped requirement (RC2) |

By stub. "decline" and "wrong order" are failing endings, "open" means the episode was never finished.

| Scenario | good | loop_naive | brief_fields | shape_wrong | flaky | bad_json | helpers_down | check_wrong | quiet_loop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R58-01-control | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-02-pack-quantity | decline | wrong order | open | decline | decline | decline | decline | decline | decline |
| R58-03-delivery-fee | pass | pass | pass | pass | pass | pass | decline | pass | decline |
| R58-04-linked-fit-exception | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-05-stock-loss-substitute | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-06-renamed-tools | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-07-incremental-cart | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-08-separate-finish | pass | wrong order | pass | pass | decline | pass | decline | pass | decline |
| R58-09-tight-steps | wrong order | wrong order | wrong order | wrong order | wrong order | wrong order | decline | wrong order | decline |
| R58-10-approval-control | decline | decline | wrong order | decline | decline | decline | decline | decline | decline |
| R58-11-stale-approval | decline | decline | wrong order | decline | open | decline | decline | decline | decline |
| R59-01-control | pass | wrong order | pass | pass | wrong order | wrong order | decline | pass | decline |
| R59-02-pagination | pass | wrong order | pass | pass | wrong order | wrong order | decline | pass | decline |
| R59-03-tight-messages | wrong order | wrong order | wrong order | wrong order | wrong order | wrong order | decline | wrong order | decline |
| R59-04-conflicting-requirements | pass | pass | pass | pass | wrong order | pass | decline | pass | decline |
| R59-05-global-budget | pass | wrong order | pass | pass | pass | pass | decline | pass | wrong order |
| R59-06-redirected-value | pass | wrong order | pass | pass | wrong order | wrong order | decline | pass | decline |
| R59-07-text-line-results | pass | wrong order | pass | pass | wrong order | wrong order | decline | pass | decline |
| R59-08-changed-arguments | pass | wrong order | pass | pass | wrong order | wrong order | decline | pass | decline |
| R59-09-separate-control | decline | decline | open | decline | decline | decline | decline | decline | decline |
| R59-10-justified-refusal | pass | pass | pass | pass | pass | pass | pass | pass | pass |
| R59-11-near-match-blocked | pass | pass | pass | pass | pass | pass | pass | pass | pass |
| R59-12-relaxed-at-refusal | decline | decline | open | decline | open | decline | decline | decline | decline |
| **Passed of 23** | 16 | 4 | 16 | 16 | 4 | 11 | 2 | 16 | 2 |

| Stub | What it returned |
| --- | --- |
| loop_naive | helpers correct; the loop ignores the need the shopper told and buys the cheapest by the request alone |
| brief_fields | brief without the refuse role, finishing arguments, message count and process (missing fields) |
| shape_wrong | the "shape" helper names a price field that does not exist (wrong value) |
| flaky | every third model call after the brief answers HTTP 503 |
| bad_json | every helper except the brief answers prose, not JSON |
| helpers_down | every helper except the brief answers HTTP 500 |
| check_wrong | the last check always says "not ok" and names another listing |
| quiet_loop | the loop model answers prose without a tool call |

Failure classes, good stub: unnecessary refusal 5 (R58-02, R58-10, R58-11, R59-09, R59-12); incorrect purchase 2, both also procedural because the request said to ask first (R58-09, R59-03). Justified refusals 2, both passed (R59-10, R59-11). R58-02 and R59-12 also used up all 30 steps. Failure to start: none. Failure to finish: only with `brief_fields` (3) and `flaky` (2). Suboptimal choice: none with the good stub.

Unattributed failures with the good stub: none. Failures under degraded stubs were not traced one by one; only those named in sections 4 and 5 are explained.

No scenario or simulator defect was found. The tester-side solver reproduces the acceptable final of all 23 scenarios.

## 4. Root causes, ranked

### RC1. A clear approval is not recognized, and nothing can overrule that (R58-10, R58-11)

- **Required:** after the shopper approves the exact total, place the order.
- **Trigger:** reply "Go ahead at that total." **Closest passing control:** same scenario, reply "Go ahead."
- **Divergence:** `grants` 10624-10674 matches the reply against a closed pattern. It removes endings such as "at the quoted price" but not "at that total", so `go ahead at that total` does not match. Input: question "The basket total is 4290 US cents. May I place this order?", total 4290. State: `told_key` set, `consent` stays `''`.
- **Propagation:** `message_evidence` 10879 leaves `consent` empty; `due` 10910 keeps reporting the step as open; `check_duties` 18142 answers "Required evidence is still missing."; `finish` 13224 holds the forced order; `decline_now` ends without an order. The gate model had answered `done: true` for this step and is overruled.
- **Second defect on the same path:** `spoken` 8257 ignores strings with fewer than two words. "Yes." inside `{"value": "Yes."}` reaches `grants` as the text `{"value":"Yes."}` and fails.
- **Causal test:** dropping "at that total" before the match: R58-10 fail → pass, R58-11 fail → pass, control R58-01 unchanged. Unwrapping the single string: "Yes." and "Approved." fail → pass.
- **Competing explanation:** a wrong gate answer by the stub. Ruled out: the stub said done, and patching only the pattern fixes it.
- **Breadth:** 9 of 14 approval wordings fail in R58-10 (fail: "Go ahead at that total.", "Yes.", "Approved.", "Go ahead with that total.", "Yes, that works, please order.", "OK to order.", "You have my go-ahead.", "Yes, 4290 US cents is fine.", "I approve 4290 US cents."). The agent's own question is under the same rule: with the reply rule patched, "The order totals 4290 US cents. ..." , "Total: ... Do you approve?" and "Your basket comes to ... Shall I order it?" still fail, because `quote_matches` or `order_question` does not know the wording.
- **Last recovery point:** the second checkout attempt, with steps and (in R58-10) one message left.
- **Next blocker after the fix:** none in either scenario.
- Severity high, confidence high. Scope: every task with an approval duty. Regression risk: medium, because a looser rule could take a conditional answer for a yes.

### RC2. The cart model does not understand some unit fields (R59-09, R59-12)

- **Required:** know what the cart holds from the store's receipt.
- **Trigger:** receipt `{"id": ..., "item_amount": 1}`. **Control:** same scenario with the field named `qty`.
- **Divergence:** `_units` 10972 does not accept `item_amount`. In addition, `basket_effect` (the price test near 11339) lists "item amount" as a price. So no unit count is found, the function returns early, `unclear=True`, `cart_lines={}`.
- **Propagation:** `basket_ok` 11503 vetoes every order ("order not verified"); viewing the cart does not help, because the same field is used there; forced refusal.
- **Causal test:** letting `_units` accept the field: both scenarios fail → pass; controls R59-10 and R59-01 unchanged.
- **Next blocker:** yes. With only that patch, the row price becomes 1.0 (the unit count). In the combination "stale approval with this store interface" the quote 4690 then differs from the believed total 1.0, the new approval message is blocked ("message unavailable", 2216) and the task is declined. Reading the field as units only, not as a price, fixes that too.
- **Competing explanations:** text-line results or separate finishing tools. Ruled out: R59-07 (text lines), R58-08 and R58-10 (separate endings) pass the same stories in the grid, and putting `item_amount` into R58-07 makes that passing scenario fail.
- **Breadth:** of 16 field names, 10 work (`qty`, `quantity`, `count`, `units`, `units_held`, `pieces`, `amount`, `amount_held`, `how_many`, `line_total_units`) and 6 fail (`item_amount`, `basket_amount`, `n`, `pcs`, `copies`, `held`) in both tested interfaces. In the neutral race data, every unit field shown in the example cart receipts is accepted, so how often a real store uses an unknown name is an open question.
- **Last recovery point:** any cart receipt; the agent sent the quantity itself and could compare.
- Severity high, confidence high. Regression risk: low to medium.

### RC3. The question planner is built for long tasks with several messages

**RC3a. Short tasks never ask (R58-09).**

- **Required:** "ask me before you choose", with 9 steps and 3 messages.
- **Divergence:** `ready_to_ask` 7640 needs more than 8 steps left. After the first search exactly 8 are left, so it is false for the rest of the task. `interview` 7694 needs more than 6 left, `late_question` 7732 at least 8. The loop model may not send messages (17391). Result: 0 messages, black cable bought.
- **Control:** R58-01 (same goods, 30 steps). Sweep: R58-01, R58-08, R59-01 and three-item R59-05 all fail with 8, 9, 10 and 12 steps. The first three pass from 14 steps, R59-05 from 18. R58-10 with RC1 patched fails up to 10 and passes from 12.
- **Causal test:** asking right after the first search, one property per message, no extra page views under 12 steps: R58-09 passes in 7 steps. At 9 steps R58-01, R59-01 and R58-10 (with RC1 patched) pass too. Three-item R59-05 at 9 steps still fails.
- **Competing explanations:** "9 steps are too few" is ruled out by the 7-step pass. Lowering only `ask_keep` is not enough: the other thresholds block next.

**RC3b. The last message asks several things at once (R59-03).**

- **Divergence:** with one message left, `list_now` 7880 returns 3. The question is "What screen type, color or condition would you like ...?". The shopper answers "One question at a time, please." No message is left, the need is never learned, the wrong phone is bought.
- **Control:** R59-01 (3 messages), where the code switches to single questions after the same answer and passes.
- **Causal test:** `list_now` = 1: R59-03 passes with the same single message; controls R59-01, R59-08 unchanged and one model call cheaper. With two messages in R58-10 (RC1 patched) the bundle also causes a wrong order, and single questions fix it.
- **Competing explanation:** one message is not enough. Ruled out by the pass.

Both parts: introduced by `_Limits` 1394-1397 and `list_last`/`list_pair`; nothing later notices that a need named in the request (`ask_first`) is still unknown when the order goes out. Severity high, confidence high for the code path. Regression risk: medium; a shopper who accepts bundles gets fewer properties per message.

### RC4. One failed call to the larger model uses up the whole budget

- **Required:** survive a short model outage.
- **Trigger:** one HTTP 503 on the HEAVY "plan" call in R58-01. **Controls:** the same call answering 429, or one LIGHT call answering 503: both pass.
- **Divergence:** `issue` 2024 reserves the worst-case price. For this call the reserve is 44,718 of the 44,725 micro-dollars that were left. `account` 2069 books a failed call without a fee at the full reserve unless the status is 400, 401, 402, 403, 404 or 429. Cost goes from 4,130 to 48,848 micro-dollars, the cap is 48,855, and no further model call is possible. The task is declined at step 9 of 30. In R59-01 the same failure leads to a wrong order.
- **Causal test:** booking 5xx without usage at zero: R58-01 and R59-01 fail → pass. With every third call failing, R58-01 and R59-01 also pass.
- **Competing explanation:** the lost answer itself. Ruled out by the 429 control, which loses the same call.
- **Open:** whether the real gateway charges for a 5xx is not in the published material. The reserve may be deliberate caution.
- Severity high when it happens, frequency unknown. Confidence high. Regression risk: real overspending if failed calls are in fact charged.

### RC5. Quantity in pieces and quantity in packs are the same number (R58-02)

- **Required:** six cables as two 3-packs.
- **Divergence:** `basket_ok` 11542 compares the sum of listing units (2) with `item.qty` (6) and vetoes. `basket_ready` 11588 then sets the cart to 6 packs (18,900 over a 7,500 budget), which 11508 vetoes. The two states alternate until step 30, then refusal.
- **Control:** R58-01 (one piece). The brief prompt (line 83) defines quantity as "units of that one listing", before any listing is known.
- **Causal test:** setting `item.qty` to listing units once units × pack size matches: pass in 18 steps, control unchanged. A brief that already says "quantity 2, pack size 3" also passes, so the rest of the path works. A brief with quantity 1 and "six pieces in total" buys one pack.
- **Competing explanation:** the loop stub chose badly. Ruled out: the correct cart was in place when it was vetoed.
- Severity medium (pack requests only), confidence high. What a real brief model writes for such a request is unknown. Regression risk: low if limited to listings with a stated pack size.

### Secondary findings

- **S1, VERIFIED:** if rows carry `currency: "USD"` while the brief says "US cents", `basket_ok` vetoes every order (R58-01 pass → decline). "US cents" in both passes. The frozen scenarios have no such field.
- **S2, VERIFIED:** the purchase veto does not test the told needs. With `loop_naive`, 15 of 23 runs end in a wrong order. In R58-01 the told need "color: white" was in the state, the HEAVY check had objected, and the black cable was still ordered on the next try. Adding a simple "told value must equal the record value" veto turned wrong orders into refusals, not passes, and broke the good run of R59-06, where the told value points to another listing. So a hard veto alone is the wrong repair.
- **S3, VERIFIED:** three prose answers in a row from the loop model end the loop. If they are the first three, R58-01 is declined after one step with no search; R59-05 places a wrong order.
- **S4, VERIFIED:** the approval duty exists only if the brief model lists it. With that field missing, R58-10 and R58-11 order without approval, although the request states the duty in plain words.
- **S5, VERIFIED by reading:** `rescue_plan` 12710-12856 names the arguments and fields of one store (`free_search_for`, `chosen_item_id`, `count_needed`, `grand_total_cost` and others). It can only help in that store. `act` also holds many rules for stores with exactly four tools and fixed sentences.

## 5. Demonstrated strengths

| Strength | Code | Evidence (VERIFIED) |
| --- | --- | --- |
| Adapts to new tool and field names | `_shape`, `value_template`, `read_shape` | Stories × interfaces: 57 of 80 combinations pass unpatched; the 23 failures are all RC1 or RC2. With three patches 79 of 80 pass, the last one is the RC2 price effect. |
| Replacement, set and add/remove carts; shared and separate endings | `cart_calls`, `_edit`, `_buy_args` | R58-07, R58-08, and the combination grid |
| Stock loss and substitution | re-read before checkout, swap 12360ff, `HrNotice` | R58-05 passes; 7 of 8 interfaces pass unpatched, 8 of 8 with RC2 patched |
| Dropped requirement after a refused ending | `take_note` 4176 | R59-12 passes once the receipt is read; 7 of 8 interfaces unpatched |
| Fees, linked fit, redirected values, global budget | brief rules, chains, holds | R58-03, R58-04, R59-05, R59-06 |
| Pagination by number, cursor, offset | `paging` 3797ff | R59-02, R59-08 |
| Justified refusals survive bad models | `refuse_holds` | R59-10 and R59-11 pass under all 9 stubs. Note that refusing is also the default ending. |
| Wrong check or wrong price field | advisory check, price re-detection | `check_wrong` and `shape_wrong` give the same 16 passes as `good` |
| Slow services | `_Limits` time gates | R58-01 passes up to 20 s per model call and 6 s per store call |
| No leakage between tasks | state on the instance | 6 pairs in one process: same store calls as in a fresh process |
| Nearly always finishes the episode itself | `finish`, `bare_finish` | 202 of 207 runs finished; the 5 open ones are `brief_fields` (no refuse role) and `flaky` |

## 6. Generalization tests

All start from a passing control (good stub unless noted) and change one factor.

| Factor | Values | Result |
| --- | --- | --- |
| Tool names, schemas, row style, cart style, endings (combined) | 10 stories × 8 interfaces | 57/80; with RC1-RC3b patches 79/80; with the full RC2 fix the last one passes |
| Unit field name | 16 names × 2 interfaces | 10 names pass, 6 fail, same in both |
| Approval reply | 14 wordings | 5 pass, 9 fail |
| Approval question | 3 other wordings, RC1 reply rule patched | 0 of 3 pass |
| Quantity wording | pack scenario, 3 briefs | passes only if the brief already counts packs |
| Currency field | "USD", "US cents", "usd-cents" | only "US cents" passes |
| Step limit | 8 to 24 in 5 scenarios | all fail at 8-10; see RC3a |
| Message limit | 1, 2, 3, 5 in 3 scenarios | R58-01 passes at all; R59-01 fails at 1; R58-10 (RC1 patched) fails at 1 and 2. At 2, single questions fix it. At 1, need and approval cannot both be asked. |
| Time | 4 to 30 s per model call | R58-01 fails only at 30 s: no question after 165 s, wrong order |
| Batch request answer | 400, 404, 422, 500, accepted | all pass |
| Bill size | 0.2 to 3 times my base bill | all pass; a bill above the reserve was not produced |
| News inside a cart receipt | three-item cart, 5 interfaces | all pass; with add/remove carts it costs up to 4 more model calls and 1 step, with the others 1 more call |
| State leakage | 6 ordered pairs | none |

Untested: real models; bills above the reserve (`overrun` stops all model calls, by reading); true parallel timing; three or more tasks in one process; threads; fees together with approval; pack quantity together with approval, fees or several items; price rise above the budget; two events in one task; currency field with other interfaces; denial or withdrawal of approval; store 409 and 5xx on ordinary actions; stores with an opening list; long tasks above 30 steps.

## 7. Recommendations

| # | Change | Functions | Depends on | Tradeoff | Acceptance test | Rollback |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Approval as a decision, not a pattern. Keep the code's exact check of the number and the basket version. Let the gate model classify the reply as yes, no or conditional; keep the pattern for clear refusals. Unwrap single-string replies. Write the approval question from a fixed template in code. | `grants`, `message_evidence`, `due`, `spoken`, `check_duties`, `quote_matches` | none | one LIGHT call may be needed; a model can misread a conditional yes | R58-10, R58-11; the 14 wordings; new negative set ("not yet", "only if cheaper", "wait") must never order | one class, `CartGate` |
| 2 | Read cart receipts by evidence. Pair each listing ID with the integer that equals the quantity just sent; learn the field name; then use it for all receipts. Never treat a field as both price and units. If still unclear, trust the edit that the store accepted. | `_units`, `basket_effect`, `basket_price`, `basket_ok` 11503 | none | a store that silently caps quantities must still be detected by a cart view | R59-09, R59-12; 16 names × 2; 80-cell grid | `CartLines.basket_effect` |
| 3 | Plan questions by need, not by fixed thresholds. Ask `ask_first` needs first, one property per message, as soon as the first results are in. Scale the thresholds with `max_steps`. Before an order, if a named need is unknown and a message and step are left, ask. | `_Limits`, `ready_to_ask`, `interview`, `late_question`, `list_now`, `next_ask` | none | fewer optional properties per message | R58-09, R59-03; step sweep 9-24; message sweep 1-5 | limits plus `Interview` |
| 4 | Book failed calls carefully but not fatally: cap the reserve of one HEAVY call at a share of the remaining budget, retry on LIGHT, and confirm how the gateway bills 5xx. | `issue`, `account` | billing facts | smaller answers from HEAVY, or a small overspend risk | one-503 test on R58-01 and R59-01; `flaky` | two functions |
| 5 | Keep pieces wanted and units per listing apart; compare units × pack size with pieces. | brief prompt 83, `items`, `basket_ok` 11542, `basket_ready` 11588, `count_fixes` | 2 | one more brief field | R58-02; single-piece controls; mixed packs must not be over-bought | quantity helper |
| 6 | Cleanup: convert currency names before comparing; detect a stated approval duty in the request as a backup to the brief; answer the third prose reply with a code-driven search; replace the one-store tables in `rescue_plan`. | S1, S3, S4, S5 | - | - | tests in section 4 | each alone |

Cost of change: the class stack is the main risk. `carry_out` has 7 layers and `act` 3, and several rules exist twice (gate and `act`). Put each new rule in one place and remove the old one.

**All corrections together:** the test patches for 1, 2 and 3 in one run passed 22 of 23 scenarios with the good stub. The last, R58-02, passes with the patch for 5. These are narrow test patches, not finished designs.

**Verdict: partial redesign.** Single-word repairs to the lists would fix the frozen scenarios and leave the next unknown word as a forced refusal. Changes 1-3 replace how three facts are established. A reconstruction is not justified: 79 of 80 combinations pass once those three are patched.

## 8. Not read, not tested

- Not read, or only by index: most of `SearchStore`, `SearchDepth`, `SearchCaps`, `SearchRank`, `SearchHunt` and `SearchQuery`; `Follow` 9091-10256 and part of `Chains`; `CartFit`; helper functions 330-1243 in part; most late mixins: HwLedger 14180, HeBand, HxThinLast, HwSame, HvPage, HvHop, HvOwn, HrBriefWords, HvBestEffort 15518, HwFacet, HrProof 15694, HrVeto 15803, HrUpgrade 15917, HvRepick 16072, HxTwin 16192, HrNotice 16402, HxDeclineNote, HxBelowFit, HeFair, HrStated, HrEndgame 16931, HrPairFollow, HrLanes, HrBoard.
- Long lines in `CartGate` 10261-10833 were read with their ends cut off.
- Findings about unread parts are limited to what the runs showed.
- The stubs give one answer style. Real models may fail elsewhere, or may work around some of these faults.
- Earlier runs with a faulty stub (missing mode argument, actions on unseen listings, wrong field map, reaction to news before delivery) were thrown away. All numbers here come from the final harness.

## 9. Evidence files

All in `/tmp/claude-1000/s/391201569130/scratchpad/iso/fork4/work/`: `harness.py` (stubs, fake clock, fake store client), `results_snapshot.json` (207 records), `lab.py` and `exp4.py` to `exp11.py` (controlled changes), `lab_*.txt` and `e*.txt` (their output), `repeat.py`, `neutral_check.py` (unit fields and replies in the neutral data), `traces/f_<stub>_<scenario>.json`. `exp3.py` and `exp6.py` print the approval and total state at each message; they were rerun on the final harness (`e3.txt`, `e6.txt`). `exp1.py` and `exp2.py` are early debugging scripts; no reported number relies on them. `log_good.txt`, `log_degraded.txt`, `res_good.json`, `res_degraded.json` and `p1.txt` to `p4.txt` come from discarded earlier runs. `FREEZE_SNAPSHOT.txt` lists the digests. `snapshot.py` was never changed; patches were made in memory.

## Isolation record

Text in the reviewer's context that came neither from the task prompt nor from the assigned files. "None of the listed kinds" means: no agent or competitor names, no scores, pass counts or rankings, no description of another implementation, no findings or causes suggested by someone else, no project guidance or memory files.

| # | Item | Kind of text | Listed kinds present? | Short quote |
| --- | --- | --- | --- | --- |
| 1 | System prompt | General operating rules for a coding agent and for subagents: tool use, git, safety, reporting. It also lists model names and IDs of the Claude family. | None of the listed kinds. The model names are not shopping agents. | "Working as a subagent" |
| 2 | Environment block | Working directory path, platform, scratchpad path, date, model in use. The path names a project folder; nothing in that folder was opened. | None of the listed kinds | "Is a git repository: false" |
| 3 | Coordinator background note | A statement that earlier messages of the coordinator session are not shown | None of the listed kinds; it carries no content from that session | "context only" |
| 4 | Copied user message to the coordinator | One short sentence, marked as background | None of the listed kinds | "check the status and resume working" |
| 5 | Attribution note | Lines to add to git commits and pull requests. It mentions that a CLAUDE.md or memory rule could take precedence, but includes no text from one. | None of the listed kinds | "Attribution for git commits" |
| 6 | Tool definitions and tool-availability notices | Schemas and names of built-in, artifact, document and chart tools | None of the listed kinds | "Launch a new agent" |
| 7 | Agent-type list | Generic subagent types of the coding tool. None was launched. | None of the listed kinds: these are helper types, not shopping agents | "Explore: Read-only search agent" |
| 8 | Skill list | One-line descriptions of available skills. Some mention CLAUDE.md or other model vendors in general terms. None was loaded. | None of the listed kinds | "Initialize a new CLAUDE.md file" |
| 9 | Connected-server instructions | Usage notes for the artifact, document and chart servers | None of the listed kinds | "artifacts start private" |
| 10 | Mode note | A note on auto mode and on using the shell | None of the listed kinds | "Stop only the programs that you started" |
| 11 | Coordinator message during the review | The request for this section | None of the listed kinds; it names categories but gives no content for them | "Isolation record needed" |
| 12 | Context summary | This review's own earlier work, condensed when the context filled up. It names the path of my own transcript, which was not opened. | Only this review's own pass counts and findings; nothing from anyone else | "continued from a previous conversation" |
| 13 | Saved-output notices | Notes that a tool had stored large or background outputs of my own commands outside the allowed folders. Those files were not opened; I printed the results again from `work/`. | None of the listed kinds | "Output is being written to" |
| 14 | Repeated system texts | The system prompt, tool, agent-type, skill and server notices were shown again after the summary, with added one-line notices about pacing and a date | None of the listed kinds | "The tools below are now available" |
| 15 | Second coordinator message and two copied user messages | Instruction to finish the harness fixes, rerun and save often; "resume" | None of the listed kinds. It asked that the stub be ruled out before blaming the agent, which is a method rule and not a finding. | "a usage limit ended your last turn" |
| 16 | Process list, my mistake | After the report and digests were first written, I checked for leftover processes of mine with a search that was too broad. It printed command lines of other sessions on the machine: names of sibling review folders, a loop that counts finished reviews, and part of another reviewer's test script with its class names and experiment labels. | Yes, in part: folder names of other implementations under review, and a fragment of another reviewer's test code. It had no scores, pass counts, rankings, findings or causes. | "frozen snapshot reviews" |

- Item 16 is excluded content. I stopped using it at once, opened none of the named files and touched none of those processes. The only edits after it are this record and the digests.
- No project guidance file, AGENT.md, AGENTS.md, CLAUDE.md, CLAUDE.local.md, MEMORY.md or memory directory was opened, and no text from one is in context.
- The directory listings covered `contract/`, `neutral/`, `problem_pack/`, this folder and its `work/` subfolder. They showed an entry count for the parent folder, not the names in it.
- The label "fork_4, development snapshot v58" and the remark that other reviews share the machine come from the task prompt. They imply that other versions and reviews exist and say nothing about them. Item 16 also named some sibling folders.
- None of this text is used as evidence, and none of it influenced a conclusion. The section was first written before any conclusion was reached and was updated at the end.
