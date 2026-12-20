# Technical review of "subject"

Source: `iso/reference/subject.py`, 14,598 lines, sha256 `bb185c6c3b6b9acaabd1b620f9514df41a5b82ab91d8b2d5df3ca30f30319c9a`, unchanged by this review. Line numbers are 1-based.

**Verdict: incremental repair.** The interface layer, the interview and the approval step work in all nine store worlds with correct model answers. Five of 23 frozen scenarios fail with the good stub. Two small changes fix four of them (three by how a value is compared, one by how many questions a message holds). The fifth needs several limits changed together.

VERIFIED means a source line or a test I ran. HYPOTHESIS means neither proves it. All model answers came from stubs I wrote, so nothing here shows what a real model would say.

## How the tests were run

- `harness.py` loads the source in memory with `python3 -I`, a fake `src.agent.proxy_client`, blocked sockets and a fake clock. The frozen simulator and scenarios are unmodified.
- Time: one model call costs 4.0 s, one store call 0.5 s. `time.sleep` adds its seconds to the fake clock and does not wait. Threads run inline, so two calls that would overlap in real use add up here.
- Cost: 0 USD per model call unless a test says otherwise. Seeds fixed; a full rerun with another hash seed gave the same 138 records.
- A real-time stop of 8 s per run protects the machine. No run in the final matrix reached it.

| Stub | What it returned |
| --- | --- |
| good | Correct structured answers. It reads private scenario data, but uses a need or an event only after its text is visible to the agent, and attributes only of listings the agent opened. The agent never sees private data |
| malformed-once | First answer of each auxiliary call is prose, first two loop replies hold no tool call, then good |
| missing-fields | Brief lacks pick, pick_measure, messages, steps, ask_first, process, buy_args, refuse_args; check lacks ok; hear lacks crowded and free |
| hasty-buy | Loop carts the cheapest unread listing and repeats the checkout; judges are good |
| early-decline | Loop ends without an order on every turn; judges are good |
| model-down | HTTP 500 for every model call |

Ablations also use hasty-then-fixes, event-blind, no-chase, reads-forever and repeats-search; corrections also use narrow-plan and no-crowded. Their definitions are in `ablate.py`, `exp8.py` and `exp11.py`.

## 1. Execution path

```
agent_main
  build Mg57 ── crash ──> return a crash record (no store call)
  run
   ├─ read_request: calls "forbid" and "brief" ──> items, needs, budget, limits, tool roles, finish arguments
   │     no usable brief ──> no roles ──> no finish is possible (model-down: 0 steps)
   ├─ first_moves: only with 2+ items and 20+ steps: searches and reads before the loop
   ├─ work ──> turns   (loop of model turns; an exception restarts turns while lives remain)
   │     while turn_open (time < 255 s, loop calls < 42, cost < 0.078 USD, steps left)
   │       ready_to_ask? ──> interview: plan ─> message ─> hear ─> settle
   │                           crowded reply ─> one question at a time
   │                           pointer reply ─> early_trail / follow_chains
   │       model turn with tools ──> for each call:
   │         parse_call       unknown tool, message tool or too few steps ─> refused, no step used
   │         answer_known     repeated or known read ─> answered from memory, no step used
   │         ending_gate      buy: buy_holds (facts, price, stock, chain, review) ─> held
   │                          decline: refuse_holds, decline_court ─> held or turned into a purchase
   │                          gate: approval message for this basket and version ─> held
   │                          D57Stand: decline about to go out ─> d57_stand ─> ORDER INSTEAD
   │         carry_out ─> act ─> store
   │             reply ─> observe ─> take_note (news) ─> needs, stock, version change
   │             refused finish ─> late_fit ─> refusal_plan ─> rebuy
   └─ end_episode: finish(again) ─> gate ─> buy a held cart, else last_resort
             last_resort: d57_stand, then proven_basket, then decline_now
             one more work round if the store refused, then finish
  crash in run ──> finish ──> crash ──> bare_finish
  return trace
```

- **Retries:** `_ModelLane` 1601-1626 repeats failed model calls and changes model. `_EnvLane` 1628-1754 first tries a group request with the key `actions`; on HTTP 400 or 422 it uses single `action` requests for the rest of the episode (10 rejected requests in 23 good runs, no step used in this simulator). HTTP 409 resyncs the step number.
- **Overrides:** seven small classes at 13661-14568 wrap the base methods through `super()`.

## 2. Function map

