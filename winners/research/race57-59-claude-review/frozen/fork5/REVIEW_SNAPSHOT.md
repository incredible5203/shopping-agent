# Independent technical review: fork_5, development snapshot v38 (snapshot.py)

Status: COMPLETE. Every number below comes from the final version of `harness.py`. Labels: **VERIFIED** = read in the source and shown by a run; **HYPOTHESIS** = not shown.

## 0. Summary

- The unchanged source finishes **0 of 23** frozen scenarios with either stub. 15 scenarios do all the shopping and then cannot send any ending. 8 scenarios stop before the first store step.
- One function, `Request.split_ends`, causes all of this: it throws away a correct ending map. Keeping the map (one in-memory change) gives **14 of 23** with the good stub and 14 of 23 with the degraded stub.
- Of the 9 remaining failures (good stub), 8 are refusals of a feasible order and 1 is a wrong purchase. Each has a separate, tested cause in the code that checks carts, requirements and messages.
- With eight small corrections plus the ending fix, the good stub passes **23 of 23** and the degraded stub 19 of 23. The corrections were written against these same scenarios. The result shows that no further code blocker is hidden in them. It does not show how the agent would do on new tasks.
- Verdict: **partial redesign** of the ending, cart-confirmation, veto and approval layer. Keep the search, interview, note-reading and redirect code.

All model answers came from a stub. No result here is the behavior of a real model. The wording of the store's tools is the simulator's own; the official wording is not known to me.

## 1. Isolation record

Text in my context that did not come from the task prompt or the assigned files. "Flags" answers whether it contains agent or competitor names, scores, pass counts or rankings, descriptions of another implementation, findings or causes suggested by someone else, or project guidance or memory files.

| # | Item | Kind of text | Short quote | Flags |
|---|---|---|---|---|
| 1 | Background blocks copied from the coordinator session | Placeholder and two one-line user requests | "check the status and resume working" | None |
| 2 | Commit and pull request attribution reminder | Tool housekeeping | "End git commit messages with" | None |
| 3 | Command-line assistant system prompt and subagent rules | General operating instructions, with a list of general AI model names | "Working as a subagent" | No shopping agent or competitor names. It names guidance files only as a concept, with no content |
| 4 | Environment block | Folder paths, platform, date, model in use | "Primary working directory" | Shows a project path under /home, which I did not open |
| 5 | Tool definitions, connector instructions, skill and agent-type lists, mode and run-time notes | Product documentation | "Available agent types" | None about this project |
| 6 | Two coordinator messages during the work | Instructions: add this section; continue after a usage limit | "Isolation record needed" | None |
| 7 | Notices that large command output was saved under /home | Tool notices with short previews of my own assigned source | "tool-results" | None. I did not open the saved files |
| 8 | Notices that harness.py and patches.py changed on disk | Tool notices about my own edits | "was read or changed" | None |
| 9 | Request to summarize my context, and my own summary | Housekeeping; the summary is my own text and names a transcript path under /home | "continued from a previous conversation" | My own pass counts and findings only. I did not open the transcript |

- No guidance file, memory file, outside score, ranking, competitor name, description of another implementation or suggested cause is in my context.
- None of these items was used as evidence, and none influenced a conclusion.
- A listing of my own folder showed that its parent holds other folders (a count only). I did not look at them.

**Two departures from the write rule, both by accident.** (a) Python saved a bytecode cache next to `snapshot.py`, once from `harness.py` and again from `probe_ends.py`. I removed it both times, and both scripts now send caches to `work/pycache`. (b) `problem_pack/__pycache__/simstore.cpython-312.pyc` exists (04:27). It may come from my harness or from another reader of the shared pack, so I left it. No source, scenario or contract file was changed.

## 2. Method

- `harness.py` loads the source in memory with a fake proxy client, a blocked `socket.socket`, seed 7 and `PYTHONHASHSEED=0`. Store calls go to the frozen simulator. The scenarios are not modified.
- Fake clock: 0.3 s per store call, 4.0 s per model call, 0 s for the parallel `forbid` call. `time.sleep` only advances this clock. Threads run inline.
- Stub **good**: correct, well-formed helper replies. Its shopping turn moves to the right order, buys from the request alone while a hidden need is undisclosed, views the cart on the second hold in a row and rewrites it once on the third. Its approval reply uses only the amount and the record shown in the prompt.
- Stub **degraded**: same, but the first brief is not JSON, later briefs lack `ask_first` and rules, `plan` is empty, `check` returns `ok:"maybe"`, every third turn is prose, and it never reacts to a hold.
- Stub **stalled**: good helper replies, but the shopping turn never calls a tool.
- The stubs read private scenario data. The agent never receives it.
- `patches.py` holds the causal changes. Each changes one behavior in memory.

