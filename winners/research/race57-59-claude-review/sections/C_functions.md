## Appendix C. Function maps and reverse indexes

Taken from the frozen reviews. Line numbers refer to the reviewed source files. RC numbers are the root causes of the same family; they are not comparable across families.

### C.1 fork_2 v73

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

### C.2 fork_5 v38

| Capability | Function (line) | Callers (by name, from the AST index) | Reads | Writes / effect | Findings |
|---|---|---|---|---|---|
| Parse request, roles | `read_request` (2676) | `Loom.run` | request, tools | `items`, `roles`, `brief` | RC1 |
| Ending map | `split_ends` (2780), `closing_pair` (2721), `terminal_signal` (2713), `ending_modes` (2870), `choice_pair` (2835) | `Request.read_request` | tool names, descriptions, enums, brief | `buy_args`, `refuse_args`, `unassigned_end` | RC1 |
| Ending arguments | `ending_args` (14417), `order_args` (13897) | `CartFill.order_args`, `CartGate.recover_notice`, `Ending.can_refuse`, `Ending.decline_now` | `unassigned_end`, brief | arguments or None | RC1 |
| Last check before an ending | `act` (2184), `dispatch_issue` (2141) | `Runtime.act` | roles, cart view, gate state | veto text, `dispatch_hold` | RC1, RC2, RC3 |
| Cart belief | `note_cart` (12522), `read_basket` (10900), `order_view` (11011) | `CartFill.cart_writes`, `CartLines.run_count_calls`, `CartLines.set_cart`, `Ending.last_line_fix`, `Loom.cart_learned` | cart reply, `rows` | `cart_lines`, `recent_cart`, `cart_uncertain` | RC2 |
| Basket validity | `basket_issue` (11296) | `CartGate.approval_context`, `CartGate.gate`, `CartGate.verify_echo`, `Runtime.dispatch_issue` | order view, items, shelves | veto reason | RC3 |
| Requirement match | `states_needs` (13146), `stated_fit` (13095) | `CartFill.proven_basket`, `CartFill.swap_fits`, `CartFit.stated_fit`, `CartFit.value_fit`, `CartGate.basket_issue`, `CartGate.property_conflict` and 5 more | full records, `musts`, `told` | True/False | RC3 |
| Questions | `ready_to_ask` (7808), `message_width` (8215), `last_width` (8242), `ask_next` (8164), `send` (8467), `late_question` (7866) | `Interview.ask_late`, `Interview.question_rounds` | steps, messages, lanes | shopper message, `told` | RC4 |
| Approval | `gate` (11862), `gate_step` (11944), `consent_question` (11558), `affirmative` (11510), `quote_matches` (11520), `keep_receipt` (11650) | `CartGate.gate_message`, `CartGate.keep_receipt`, `CartGate.simple_permission`, `Runtime.act` | process steps, record, total | `receipts`, `gate_ok`, `order_paused` | RC5 |
| Forced ending | `finish` (14447), `last_resort` (14519), `proven_basket` (13857), `decline_now` (14533) | `Ending.finish` | cart, gate result | buy or decline | RC2-RC5, S1, S2 |
| Spend control | `request_quote` (1805), `settle_request` (1891) | `Runtime.account` | usage, HTTP status | `billed`, `unknown` | S1 |
| Result shape | `read_shape` (3878) | `CatalogPages.paging`, `CatalogRows.know_prices`, `SearchDepth.category_read`, `SearchOpening.last_page_first`, `SearchStore.judge_store`, `SearchStore.single_moves` and 1 more | sample reply | `price_key`, `stock_key`, paging | S3 |

Reverse index: `split_ends`, `ending_modes`, `choice_pair`, `terminal_signal`, `run` -> RC1. `note_cart`, `act` -> RC2. `states_needs`, `basket_issue` -> RC3. `message_width`, `last_width`, `ask_next`, `send`, `late_question` -> RC4. `consent_question`, `affirmative`, `keep_receipt` -> RC5. `settle_request` -> S1. `turns`, `finish`, `decline_now` -> S2. `read_shape` -> S3. `audit` -> S4.

S1: failed calls booked at full price. S2: refusal as the fallback. S3: wrong price key. S4: late audit call.

### C.3 fork_4 v58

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
| `ready_to_ask` 7637, `interview` 7694, `late_question` 7732, `hr_turn_entry` 17391 (called from `call_reply` 17369) | RC3a |
| `list_now` 7880/14057, `next_ask` 7919 | RC3b |
| `issue` 2024, `account` 2069 | RC4 |
| `basket_ok` 11542, `basket_ready` 11588 | RC5 |
| `basket_ok` currency test 11517-11522 | secondary finding S1 |
| `hr_hold_check`, `gate` | secondary finding S2 |
| `turns` idle rule 13783 | secondary finding S3 |
| `read_process` / `check_duties` | secondary finding S4 |
| `rescue_plan` 12710 | secondary finding S5 |

S1: currency names. S2: the veto ignores stated needs. S3: idle rule. S4: the approval duty depends on the brief. S5: one-store field names.