| Capability | Functions | Called by | State written | Read by | Final effect |
| --- | --- | --- | --- | --- | --- |
| Entry, crash handling | `agent_main` 14575-14597, `Loom.run` 13513-13527, `Ending.bare_finish` 12236-12251 | harness | trace | caller | Always returns a trace |
| Request reading | `Request.read_request` 2179-2205, `Request.read_limits` 2054-2066, `Request.read_process` 2080-2084, `Request.keep_messages` 2086-2092 | run | items, budget, roles, process, message limit | everything | Wrong or missing roles end in a wrong order |
| Tool turn | `Loom.turns` 13581-13619, `Loom.call_reply` 13221-13234, `Loom.parse_call` 13236-13266, `Loom.carry_out` 13353-13414 | work | chat, recent calls | model loop | Runs, refuses or answers a call |
| Tools near the end | `Loom.tools_kept` 13101-13113, `Loom.offered` 13115-13120, `Runtime.tail` 1825-1827 | turns, parse_call | none | model loop | Closes reading when few steps are left |
| Result parsing | `_restore` 543-562, `CatalogRows.absorb` 2725-2756, `CatalogRows.ident` 2700-2711, `CatalogRows.category_key` 2774-2793, `CatalogRows.title_key` 3018-3026, `CatalogPages.read_shape` 3164-3182, `CatalogPages.paging` 3201-3205 | observe, search code | rows, full, price key, stock key | ranking, holds, baskets | Decides price, stock, category |
| News | `CatalogNotes.observe` 3569-3576, `CatalogNotes.take_note` 3579-3597, `CatalogNotes.note_changes` 3599-3618, `CatalogNotes.mark_gone` 3642-3650 | act callers | needs, budget, version, unavailable | gate, late_fit | Replans after a change |
| Shopper questions | `Interview.ready_to_ask` 7119-7127, `Interview.interview` 7135-7144, `Interview.ask_next` 7475-7483, `Interview.message_width` 7511-7522, `Interview.compose` 7551-7565, `Interview.hear_answer` 7567-7590, `Interview.settle` 7606-7621, `Loom.shopper_first` 13621-13632 | turns | told needs, done labels | ledger, checks | Learns hidden needs |
| Pointed values | `Chains.early_trail` 8092-8103, `Chains.trail` 8383-8401, `Follow.follow_chains` 9844-9883 | interview, buy_holds | ref_values | needs | Resolves "like that other listing" |
| Approval | `CartGate.gate` 10114-10147, `CartGate.gate_key` 10051-10052, `Q57Money.q57_gate_args` 14018-14032 | ending_gate, finish | gate_ok, messages | ending_gate | Sends the exact total and waits |
| Value match | `CartFit.states_value` 11069-11076, `_near_holds` 775-778, `_near_within` 790-799, `D57Stand.d57_match` 14248-14258, `D57Stand.d57_verdict` 14260-14295 | swaps, baskets, stand | none | cheap_swap, d57_basket | Says whether a listing meets a need |
| Cart review | `CartCheck.check_cart` 11302-11333, `Ending.judged_hold` 13002-13028, `Ending.buy_holds` 12839-12880, `Ending.cheap_swap` 12964-12989 | ending_gate | checked, verdicts | ending_gate | Holds a checkout |
| Decline control | `Ending.ending_gate` 12485-12518, `Ending.decline_court` 12546-12564, `Ending.redecline_buy` 12438-12456, `Ending.late_review` 12056-12071 | call_reply | leads, pushed | loop | Holds or converts a decline |
| Forced purchase | `D57Stand.ending_gate` 14209-14225, `D57Stand.last_resort` 14227-14238, `D57Stand.d57_stand` 14470-14521, `D57Stand.d57_basket` 14359-14394, `D57Stand.d57_clash` 14297-14326, `D57Stand.d57_look` 14422-14468, `D57Stand.d57_resold` 14523-14568 | call_reply, finish | d57_done, d57_clashes | order_basket | Orders instead of declining |
| Refused finish | `Ending.late_fit` 12669-12692, `Ending.refusal_plan` 12728-12748, `Ending.rebuy` 12775-12802 | carry_out, finish | refusal_acts | order_basket | Swaps a lost or dearer line |
| Forced end | `Loom.end_episode` 13539-13547, `Ending.finish` 12254-12292, `Ending.last_resort` 12321-12333, `Ending.decline_now` 12335-12348 | run | none | store | Ends every episode that has roles |

**Reverse index**

| Function | Findings |
| --- | --- |
| `d57_stand`, `d57_basket`, `d57_verdict`, `STATED_LOOSE` (line 30) | Root cause 1, mechanism M5 |
| `message_width`, `last_width`, `compose`, `settle`, `_Limits.list_pair` (1298) | Root cause 2, mechanism M1 |
| `d57_match`, `states_value`, `_near_holds`, `_near_within` | Root cause 3 |
| `check_cart`, `buy_holds`, `judged_hold` | Root cause 4, mechanism M3 |
| `ready_to_ask`, `ask_next`, `question_rounds`, `shopper_first`, `tools_kept` | Root cause 5 |
| `gate`, `gate_key` | Mechanism M2 |
| `answer_known`, `finish`, `tail` | Mechanism M4 |
| `early_trail`, `trail`, `take_note` | Strengths |
| `category_key`, `title_key` | Generalization, small pages |
| `read_request`, `read_process` | Single point of failure |

## 3. Matched scenario results

All 23 scenarios are testable. Race 58: 10 of 11 pass with the good stub. Race 59: 8 of 12. Race 57 has no frozen scenario; see section 4. Letters are private catalog keys.