Stub defects I found and corrected before the final runs: it bought the right item without the need being disclosed; it returned a wrong price key for the text-line store; it quoted the live total in approvals; it never reacted to a held order; it repeated a refused open; it did not copy the wording of the approval step. Earlier numbers affected by them are not reported.

## 3. Execution path (VERIFIED by reading and traces)

```
agent_main (~16199) -> Loom.run (16045)
  read_request (2676): LLM `forbid` + `brief` -> items, budget, roles, buy_args/refuse_args
     split_ends (2780): rewrites the ending map
  [both endings in unassigned_end] ---------------------> RETURN, episode open, 0 steps   (16049)
  first_moves (7153): opening searches, reads
  work (16088): up to 3 restarts after a crash
     turns (16127): loop until steps, time, calls or spend run out, or 3 turns in a row have no tool call (16165)
        interview when ready_to_ask (7808) -> ask_next/send -> LLM `hear`
        LLM `loop` -> parse/reshape -> carry_out (15850)
           read/search  -> act (2184) -> proxy (up to 4 tries) -> absorb, notes
           cart edit    -> reconsider_edit (15676) -> act -> note_cart (12522)
           buy          -> late_question, check_cart, gate('order') (11862) -> act -> dispatch_issue (2141) -> basket_issue (11296)
                             veto -> "No step used ..." back to the model -> loop again
           decline      -> ending_gate, audit, decline_hold -> gate('end') -> act
  end_episode -> finish(again) (14447)
        cart whole -> gate('order') -> buy
        else last_resort (14519): proven_basket (13857) -> buy, or decline_now (14533)
        store refused -> a short second work() -> finish()
  crash outside the loop -> finish -> bare_finish (14429)
return trace
```

Forced endings: `finish`, `last_resort`, `decline_now`, `bare_finish`. Overrides of the model's choice: `reconsider_edit`, `priced_order`, `comparable_offer`, the swap functions, `fill_empty_cart`, `complete_cart`, `last_resort`.

## 4. Function map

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

## 5. Scenario results

| Source | Good stub | Degraded stub | Stalled stub | Not testable | Crashes |
|---|---|---|---|---|---|
| Unchanged | **0/23** | **0/23** | not run | 0 | 0 |
| `ends` (keep the brief's ending map) | 14/23 | 14/23 | 2/23 | 0 | 0 |
| All corrections | 23/23 | 19/23 | 2/23 | 0 | 0 |

"All corrections" = `ends, unwrap, echo, limits, packs, single, keepmsg, asksoon, floor`. Adding `grant, question, nocharge, exactfit` leaves the good and degraded counts at 23/23 and 19/23. The stalled run in that row also includes `exactfit`.

| Scenario | Unchanged, good stub: result, final, steps, messages, why | Unchanged, degraded: steps, messages | `ends` only, good: result, final, steps, messages, why | `ends` only, degraded | All corrections, good / degraded |
|---|---|---|---|---|---|
| R58-01-control | FAIL, none, 18, 3, "ambiguous ending arguments" x15 | FAIL, 16, 2 | PASS, order p-05c6c51865dd x1, 18, 3, acceptable final | PASS, order p-05c6c51865dd x1 | PASS / PASS |
| R58-02-pack-quantity | FAIL, none, 18, 3, "ambiguous ending arguments" x13 | FAIL, 16, 2 | FAIL, decline, 19, 3, "wrong total quantity" x16 | FAIL, decline | PASS / PASS |
| R58-03-delivery-fee | FAIL, none, 18, 3, "ambiguous ending arguments" x14 | FAIL, 16, 2 | PASS, order p-31b9ca0ce5aa x1, 18, 3, acceptable final | PASS, order p-31b9ca0ce5aa x1 | PASS / PASS |
| R58-04-linked-fit-exception | FAIL, none, 19, 3, "ambiguous ending arguments" x15 | FAIL, 17, 2 | PASS, order p-31b9ca0ce5aa x1, 19, 3, acceptable final | PASS, order p-31b9ca0ce5aa x1 | PASS / PASS |
| R58-05-stock-loss-substitute | FAIL, none, 20, 3, "ambiguous ending arguments" x13 | FAIL, 18, 2 | PASS, order p-5d144f3ac590 x1, 20, 3, acceptable final | PASS, order p-5d144f3ac590 x1 | PASS / PASS |
| R58-06-renamed-tools | FAIL, none, 18, 3, "ambiguous ending arguments" x14 | FAIL, 16, 2 | PASS, order p-05c6c51865dd x1, 18, 3, acceptable final | PASS, order p-05c6c51865dd x1 | PASS / PASS |
| R58-07-incremental-cart | FAIL, none, 20, 3, "ambiguous ending arguments" x12 | FAIL, 16, 2 | FAIL, decline, 21, 3, "unconfirmed cart" x17 | FAIL, decline | PASS / PASS |
| R58-08-separate-finish | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | FAIL, decline, 21, 3, "unconfirmed cart" x17 | FAIL, decline | PASS / PASS |
| R58-09-tight-steps | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | FAIL, decline, 8, 0, "unconfirmed cart" x24 | FAIL, decline | PASS / FAIL |
| R58-10-approval-control | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | PASS, order p-103b78be2e8b x1, 20, 4, acceptable final | PASS, order p-103b78be2e8b x1 | PASS / PASS |
| R58-11-stale-approval | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | FAIL, decline, 24, 4, final is not acceptable | FAIL, decline | PASS / FAIL |
| R59-01-control | FAIL, none, 19, 3, "ambiguous ending arguments" x16 | FAIL, 18, 3 | PASS, order p-52a83e63c3d6 x1, 19, 3, acceptable final | PASS, order p-52a83e63c3d6 x1 | PASS / PASS |
| R59-02-pagination | FAIL, none, 19, 3, "ambiguous ending arguments" x16 | FAIL, 18, 3 | PASS, order p-52a83e63c3d6 x1, 19, 3, acceptable final | PASS, order p-52a83e63c3d6 x1 | PASS / PASS |
| R59-03-tight-messages | FAIL, none, 15, 1, "ambiguous ending arguments" x17 | FAIL, 14, 1 | FAIL, order p-05cc25d4b094 x1, 15, 1, final is not acceptable | FAIL, order p-05cc25d4b094 x1 | PASS / FAIL |
| R59-04-conflicting-requirements | FAIL, none, 19, 3, "ambiguous ending arguments" x16 | FAIL, 18, 3 | PASS, order p-104ea19c646f x1, 19, 3, acceptable final | PASS, order p-104ea19c646f x1 | PASS / PASS |
| R59-05-global-budget | FAIL, none, 23, 3, "ambiguous ending arguments" x12 | FAIL, 17, 3 | FAIL, decline, 24, 3, "unverified item assignment" x16 | FAIL, decline | PASS / PASS |
| R59-06-redirected-value | FAIL, none, 19, 3, "ambiguous ending arguments" x12 | FAIL, 18, 3 | PASS, order p-52a83e63c3d6 x1, 19, 3, acceptable final | PASS, order p-52a83e63c3d6 x1 | PASS / PASS |
| R59-07-text-line-results | FAIL, none, 19, 3, "ambiguous ending arguments" x16 | FAIL, 18, 3 | PASS, order p-52a83e63c3d6 x1, 19, 3, acceptable final | PASS, order p-52a83e63c3d6 x1 | PASS / PASS |
| R59-08-changed-arguments | FAIL, none, 19, 3, "ambiguous ending arguments" x16 | FAIL, 18, 3 | PASS, order p-52a83e63c3d6 x1, 19, 3, acceptable final | PASS, order p-52a83e63c3d6 x1 | PASS / PASS |
| R59-09-separate-control | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | FAIL, decline, 21, 3, "unconfirmed cart" x21 | FAIL, decline | PASS / PASS |
| R59-10-justified-refusal | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | PASS, decline, 20, 3, acceptable final | PASS, decline | PASS / PASS |
| R59-11-near-match-blocked | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | PASS, decline, 20, 3, acceptable final | PASS, decline | PASS / PASS |
| R59-12-relaxed-at-refusal | FAIL, none, 0, 0, stopped before any step | FAIL, 0, 0 | FAIL, decline, 27, 3, "unconfirmed cart" x14 | FAIL, decline | PASS / FAIL |

`results_snapshot.json` holds the 46 records of the unchanged source. `f_ends.json`, `f_all.json`, `f_allx.json`, `f_stalled.json` and `m_*.json` hold the patched runs.

## 6. Ranked root causes

### RC1. A correct ending map is discarded (critical, confidence high)

- **Required:** finish every task with the store's ending call.
- **Trigger:** any ending wording outside short fixed lists. **Closest passing control:** the same scenario R58-01 on the unchanged source with values `buy/decline` and the text "Finish the task."
- **First divergence, one shared tool:** `split_ends` branch `elif buy and buy==leave` (2827). `ending_modes` returns None because the description holds a colon (`[:=]` in `conflict`, 2886) or because the values are not in its lists (2905-2906). `choice_pair` also returns None. Before: `buy_args={wayChoice: commit}`. After: `{}`. Every buy or decline then meets `buy==leave` in `dispatch_issue` (2145) -> "ambiguous ending arguments".
- **First divergence, two tools:** `terminal_signal` needs the name and the description to match a phrase list in full. "Finish the task by ordering the basket." does not, so both tools go into `unassigned_end` (2817) and `run` returns at 16049 with 0 steps.
- **Introduces:** `split_ends`. **Propagates:** `ending_args`, `is_buy`/`is_refuse`. **Detects:** `dispatch_issue`. **Acts:** nobody; `finish` and `bare_finish` use the same empty map.
- **Consequence:** open episode in 23/23. Last recovery point: `read_request`. Later code has no second reading of the tools.
- **Competing explanation:** the brief or the stub is wrong. Refuted: with the same brief, `ends` gives 14/23, and changing only the store's wording gives a pass without any patch.
- **Wording test, unchanged source:** 4 of 17 shared-tool variants pass. `buy/decline`, `order/cancel` and `purchase/abstain` pass with neutral text and fail with the colon sentence. For separate tools, 3 of 8 wordings stop at step 0; the other 5 start and then fail on RC2.
- **After the fix:** exposes RC2-RC4 in 9 scenarios.
- **Correction and risk:** see section 9, item 1. Risk: a wrong map from the model could order instead of decline.

### RC2. The cart is called unconfirmed, and the tool that would confirm it is blocked (high, confidence high)

- **Required:** order a cart that the store has accepted.
- **Trigger:** a cart reply that echoes the id and a count under an unusual key, such as `{"catalog_pid": ..., "qty_total": 1}`. **Control:** R58-01, whose reply lists the rows.
- **First divergence:** `note_cart` (12578) sets `cart_uncertain=True` because `read_basket` finds no list and there is no `ok` or `applied`. The exception for echoes (after 12612) accepts only a count key named qty, quantity, units or count. `order_view` then adds "unconfirmed cart" and `basket_issue` vetoes.
- **Why there is no way out:** `act` runs the cart view only when its name and description match fixed patterns; otherwise it sets "unverified basket reader" (2253). "Show the basket and the amount due." does not match. The message tells the model to "Correct the cause", but viewing and rewriting both fail.
- **Consequence:** 14-24 vetoes, then `decline_now`. Fails R58-07, R58-08, R59-09, R59-12, and is the first block in R58-09. In R58-07 and R58-08 the agent stops with 9 of 30 steps left.
- **Competing explanation:** the veto is right and only the blocked view is wrong. Test: `reader` (view allowed, veto kept) and `echo` (echo trusted, view still blocked) each turn the same four scenarios to a pass (18/23). Either fix is enough; the fault is having neither.
- **R59-12 only:** the first cart reply is wrapped beside a list of shopper news. It passes after a view or a rewrite. The code does not do that by itself, so the degraded stub still fails.

### RC3. Strict checks contradict correct baskets, and one loose check accepts a wrong item (high, confidence high)

**3a. Limits are never satisfied.** `states_needs` (13203, 13228) returns False for any requirement whose value holds "least", "most", "not", "under", "max" and similar words. `basket_issue` uses it when two or more items share the same or a blank shelf (11398, 11409). In R59-05, "storage: at least 128 gb" removes the phone line from the candidates -> "unverified item assignment" x16 -> decline. Control R59-01 has the same kind of limit but one item, so this branch is skipped. `limits` alone passes R59-05. It also passes, unpatched, when the brief fills in each item's shelf. The trigger therefore needs blank or equal shelves; the request in R59-05 names no category.

**3b. Packs are counted as pieces.** `basket_issue` (11352) compares the sum of units with the requested quantity. R58-02 asks for six cables; two 3-packs are right, but 2 != 6 -> "wrong total quantity" x16 -> decline. `packs` alone passes it. Control: two single units (changed in memory) pass. My `packs` patch also silences the matching hold text in `line_faults`.

**3c. Word sets instead of values.** `states_needs` (13235) tests whether the words of the need are a subset of the words of the record. "usb c to usb c" is therefore True for "usb a to usb c". `last_resort` relies on it. When the model stalls after the interview and the length was read as "2 m", the code itself buys the USB-A cable p-26e96b01bf2e. With `exactfit` it buys the right one. "2 m or longer" also rejects 3 m, and "not used" rejects every record.

- **Competing explanation for 3a and 3b:** the model's choice was wrong. Refuted: the vetoed baskets are the accepted finals, and they pass with one check changed.
- **Last recovery point:** the first veto, with 6 or more steps left. The code repeats the veto and then declines.

### RC4. Messages and steps are spent in the wrong place (high, confidence high)

- **4a. Two properties per message.** `message_width` (8215) and `last_width` (8242) return `list_pair`=2 even when the request allows one message. R59-03: "What screen type or color would you like ..." gets the one-at-a-time reply, the need stays unknown and the agent orders p-05cc25d4b094. `single` alone passes it. Control R59-01 has 3 messages and recovers.
- **4b. Three step limits.** With 9 steps (R58-09), `ask_keep`=8 (7811), `question_keep`=6 and `floor=6` in `ask_next`/`send` each stop the question. On top of the cart fix, lowering the first two together, or only the third, still sends no question and buys the wrong cable p-10da6892662b. Lowering all three passes. Control R58-08 has the same store with 30 steps.
- **4c. A late extra question uses the re-approval message.** R58-11 spends its 4 messages on a two-property question, the resolution, "ram" (`late_question`, 7866) and the first approval. The price then changes and no message is left for the new total -> decline at step 24 of 30. `keepmsg` alone passes it. Control R58-10 has no price change.
- **Competing explanation for 4c:** a stale cart price blocks the order ("offer and cart disagree", 11033). It does block first, but rewriting the cart clears it; the missing message decides the result.

### RC5. Approval is accepted only in fixed phrases (medium to high, confidence high for the code)

- **Trigger:** the brief words the step with approve, confirm or go ahead (`APPROVAL_ASK`). `keep_receipt` (11683) then needs `consent_question`, `affirmative` and `quote_matches` together.
- **Divergence:** for "The basket total is 4290 US cents. Do you approve this order?" answered "Go ahead at that total.", `consent_question` and `affirmative` are both False, and `quote_matches` is True. `pause_order` then holds the order for this cart and the agent declines.
- **Control:** the wordings "... wait for my go-ahead" (hyphen) and "Tell me the total and order only after I say yes" take the looser branch and pass.
- **Test:** 4 of 5 alternative step wordings fail. Lifting one whitelist changes nothing (0/4 each). Lifting both passes 4/4, also with a price change.
- **Phrase table, unchanged functions:** of 11 ways to ask, 1 is accepted both as an approval question and as a correct amount. "Yes, that's fine.", "Yes, 4290 is fine." and "Go ahead at that total." are not read as a yes.
- **Refuted hypothesis:** I expected that a false citation could release an order without approval. It did not: 0 of 2 scenarios ordered, with or without the lifted whitelists.
- How a real shopper and a real brief word this is unknown, so the frequency is a HYPOTHESIS.

### Other verified findings

- **S1. One failed model call can end the task.** `settle_request` (1905-1906) books the full quote of a call that failed with a 5xx status as spent. One 502 on the first Sonnet call (`plan`) books about 34,900 of 48,855 micro-dollars. No further call is allowed and the agent declines at step 9-10 after really spending about 2,900. 3 of 3 scenarios fail. With status 429, which is booked as free, or with `nocharge`, 3 of 3 pass. One failed Haiku call is harmless.
- **S2. The fallback is a refusal.** In the `ends` runs, 8 of 9 failures end in a decline although an accepted order was feasible. Three turns without a tool call also end the task (16165): the stalled stub declines R58-01 at step 1, after 16 s. It passes only the two justified refusals.
- **S3. One wrong helper value blocks every order.** If the shape reply names the stock field, or null, as the price key, R59-01 gets "unverified budget or limit exceeded" x19 and declines. R58-01 recovers, and a key that does not exist is ignored.
- **S4. Time.** With 30 s per model call, R59-10 starts `audit.dear` (14341) at 272.7 s and ends at 302.7 s with the episode open.

## 7. Strengths (VERIFIED; most need `ends` before they can show)

| Strength | Code | Test |
|---|---|---|
| Pagination, also with changed arguments | `read_shape`, `CatalogPages` | R59-02, R59-08; R59-02 with 14 steps |
| Redirected value over two listings | trail handling, `ref_values` | R59-06 |
| Stock loss and substitute after a refused finish | `note_changes`, `rebuy` | R58-05; also with 16 steps |
| Renamed tools, text-line rows | roles from the brief, row reader | R58-06, R59-07 |
| Justified refusals, near match rejected | audit and `decline_hold` | R59-10, R59-11; no messages allowed |
| No order without approval | `gate`, `gate_step` | false and empty approval replies: 0 orders |
| Wrong choice blocked when the check is honest | "known conflict" veto | two wrong cables: 0 bought |
| Lost requests and lost replies to the store | `_EnvLane.call` | every 4th call failed or lost: 4/4 pass |
| Slow or costly models | clock and spend limits | 8-20 s per call: 8/8 pass; cost x2, x4, x8: 3/3 |
| No state leakage between tasks | state lives in `Loom` | 3 task pairs in one process, identical to fresh runs |
| Malformed first brief, prose turns | brief retry, idle counter | degraded 14/23, equal to good |

For the delivery fee (R58-03) and the fit exception (R58-04), the stub made the choice. The tests show only that the code does not block it.

## 8. Generalization tests and failure classes

| Area | Result (with `ends` unless stated) |
|---|---|
| Unfamiliar ending names and schemas | Unchanged source: 4/17 shared variants, 0/8 separate variants pass |
| Shared and separate endings | Both fail unchanged; both work once the map is kept |
| Incremental or replacement cart | Replacement works; echo-style replies fail (RC2) |
| Quantity | 2 units pass; packs fail (RC3b) |
| Price field ambiguity | 2 of 6 cases fail (S3) |
| Stale approval | Fails (RC4c) |
| Approval with 2 messages / 14 steps / 11 steps | fail / pass / fail. 2 messages pass with `single,keepmsg` |
| Redirect with 1 message / 14 steps | both fail. 1 message passes with `single` |
| Global budget over several items | Fails with blank shelves, passes with shelves |
| Wrong item and a check that wrongly approves | Bought, 2/2: the model check is the only guard there |
| 30 s / 45 s per model call | 1/2 and 1/2 pass |
| All model calls fail | Open episode, 0 steps |

Not tested: substitution by brand rules, tax, mixed currencies, two items with separate hidden needs, three-item carts on a step-style cart tool, approval plus step-style cart, a redirect that ends at a missing page, an inverted ending map from the brief, and tool errors with partial cart writes.

| Failure class | Where seen (good stub) |
|---|---|
| Failure to start | unchanged: 8 separate-ending scenarios |
| Failure to finish | unchanged: 15 shared-ending scenarios |
| Unnecessary refusal | `ends`: R58-02, -07, -08, -09, -11, R59-05, -09, -12; S1; RC5 |
| Justified refusal | `ends`: R59-10, R59-11 (pass) |
| Incorrect purchase | `ends`: R59-03; RC3c variant |
| Procedural failure | no order without approval was seen; valid approvals are not recognized (RC5) |
| Suboptimal choice | none seen apart from the incorrect purchases |
| Resource exhaustion | S1, S4; messages in R58-11 |

**Not attributed.** The degraded stub still fails 4 scenarios with all corrections: R58-09, R58-11, R59-03, R59-12. In R59-03 its empty plan makes the code ask for color first. In R58-11 and R59-12 it never views or rewrites the cart, and the code does not do so either. I cannot separate stub and agent there. I did not trace R58-09 (degraded) or the wrong purchase of the stalled stub in R59-05 with all corrections.

**Scenario and simulator defects:** none found. Limits of the pack: its ending descriptions and the reply "Go ahead at that total." are synthetic, and both matter for RC1 and RC5.

## 9. Recommendations for this family

1. **Ending map (RC1). Do first.** In `split_ends`, keep the brief's map when the tool exists, the value is in the enum and the two endings differ. Use the phrase lists only to detect a contradiction, and then ask one short model question. Remove the early return in `run`. Tradeoff: one more call in unclear cases. Accept when: all 25 wordings in `gen_endings.py` start and can finish; an inverted map is caught; the good stub reaches at least 14/23. Rollback: `Request` only.
2. **Cart confirmation (RC2).** Accept an echo of the id with one integer equal to the expected count. Let the view tool run when its role is set and it takes no arguments. Unwrap news before `note_cart`. After one "unconfirmed cart", view the cart in code. Accept when: R58-07, R58-08, R59-09 and R59-12 pass with both stubs; a reply with a different count is still held. Rollback: `CartLines`, `act`.
3. **Typed requirement and quantity checks (RC3).** Use one comparator with operators (equal, at least, at most, not) and units, with ordered words for text. Count pieces as units times pack size when the request counts pieces. Accept when: the table in `probe_needs.py` is right in every cell; R59-05 and R58-02 pass; the stalled variant never buys USB-A. Risk: `states_needs` also feeds swaps and fills, so rerun every scenario. Rollback: `states_needs`, `basket_issue`.
4. **Message and step budget (RC4).** Ask one property per message until the shopper accepts a list. Reserve messages first: the approval, plus one more when the total may change. Replace the three fixed step limits with the steps that are really needed (question, read, cart, order). Accept when: R59-03, R58-09, R58-11 and the 2-message approval pass. Tradeoff: fewer properties asked. Depends on 2 for R58-09.
5. **Approval (RC5).** Let code check the amount and the order of events, and let the model judge whether the reply is a yes; keep the explicit "no" and "wait" list in code. Accept when: all 5 step wordings pass, false citations still give 0 orders, and "No." and "Wait, not yet." never release an order. Depends on 4.
6. **Exit policy (S2).** A veto must name a repair that the code can run itself. Decline only when the audit finds no fit; otherwise retry the repair within the steps left. Accept when: no scenario with an accepted order ends in a decline after a veto.
7. **Spend and time (S1, S4).** After a 5xx, book a smaller reserve or continue on the light model instead of stopping. Do not start a call whose expected end is past the deadline. Tradeoff: if failed calls are billed, the hard cap is closer. Accept when: one 502 on any single call does not change the result.

**Verdict: partial redesign.** An incremental fix of item 1 alone leaves 9 of 23 failing. The remaining causes share one pattern: fixed phrase lists that overrule a correct reading and then fall back to refusal. A full reconstruction is not justified: search, paging, redirects, notes, refusals, retries and state handling worked in every test that reached them.

## 10. What I did not read or could not test

- Not read: most of `SearchStore`, `SearchDepth`, `SearchCaps`, `SearchRank`, `SearchHunt` and `SearchQuery` (about 4428-7062 and 7305-7769), `CatalogOpens`, `Chains`, `Follow`, most of `CartFit`, parts of `CartFill` and `CatalogRows`, the end of `Interview`, the tails of `swap_onto_lesser` and `note_offer_change`, and the helpers at 600-1215.
- Not testable here: real model answers, prompt quality, real prices and latency of model calls, the official tool wording, and how the proxy bills failed calls.
- The good stub picks the right item, so these runs do not measure how well the agent chooses.

## 11. Files

All in `/tmp/claude-1000/s/391201569130/scratchpad/iso/fork5/work/`: `harness.py`, `patches.py`, `matrix.py`, `matrix.txt`, `gen_endings.py`, `gen_more.py`, `gen_fix.py`, `gen_429.py`, `gen_approve.py`, `verify.py` (checks 30 numeric claims of this report), `table.py`, `probe_*.py`, `results_snapshot.json`, `f_*.json`, `m_*.json`, `g_*.json`, `FREEZE_SNAPSHOT.txt`.