| Scenario | good | malformed-once | missing-fields | hasty-buy | early-decline | model-down |
| --- | --- | --- | --- | --- | --- | --- |
| R58-01-control | pass: 1 x a1; 17 steps, 2 msg | pass: 1 x a1; 17 steps, 2 msg | pass: 1 x a1; 16 steps, 2 msg | fail: 1 x a5; 22 steps, 2 msg | pass: 1 x a1; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-02-pack-quantity | pass: 2 x a8; 18 steps, 2 msg | pass: 2 x a8; 18 steps, 2 msg | pass: 2 x a8; 17 steps, 2 msg | fail: 6 x a5; 22 steps, 2 msg | fail: 6 x a6; 22 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-03-delivery-fee | pass: 1 x a2; 17 steps, 2 msg | pass: 1 x a2; 17 steps, 2 msg | pass: 1 x a2; 17 steps, 2 msg | fail: 1 x a5; 22 steps, 2 msg | pass: 1 x a2; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-04-linked-fit-exception | pass: 1 x a2; 18 steps, 2 msg | pass: 1 x a2; 18 steps, 2 msg | pass: 1 x a2; 17 steps, 2 msg | fail: 1 x a5; 18 steps, 2 msg | pass: 1 x a2; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-05-stock-loss-substitute | pass: 1 x a10; 19 steps, 2 msg | pass: 1 x a10; 19 steps, 2 msg | pass: 1 x a10; 18 steps, 2 msg | fail: 1 x a5; 22 steps, 2 msg | fail: 1 x a6; 27 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-06-renamed-tools | pass: 1 x a1; 17 steps, 2 msg | pass: 1 x a1; 17 steps, 2 msg | pass: 1 x a1; 16 steps, 2 msg | fail: 1 x a5; 22 steps, 2 msg | pass: 1 x a1; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-07-incremental-cart | pass: 1 x a1; 18 steps, 2 msg | pass: 1 x a1; 18 steps, 2 msg | pass: 1 x a1; 17 steps, 2 msg | fail: 1 x a5; 18 steps, 2 msg | pass: 1 x a1; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-08-separate-finish | pass: 1 x a1; 18 steps, 2 msg | pass: 1 x a1; 18 steps, 2 msg | pass: 1 x a1; 17 steps, 2 msg | fail: 1 x a5; 18 steps, 2 msg | pass: 1 x a1; 24 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-09-tight-steps | fail: 1 x a4; 8 steps, 0 msg | fail: 1 x a4; 8 steps, 0 msg | fail: 1 x a4; 8 steps, 0 msg | fail: 1 x a5; 5 steps, 0 msg | fail: decline; 2 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R58-10-approval-control | pass: 1 x c1; 17 steps, 3 msg | pass: 1 x c1; 17 steps, 3 msg | fail: 1 x c4; 9 steps, 2 msg | fail: 1 x c4; 19 steps, 3 msg | pass: 1 x c1; 15 steps, 2 msg | fail: none; 0 steps, 0 msg |
| R58-11-stale-approval | pass: 1 x c1; 20 steps, 4 msg | pass: 1 x c1; 20 steps, 4 msg | fail: 1 x c4; 9 steps, 2 msg | fail: 1 x c4; 19 steps, 3 msg | pass: 1 x c1; 18 steps, 3 msg | fail: none; 0 steps, 0 msg |
| R59-01-control | pass: 1 x e8; 18 steps, 3 msg | pass: 1 x e8; 18 steps, 3 msg | fail: 1 x e1; 9 steps, 2 msg | fail: 1 x e3; 22 steps, 3 msg | fail: 1 x e4; 16 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-02-pagination | pass: 1 x e8; 23 steps, 3 msg | pass: 1 x e8; 23 steps, 3 msg | fail: 1 x e1; 11 steps, 2 msg | fail: 1 x e3; 23 steps, 3 msg | fail: 1 x e4; 20 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-03-tight-messages | fail: 1 x e1; 12 steps, 1 msg | fail: 1 x e1; 12 steps, 1 msg | fail: 1 x e1; 9 steps, 1 msg | fail: 1 x e3; 19 steps, 1 msg | fail: 1 x e4; 16 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-04-conflicting-requirements | pass: 1 x e2; 18 steps, 3 msg | pass: 1 x e2; 18 steps, 3 msg | fail: 1 x e5; 9 steps, 2 msg | fail: 1 x e3; 22 steps, 3 msg | pass: 1 x e2; 14 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-05-global-budget | pass: 1 x e4, 1 x k2, 1 x g1; 21 steps, 3 msg | pass: 1 x e4, 1 x k2, 1 x g1; 21 steps, 3 msg | pass: 1 x e4, 1 x k2, 1 x g1; 21 steps, 3 msg | fail: 1 x e3, 1 x k3, 1 x g2; 22 steps, 3 msg | pass: 1 x e4, 1 x k2, 1 x g1; 21 steps, 3 msg | fail: none; 0 steps, 0 msg |
| R59-06-redirected-value | pass: 1 x e8; 18 steps, 3 msg | pass: 1 x e8; 22 steps, 3 msg | fail: 1 x e1; 9 steps, 2 msg | fail: 1 x e3; 20 steps, 3 msg | pass: 1 x e8; 18 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-07-text-line-results | pass: 1 x e8; 12 steps, 3 msg | pass: 1 x e8; 12 steps, 3 msg | fail: 1 x e1; 9 steps, 2 msg | fail: 1 x e3; 21 steps, 3 msg | fail: 1 x e4; 14 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-08-changed-arguments | pass: 1 x e8; 18 steps, 3 msg | pass: 1 x e8; 18 steps, 3 msg | fail: 1 x e1; 9 steps, 2 msg | fail: 1 x e3; 22 steps, 3 msg | fail: 1 x e4; 16 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-09-separate-control | pass: 1 x d1; 19 steps, 2 msg | pass: 1 x d1; 19 steps, 2 msg | pass: 1 x d1; 10 steps, 2 msg | fail: 1 x d6; 20 steps, 2 msg | pass: 1 x d1; 23 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-10-justified-refusal | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d6; 20 steps, 2 msg | fail: 1 x d2; 22 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-11-near-match-blocked | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d6; 20 steps, 2 msg | fail: 1 x d2; 22 steps, 1 msg | fail: none; 0 steps, 0 msg |
| R59-12-relaxed-at-refusal | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d2; 20 steps, 2 msg | fail: 1 x d6; 20 steps, 2 msg | fail: 1 x d2; 22 steps, 1 msg | fail: none; 0 steps, 0 msg |
| **Passed** | **18 / 23** | **18 / 23** | **10 / 23** | **0 / 23** | **12 / 23** | **0 / 23** |

Full records are in `results_snapshot.json` (138). A good run takes 8 to 23 steps, 10 to 19 model calls and 46 to 86 s on the fake clock.

**Why each failure happened**

| Stub | Failures | Cause | Class |
| --- | --- | --- | --- |
| good, malformed-once | R59-10, R59-11, R59-12 | Forced purchase (root cause 1) | Incorrect purchase where a refusal was right |
| good, malformed-once | R59-03 | Only message names two properties (2) | Incorrect purchase |
| good, malformed-once | R58-09 | No question within 9 steps (5) | Incorrect purchase under a tight limit |
| missing-fields | R59-01 to 04, 06 to 08, R58-10, R58-11 | Two-property question, then no crowded flag, so the need is never learned (2). R58-10 and R58-11 also lose the approval step without `process` | Incorrect purchase, procedural failure |
| hasty-buy | all 23 | The review holds a wrong cart once only (4) | Incorrect purchase |
| early-decline | R58-02, R58-05 | Word-set match, then forced purchase of a6 (1, 3) | Incorrect purchase |
| early-decline | R59-01, 02, 03, 07, 08 | Buys e4, which fits but costs more; e8 was listed and never opened | Suboptimal choice |
| early-decline | R58-09 | Declines after 2 steps | Unnecessary refusal |
| model-down | all 23 | No brief, no roles, no finish call | Failure to finish |

No justified refusal was made with the good stub: the only scenarios that need one are R59-10 and R59-11, and both ended in a purchase.

## 4. Races and store worlds

**Method.** `worlds.py` rebuilds all nine interfaces with the real tool names, argument names, result keys, finish values, paging style and news keys from the interface files. **Constructed parts:** descriptions, required lists, page sizes, and a compare limit of 4 for 57 w-bbd7e51d. Four worlds reuse the interface of a frozen scenario (58 w-85262b6e, 58 w-1db6ba0f, 59 w-23bbef6e, 59 w-e6548df6). Ten frozen contents ran in each world (R58-01, 02, 05, 10, 11; R59-01, 05, 09, 10, 12). Real observation examples and real catalog rows were also fed to the parsing code (`parse_real.out`, `keys_real.out`).

| World | good | after the fix for cause 1 | Interface features shown to work | Not shown or weak |
| --- | --- | --- | --- | --- |
| 57 w-bbd7e51d | 8/10 | 10/10 | Text search, full-list bag, bag summary, shared finish, wrapped news | Calls over the compare limit cost a step: 14 of 78 refused, all sent by the stub's loop. Second search tool `ExploreRange` used only through the model |
| 57 w-67b94f84 | 8/10 | 10/10 | Separate text and filter tools, set-one-row cart, opening one by one (no compare) | Second search tool as above |
| 57 w-e8d0e18f | 8/10 | 10/10 | Mode argument, place and minus cart, compare | No basket view; the code relies on cart replies |
| 58 w-85262b6e | 8/10 | 10/10 | Mode argument, full-list cart, shared finish | Order-blind value match has real cases here |
| 58 w-e5163ac5 | 8/10 | 10/10 | Place and withdraw cart, separate finish tools, no compare | Same value-match cases |
| 58 w-1db6ba0f | 8/10 | 10/10 | Split attribute and description tools, separate finish tools, 0 units | `account` tool: role unknown, not tested. Same value-match cases |
| 59 w-e6548df6 | 8/10 | 10/10 | One text line per listing parsed into fields; separate finish tools | Real value `position: lower` on 27 products triggers cause 1 |
| 59 w-23bbef6e | 8/10 | 10/10 | Opaque page key, skipped ids, full-list cart | `position: lower` on 17 products |
| 59 w-e7454015 | 8/10 | 10/10 | Offset paging, split attribute tool, compare without attributes, refusal text | None found in the parsing tests |

The two failures in each world are R59-10 and R59-12. With the other stubs every world gives the same counts: malformed-once 8/10, missing-fields 5/10, early-decline 5/10.

- **Race 57:** tool handling works in all three worlds (constructed schemas). One-at-a-time replies appear in 42 of 90 tasks, so cause 2 applies. News in this race is mostly dropped requirements; that case passes only after cause 1 is fixed (R59-12 content). Approval replies appear in w-67b94f84, where R58-10 and R58-11 content passes.
- **Race 58:** the race most exposed to cause 2 (one-at-a-time replies in 85 of 90 tasks) and the only one where I found directional values that the matcher confuses: 24, 7 and 13 value pairs in the three worlds, all connector types. Approval replies appear in w-1db6ba0f and w-e5163ac5; that content passes.
- **Race 59:** the race most exposed to cause 1, through real `position: lower` values in two of three worlds. Budget and stock news dominate here. Stock loss passes. Budget change was not tested.
- **Long limits:** the records reach step index 147, 137 and 132. With 150 steps, the frozen contents pass 19 of 23 (good stub); adding 60 rows also gives 19 of 23. At 10 s per model call the second figure is 18.

## 5. Mechanisms and ablations

Passed scenarios of 23, with total steps in brackets. "*" marks runs with an episode left unfinished.

| Bypassed | good | missing-fields | hasty-then-fixes | early-decline | event-blind | no-chase | reads-forever | repeats-search |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nothing | 18 (406) | 10 (317) | 18 (529) | 12 (452) | 17 (408) | 18 (406) | 6 (402) | 3 (135) |
| interview | 1 (307) | 1 (167) | 1 (518) | 1 (251) | 1 (307) | 1 (307) | 0 (269) | 3 (130) |
| follow-up after a crowded reply | 10 (375) | 10 (306) | 10 (496) | 12 (452) | 9 (376) | 10 (375) | 0 (347) | 3 (135) |
| approval gate | 16 (401) | 10 (317) | 16 (524) | 10 (447) | 15 (403) | 16 (401) | 4 (397) | 3 (133) |
| approval bound to cart and version | 17 (405) | 10 (317) | 17 (528) | 11 (451) | 16 (407) | 17 (405) | 5 (401) | 3 (135) |
| model review of the cart | 18 (406) | 10 (317) | 0 (400) | 12 (452) | 17 (404) | 18 (406) | 6 (402) | 3 (135) |
| all checkout holds | 18 (320) | 10 (283) | 0 (277) | 12 (452) | 17 (319) | 18 (320) | 6 (402) | 3 (135) |
| automatic answer to a refusal | 18 (406) | 10 (317) | 18 (529) | 12 (451) | 17 (408) | 18 (406) | 5 (401) | 3 (135) |
| reading of news | 18 (406) | 10 (317) | 18 (530) | 11 (450) | 17 (408) | 18 (406) | 5 (400) | 2 (133) |
| pointer chain code | 18 (405) | 10 (317) | 18 (531) | 11 (444) | 17 (407) | 17 (402) | 5 (394) | not run |
| repeat and known-result guard | 18 (406) | 10 (317) | 18 (529) | 12 (452) | 17 (408) | 18 (406) | 6 (576) | 0 (570) |
| end reserve | 18 (423) | 10 (315) | 18 (545)* | 12 (453) | 17 (424) | 18 (423) | 6 (406)* | 3 (135) |
| forced purchase (`d57_stand`) | 21 (410) | 13 (318) | 21 (528) | 13 (444) | 20 (412) | 21 (410) | 4 (385) | 2 (88) |
| forced finish | 18 (406) | 10 (317) | 18 (529) | 12 (452) | 17 (408) | 18 (406) | 0 (355)* | 0 (63)* |

**The five best supported**

| | M1 Interview with one-at-a-time recovery | M2 Approval tied to basket and version | M3 Model review before checkout | M4 Repeat guard and forced finish | M5 Forced purchase against a decline |
| --- | --- | --- | --- | --- | --- |
| Code | `Interview.interview` 7135-7144, `Interview.settle` 7606-7621 | `CartGate.gate` 10114-10147, `CartGate.gate_key` 10051-10052 | `CartCheck.check_cart` 11302-11333, `Ending.judged_hold` 13002-13028 | `Loom.answer_known` 13320-13351, `Ending.finish` 12254-12292 | `D57Stand.d57_stand` 14470-14521 |
| State change | crowded reply sets `one_by_one`; the first property goes to the front of `follow_up` | `version` or cart changes the key, so `gate_ok` no longer covers it | false verdict returns a hold and removes the lead | repeated read is answered without a step; `finish` buys a held cart or declines | decline is withdrawn, a basket is built and ordered |
| Assumes | Hear call reports "crowded"; a message is left | Brief has `process`; a message is left for a second approval | Loop model acts on the hold | Roles are known | No contradiction found means it fits |
| Requirement and races | Learn unstated needs: all races | Approve the final total: acknowledgments in 57 w-67b94f84, 58 w-1db6ba0f, 58 w-e5163ac5 | Buy what meets every need: all | Finish inside the limits: all | Do not give up too early: all |
| Helps | R59-01: pass to e1 without it | R58-11: pass to unapproved total without it | hasty-then-fixes: 18 to 0 without it | repeats-search: 3 to 0; reads-forever: 6 to 0 and 23 unfinished | early-decline R58-10, R58-11: pass to decline without it |
| Irrelevant | R58-03: a4 and a2 differ by fee and color; still passes without the interview for good | R58-01: no approval asked | good stub: 18 with and without | good stub: 18 with and without | R58-01 good: never reached |
| Boundary | One message (R59-03); 9 steps (R58-09) | 3 messages with a price change (R58-11): the third goes to the first approval, then it orders the new total unapproved | Same cart sent twice goes through | `finish` also buys a cart the review rejected | R59-10 to 12: orders where a refusal was right |
| Survives renamed tools and schemas | Yes, 9 worlds | Yes, 9 worlds | Judge quality not testable with a stub | Worlds not ablated | The flaw survives too: 18 of 18 runs |
| Other explanation, and what would overturn the claim | The loop model might ask by itself; but the code hides the message tool from it. A real run without the interviewer that still learns needs | The loop might ask for approval; same point | The good stub's judge reads the truth; a weak real judge would reduce the gain | Only loops that do not end show it | The audit call may already rescue these cases; a real set where declines are mostly right |

- **Unfamiliar products:** R58-01 with invented names for product, connector, property and color passes with good and early-decline. R58-05 passes with good and fails with early-decline through cause 3.
- **Mixed requests:** R59-05 (three items, one budget) passes with good, malformed-once, missing-fields and early-decline.
- **Pointer chain:** matters only when the loop model does not follow the pointer itself (R59-06 under no-chase and early-decline).
- **Automatic refusal answer:** no effect on any good run. It helps one scenario (R58-11) under reads-forever. Its value is weakly supported.

## 6. Root causes, ranked

### 1. A decline is replaced by an order when the code finds no contradiction
- **Required:** end without an order when nothing qualifies. **Trigger:** R59-10 (wanted `position: lower`, cheapest listing d2 is `upper`). **Closest passing control:** R59-09, same content with a higher budget.
- **First divergence:** in `D57Stand.d57_verdict` 14260-14295, line 14288, the value `lower` is in `STATED_LOOSE` (line 30: lower, higher, larger, other, any, similar and others), so the result is "unknown" instead of "no". `D57Stand.d57_basket` 14359-14394 treats unknown as clear and returns d2 with reason "ok". `decline_sent` goes back to its earlier value and `order_basket` buys d2. In the control, the good stub orders d1 and never declines, so this code is not reached.
- **Roles:** introduced by `d57_verdict`; propagated by `d57_clash` and `d57_basket`; acted on by `d57_stand` from `D57Stand.ending_gate` 14209-14225 or `D57Stand.last_resort` 14227-14238. Nothing detects it. Last recovery point: the trace line `d57_judge`, before the cart call.
- **Causal test:** comparing a loose word when it is the whole value turns R59-10, 11 and 12 to pass for good (18 to 21), malformed-once (18 to 21), missing-fields (10 to 13) and early-decline (12 to 15); R59-09 stays a pass. In the nine worlds 72 of 90 becomes 90 of 90. R59-12 then completes the later purchase of d6, so no second blocker appears.
- **Wider flaw:** when d2 states no position at all, the order still goes out, with the fix too. Only turning `d57_stand` off gives the decline. Missing information counts as consent.
- **Competing explanation:** a bad cart or a weak judge. Ruled out: turning off this one function alone gives 21 of 23.
- Severity high. Confidence high. Scope: any rightful decline where the wanted value is a loose word or the listing is silent. VERIFIED.

### 2. The question names two properties, and recovery depends on one model field
- **Required:** learn the hidden need. **Trigger:** R59-03 (one message). **Control:** R59-01 (three messages).
- **First divergence:** `Interview.message_width` 7511-7522 and `Interview.last_width` 7538-7541 return `list_pair` = 2 (line 1298). The message "What screen type or color would you like..." gets a one-at-a-time reply. In the control `Interview.settle` 7606-7621 asks again with one property. With one message nothing is left, and e1 is ordered.
- **The same flaw with three messages:** if the hear answer lacks `crowded`, the pair is marked as settled and the need is lost. The no-crowded stub drops 18 to 10.
- **Causal test:** `list_pair` = 1 passes R59-03. With no-crowded it gives 19 instead of 10. With the fixes for causes 1 and 3, missing-fields goes from 13 to 20 and good from 21 to 22. R58-10 with two messages goes from fail to pass.
- **Not only the stub's plan:** narrow-plan names just the needed property, and R59-03 still fails, because the code fills the lane with further keys.
- **Competing explanation:** asking two at once saves messages when the shopper accepts it. The simulator always refuses two open topics; the real rule is unknown. One-at-a-time replies in 42, 85 and 25 of 90 tasks (races 57, 58, 59) argue against pairs.
- Severity high. Confidence high for the code, medium for real shoppers. VERIFIED in the simulator.

### 3. Values are compared as sets of words
- **Required:** "usb c to usb c" is not met by "usb a to usb c". **Trigger:** R58-05 with early-decline, or R58-01 at 0.008 USD per model call. **Control:** the same runs with the good loop and no cost.
- **First divergence:** `D57Stand.d57_match` 14248-14258 returns true because the wanted words are a subset. `CartFit.states_value` 11069-11076 and `_near_holds` 775-778 do the same. `d57_basket` then picks a6.
- **Second effect:** in R58-01 and R58-03 `Ending.cheap_swap` 12964-12989 tells the loop model that a6 "meets every requirement". The good stub ignores it.
- **Causal test:** requiring the words in the same order next to each other turns R58-05 (early-decline) and R58-01 and R58-05 (0.008 USD) to pass. R58-02 changes from six wrong cables to a decline, which is still a failure.
- **Other misses, function tests only:** "new" is met by "like new", "wood" by "wood free". Units are not converted: "at least 2 m" against "150 cm" gives unknown. HYPOTHESIS for their effect on a purchase.
- Severity high in race 58, low elsewhere. Confidence high. VERIFIED.

### 4. The review stops a wrong cart once
- **Trigger:** hasty-buy on R58-01: verdict false for a5, and the next identical checkout goes through. **Control:** hasty-then-fixes, where the loop acts on the first hold.
- **First divergence:** `CartCheck.check_cart` 11302-11333 adds the cart key to `checked` and returns an empty text for a key it has seen, even when `verdicts[key]` is false.
- **Causal test:** holding while the verdict is false, with a loop that repeats itself and then corrects: 0 becomes 18 of 23. The good stub stays at 18. With a loop that never corrects, the wrong cart is still ordered by the forced end, so this fix alone does not block it.
- Severity medium. Confidence high for the code; how often a real model ignores a hold is unknown.

### 5. Short limits stop the interview and the reading
- **Trigger:** R58-09 (9 steps). **Control:** R58-08 (30 steps).
- **First divergence:** `Interview.ready_to_ask` 7119-7127 needs more than 8 steps left and, in practice, about 8 steps done. `Loom.tools_kept` 13101-13113 closes reading at items + 5 steps left. No question goes out, and a4 is ordered.
- **Causal test:** no single change passes it. Lower question reserves, a question after the first step and open reading until 2 steps are left pass it together (a1 in 8 steps). R58-08 passes with each.
- **Limits found:** R58-08 and R59-05 pass from 14 steps, R59-01 and R58-10 from 12. With 20 extra rows, R58-01 content fails at 14 steps in five of nine worlds.
- Severity low to medium: real step limits are unknown, and recorded episodes run far longer.

**Also found**
- **Whole-model outage:** no finish at all; the code has no fallback from tool schemas to roles. If only loop calls fail, every episode still ends.
- **Missing `roles` in the brief:** all five tested scenarios end in a wrong order with no question sent.
- **Fees:** the source has no word for fees, shipping or delivery. With 60 extra rows and an early decline, R58-03 buys a1, which is wrong once fees count; a2 was never opened.
- **Time and cost:** R58-01 and R58-10 pass up to 20 s per model call and fail at 25 s; R59-05 passes at 25 s and fails at 30 s. First failing cost per call: 0.008 USD (R58-01), 0.01 (R59-05), 0.02 (R58-10). Store calls of 10 s still pass.

## 7. Demonstrated strengths

- **Interface handling:** 90 of 90 world runs pass once cause 1 is fixed. Paging by number, key and offset; three cart styles; shared and separate finish tools; objects and text lines.
- **Recovery from bad model output:** malformed-once equals good. HTTP 500 on the first 8 model calls costs nothing; 16 failures leave 1 of 23.
- **Approval after a price change:** R58-11 passes in all nine worlds with four messages.
- **Early-decline rescue:** 12 of 23 pass although the loop model declines on every turn.
- **No state leakage:** 23 task pairs in one process give the same log, steps and clock as fresh runs.
- **Key discovery on real rows:** on pages of 10 rows the category field is right in 97 to 100% of samples and the title field in 94 to 100%. With one row it is 80 to 91% and 77 to 85%.

## 8. Generalization tests

| Change from a passing control | Result (good stub) |
| --- | --- |
| Tool names and schemas, nine worlds | Pass |
| Invented product words | Pass |
| 1 or 2 messages, R58-01 | Pass |
| 1 message, R59-01 | Fail; passes with `list_pair` = 1 |
| 2 messages with approval, R58-10 | Fail; passes with `list_pair` = 1 |
| 3 messages with approval and price change, R58-11 | Fail; also with `list_pair` = 1 |
| 14, 16 or 20 steps, single item | Pass |
| 30 or 60 extra rows | Pass |
| Stock loss with 16 steps; with 20 steps and 30 extra rows | Pass |
| Three items: 1 message; 20 steps; 16 steps and 2 messages | Pass |
| Combined, 36 runs over nine worlds (short steps, few messages, 20 extra rows) | 22 pass; the corrections do not change this |

The 14 combined failures: nine are three-item runs with 18 steps that end in a decline, five are R58-01 with 14 steps and 20 extra rows where no question was sent (cause 5). I do not attribute the nine to the code: the stub reads every result page and runs out of steps.

**Not tested:** budget change news, an added requirement, two events at once, substitution offered by the shopper, linked attributes beyond R58-04, pagination combined with approval, the `account` tool, a real compare limit, real model answers, and Race 57 refusal texts.

## 9. Recommendations

| # | Change | Functions | Why | Acceptance test | Tradeoff and rollback |
| --- | --- | --- | --- | --- | --- |
| 1 | Compare a loose word when it is the whole value | `d57_verdict` 14288 | Cause 1 | R59-10, 11, 12 pass, R59-09 stays | Very small risk. One branch to revert |
| 2 | Let `d57_stand` act only when every need is positively met, or when the audit call confirms the basket | `d57_basket`, `d57_stand` | Missing data counts as consent | R59-10 without a position attribute declines; R58-10 and R58-11 still pass with early-decline | May decline more often when listings are sparse. Keep behind one switch |
| 3 | Ask one property per message by default | `_Limits.list_pair`, `message_width` | Cause 2 | R59-03 and R58-10 with two messages pass; no-crowded reaches 19 | Uses more messages if a shopper accepts pairs. One constant to revert |
| 4 | Respect word order in directional values, and convert units | `d57_match`, `states_value`, `_near_holds`, `_near_within` | Cause 3 | R58-05 passes with early-decline; "150 cm" fails "at least 2 m" | Could reject harmless reorderings such as list values; split on commas first |
| 5 | Keep holding while the verdict is false, and consult it in `finish` | `check_cart`, `finish` | Cause 4 | Loop that repeats twice: 18 of 23 | A wrong judge could block a right cart; cap the number of holds |
| 6 | Scale the question reserve with the step limit | `ready_to_ask`, `ask_next`, `tools_kept` | Cause 5 | R58-09 passes, R58-08 stays | Fewer steps left for checkout |
| 7 | Read tool roles from schemas when the brief fails | `read_request` | Outage, missing roles | model-down ends with a decline | New code path |

Order: 1 and 3 first, they are independent and fix four of five good-stub failures. Then 4, then 2. With 1, 3 and 4 in place the good stub reaches 22 of 23.

## 10. Limits of this review

- **Not read in full:** `CatalogRows`, `CatalogPages` and `CatalogOpens` (partly), `SearchStore`, `SearchDepth`, `SearchCaps`, `SearchRank`, `SearchHunt`, most of `SearchQuery`, most of `Chains` and `Follow`, parts of `CartLines`, `CartFit` and `CartCheck`, `Ending` 12567-12668, helpers 167-715 and 861-1200. Weaknesses there can be missed.
- **Failures I could not attribute:** the nine combined three-item runs, and why early-decline stops at e4 without opening e8 in R59-01 (the audit stub listed e8 as open; the code opened e4 and e5).
- **Discarded test:** a first unit-conversion run failed because my stub read "100 cm" as 100. I fixed the tester side and reran; no figure here comes from the first run.
- **Simulator and scenarios:** no defect found. The simulator accepts only single `action` requests; whether the real store accepts `actions` is unknown.
- Race 57 results rest on constructed schemas.

## Isolation record

Text in my context that came neither from my task prompt nor from the files I was assigned. "None of the listed kinds" means: no shopping-agent or competitor names, no scores, pass counts or rankings, no description of another implementation, no suggested findings or causes, no project guidance or memory files.

| # | Item | Kind of text | Listed kinds present? |
| --- | --- | --- | --- |
| 1 | System prompt of the command-line tool I run in | General operating rules: tool use, safety, reporting, subagent conduct, writing speed for time estimates | None of the listed kinds. It names Claude models in general and mentions CLAUDE.md only as a file name; no such file's content is shown |
| 2 | Environment block | Working directory, scratchpad path, OS, date, my model name | None of the listed kinds. The working directory is a project folder under /home that I have not opened or listed |
| 3 | Copied note headed as coordinator background | A wrapper with no content beyond "Earlier messages of this conversation are not shown here" | None of the listed kinds |
| 4 | Copied user words to the coordinator | One line: "check the status and resume working" | None of the listed kinds |
| 5 | Reminder on commit and pull request attribution | Formatting rule for git text | None of the listed kinds. Not applicable: I make no commits |
| 6 | Tool definitions, deferred tool names, two late-added tool notices | Descriptions of available tools | None of the listed kinds |
| 7 | Skill list | One-paragraph descriptions of general skills | None of the listed kinds. It names AI vendors in general, not shopping agents |
| 8 | List of subagent types | Descriptions of helper types I could start | None of the listed kinds for shopping agents. I start none |
| 9 | Server instructions for artifact and document tools, and a short auto-mode note | Usage rules for those tools; permission to use the shell for file work | None of the listed kinds. I do not use those servers |
| 10 | Coordinator message asking for this section | Instruction for this report | It names the listed kinds as categories only; it holds no such content |
| 11 | Second coordinator message, with two copied user words ("resume" and the line in row 4) | Instruction to finish the tests, rerun everything and save often | None of the listed kinds |
| 12 | Notices about finished background tasks | Automated status text about my own commands | None of the listed kinds |
| 13 | Later notices with tool names, server instructions, skill and subagent descriptions | Same kind as rows 6 to 9 | None of the listed kinds |
| 14 | Summary of my own earlier work, written when my context was full | My own notes from this review, with my own test counts for this one agent | Holds only results of my own tests |
| 15 | Short notes on running tests at the same time and on stopping only my own programs | General operating rules | None of the listed kinds |

- Memory files or project guidance seen: none.
- Folder listing: my first command listed four permitted folders. The parent entries showed only link counts (8 for iso/, 11 for the scratchpad), no sibling names.
- None of these items is used as evidence, and none influenced a conclusion.
- Names inside subject.py (for example its prompt persona, class names and model constants) come from the assigned source and are not listed here.
