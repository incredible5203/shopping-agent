# Independent technical review: fork_5, earlier source v14 (earlier.py), compared with v38

Status: COMPLETE. **VERIFIED** = read in the source and shown by a run; **HYPOTHESIS** = not shown. All model answers come from the same documented stub as in the snapshot review. `harness.py` and `patches.py` are the frozen files; `run_src.py` only adds a choice of source file.

## 0. Summary

- v14 unchanged: good stub **0/23**, degraded stub **0/23**. Nothing was untestable and nothing crashed.
- v14 has the same five root causes as v38. With the ending map kept it scores 14/23 with each stub, and fails the same nine scenarios as v38.
- v38 narrowed two defects (the ending map and the blocked cart view). It eliminated none, and I found one new regression.
- **The 0/23 of both versions depends on the simulator's ending texts.** With the real names and values of the nine stores and other constructed texts, the map often survives. In v38 it fails for every text tried in two cases only: `checkout/none`, and the store whose ending takes a second argument.
- 1,077 functions are identical, 51 changed and 10 are new in v38. On the frozen scenarios with the map kept, none of the new functions changed a decision.

## A. v14 on its own (this ranking was written before the comparison)

### A1. Results (Race 58 style scenarios first)

| v14 source | Good | Degraded | Stalled |
|---|---|---|---|
| Unchanged | **0/23** | **0/23** | not run |
| `ends` (ending map kept) | 14/23 | 14/23 | 2/23 |
| All corrections | 23/23 | 19/23 | not run |

| Scenario | Unchanged, good: final, steps, messages, why | Unchanged, degraded: steps, messages | `ends`, good: result, final, steps, messages, why | `ends`, degraded | All corrections, good / degraded |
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

Unchanged, 15 shared-ending scenarios shop for 14-23 steps and cannot end. The 8 separate-ending scenarios stop at step 0.

### A2. Ranked root causes of v14

The execution path is the one described in the snapshot report: `agent_main` (15445), `run` (15296), `read_request` (2519), `first_moves` (6878), `turns` (15373), `gate` (11367), `act` (2131), `dispatch_issue` (2110), `basket_issue` (10877), `finish` (13762), `last_resort` (13834), `decline_now` (13848).

1. **The ending map is discarded (critical, high confidence).** `split_ends` (2594) clears both argument maps for a shared tool (2641) and restores them only if `ending_modes` (2649) accepts the text (2665) and the values (2684-2685). For two tools, `terminal_signal` (2547) puts unknown texts in `unassigned_end` (2631) and `run` returns at 15300.
   - Trigger: R58-01 as it is. Control: R58-01 with `buy/decline` and "Finish the task." passes on the unchanged source. Causal test: `ends` 0/23 -> 14/23.
2. **The cart is called unconfirmed and the view is blocked (high, high confidence).** `note_cart` (12075) does not trust `{"catalog_pid": ..., "qty_total": 1}`, because the echo rule accepts only count keys named qty, quantity, units or count (12112). `act` (2161) refuses the cart view unless name and text match fixed patterns.
   - Trigger: R58-07, R58-08, R59-09, R59-12. Control: R58-01, whose reply lists the rows. Causal test: `echo` or `reader` alone, 14 -> 18.
3. **Requirement and quantity checks reject correct baskets, and one accepts a wrong item (high, high confidence).** `states_needs` (12544) is False for any "at least" need (12562-12563) and compares word sets (12570); `basket_issue` (10885) counts packs as pieces.
   - Trigger: R59-05 and R58-02. Controls: R59-01 (one item) and two single units. Causal tests: `limits` and `packs`, 14 -> 15 each. When the model stalls after the interview and the length is read as "2 m", the code buys the USB-A cable; with `exactfit` it buys the right one.
4. **Messages and steps are spent in the wrong place (high, high confidence).** `message_width` (7938) and `last_width` (7965) ask two properties at once; `ask_keep` 8, `question_keep` 6 (1458, 1461) and `floor=6` (7887, 8190) block the question in a 9-step task; `late_question` (7589) uses the re-approval message.
   - Trigger: R59-03, R58-09, R58-11. Controls: R59-01, R58-08, R58-10. Causal tests: `single` 15, `keepmsg` 15; `echo` 18 -> `echo,asksoon,floor` 19, while `asksoon` or `floor` without the other stays at 18.
5. **Approval is accepted only in fixed phrases (medium to high, high confidence for the code).** `keep_receipt` (11190) needs `consent_question` (11070) and `affirmative` (11028).
   - Trigger: the step worded as "Ask me to approve ...". Control: the go-ahead wording. Causal test: lifting one list 0/4, lifting both 4/4.

Also verified in v14: one 502 on the first Sonnet call causes a wrong decline in 3/3 scenarios (`settle_request`, 1897); three turns without a tool call end the task (15411); a wrong or null price key blocks R59-01; at 30 s per model call R59-10 ends at 302.7 s with the episode open.

Strengths shown on v14: pagination, redirect, stock loss, renamed tools, text-line rows, changed arguments, justified refusals, no order without approval, retries after lost store calls, no state leakage (3/3 pairs).

## B. v14 compared with v38, defect by defect

| Defect | v14 lines | v38 lines | Runs on both | Label |
|---|---|---|---|---|
| 1. Ending map discarded | 2594, 2641, 2649, 2547 | 2780, 2827-2833, 2835, 2713 | Frozen: 0/23 and 0/23. Constructed texts: 74 of 1,371 more survive in v38, none fewer | **Narrowed** (`choice_pair` is new, `closing_pair` is wider) |
| 2a. Cart echo not trusted | 12075, 12112 | 12578, 12619 | R58-07, -08, R59-09, -12 fail in both; `echo` fixes all four in both | Unchanged |
| 2b. Cart view blocked | 2146-2161 | 2239-2255 | View text "Show the basket.": v14 fails and v38 passes with the name `bagList` (R58-07, R59-09) or `BagList` (R59-09). `view_cart` passes in both. The other 21 combinations tried fail in both | **Narrowed** |
| 3a. "At least" never satisfied | 12562-12563 | 13203, 13228 | R59-05 fails in both; `limits` fixes both | Unchanged |
| 3b. Packs counted as pieces | 10885 | 11352 | R58-02 fails in both; `packs` fixes both | Unchanged |
| 3c. Word sets accept USB-A | 12570 | 13235 | Stalled variant buys p-26e96b01bf2e in both; also with 5 short answers | Unchanged |
| 4a. Two properties per message | 7938, 7965 | 8215, 8242 | R59-03 wrong purchase in both | Unchanged |
| 4b. Three step limits | 1458, 1461, 7887, 8190 | 1459, 1462, 8164, 8467 | R58-09 fails in both; all three needed in both | Unchanged |
| 4c. Late question uses the re-approval message | 7589 | 7866 | R58-11 fails in both; `keepmsg` fixes both | Unchanged |
| 5. Fixed approval phrases | 11190, 11070, 11028 | 11683, 11558, 11510 | 4 of 5 step wordings fail in both; phrase table identical | Unchanged |
| S1. Failed call booked at full quote | 1897 | 1905 | 502: 0/3 in both; 429: 3/3 in both | Unchanged |
| S2. Veto loop, then refusal; 3 idle turns end the task | 13762-13865, 15411 | 14447-14546, 16165 | 8 wrong declines in both; stalled 2/23 in both | Unchanged |
| S3. Wrong price key blocks orders | 3643 | 3878 | 2 of 6 cases fail in both | Unchanged |
| S4. Late heavy audit call | 13656 | 14341 | 302.7 s in both | Unchanged |
| N1. Page-fee text blocks the cart | no such code (`page_gap` does not occur) | 2195-2212 (page), 2259-2261 (cart), 2174-2175 (ending) | R59-02 plus "Additional pages cost 0.50 USD.": v14 passes, v38 declines. v38 with the fee code switched off passes | **New regression** |

- **Eliminated:** none. **Displaced:** none. **Worsened:** none of the shared defects.
- **N1 in detail.** v38 refuses the next page, and then, while the pick is "cheapest", every cart edit. In the run the stub repeated a correct cart edit 25 times; each was stopped with the hold "incomplete price comparison" and never reached the store, and the run ended in a decline at step 12 (`fee_hold.txt`). Two guards cause it. Lifting only the cart guard (2259-2261): still a decline, now because the ending is refused 19 times with the same hold (2174-2175). Lifting only the ending guard: still a decline. Lifting both, with the page still unread: the right phone is bought at step 18. The same text on R59-01 does no harm in either version. The simulator charges no fee. If the fee were real, v14 would pay it without asking, so refusing the page is defensible; refusing the purchase and then declining is the defect. How often real stores carry such a text is unknown.
- **Lost strength:** pagination when the search tool's text mentions a page fee (N1). All other strengths are equal in both.
- **Why so little differs.** v38's additions depend on exact field names and phrases (`next_cursor`, `sort_by`, `currency`, `category "X"`, "must be exactly"). With the map kept, its new functions ran hundreds of times on the frozen scenarios and returned only neutral values. `eligible_price` chose the same listing as the older code. `choice_pair` is not counted there, because `ends` replaces its caller.
- **Not exercised, so not labeled:** `answer_fit`, `property_conflict` with a match, `late_match` with a mismatch, `page_limits`, `live_lock` with a reservation, the two-item named pair, the currency-marked choice, `opening_search` with a price-sorted store.

## C. Addendum on root cause 1, both versions

**Real** (from `neutral/raceNN-interfaces.json`): tool names, argument names, observed values, how often an argument was present. **Constructed by me:** every schema detail and every description. `stores.py` calls the source's own `split_ends` with a correct brief. Shared tools: 11 tool texts x 5 argument texts. Separate tools: 9 buy texts x 8 refuse texts. The counts below use the strict schema (enum, required, no extra properties). "Survives" means both calls stay correct and distinct.

| Store | Finishing tools (real) | v14 | v38 | Why |
|---|---|---|---|---|
| 57 w-bbd7e51dbceb | `ConcludeOrder(SearchHow=commit/abstain)`, without the second argument | **None** 0/55 | **Some** 16/55 | v14: "commit" is not in its list. v38: `choice_pair` accepts it with neutral or direct texts |
| same store, with `Justification` in the schema | second argument seen in 48 of 63 calls | **None** 0/55 | **None** 0/55 | Both versions require exactly one property |
| 57 w-67b94f84c8b8 | `TaskEnd(Style=buy/abstain)` | Some 36/55 | Some 42/55 | Values are listed; lost with a colon or equals sign |
| 57 w-e8d0e18f8370 | `wrapUpTask(style=buy/skip)` | **None** 0/55 | Some 16/55 | "skip" is known only to `choice_pair` |
| 58 w-85262b6e066f | `concludeOrder(wayChoice=commit/pass)` | **None** 0/55 | Some 16/55 | "commit" and "pass" are known only to `choice_pair` |
| 58 w-e5163ac589ba | `orderSelection()` / `passOrder()` | Some 12/72 | Some 22/72 | "pass order" is not an ending name in either list for an empty text |
| 58 w-1db6ba0f3b01 | `buy_item()` / `refuse_request()` | Some 21/72 | Some 26/72 | Names are known; texts must match fixed phrases or be empty |
| 59 w-e6548df6c91f | `BuyNow()` / `RefuseOrder()` | Some 21/72 | Some 26/72 | Same |
| 59 w-23bbef6ef5be | `Conclude(UsingType=checkout/none)` | **None** 0/55 | **None** 0/55 | "none" is in no list of either version |
| 59 w-e745401595d8 | `conclude_request(using_type=buy/cancel)` | Some 36/55 | Some 36/55 | Values are listed; lost with a colon or equals sign |

No store survives every text in either version.

**What does not depend on the description:** the value pair `checkout/none`; the second argument of `ConcludeOrder`; in v14 also `commit/...` and `buy/skip`. **What does depend on it:** everything marked "Some".

More results:
- **Both texts empty.** Survives in both versions for `TaskEnd`, `conclude_request`, `buy_item/refuse_request` and `BuyNow/RefuseOrder`. Fails in both for `commit/abstain`, `buy/skip`, `commit/pass` and `checkout/none`. For `orderSelection/passOrder` only the refusal is lost.
- **The argument's own text matters.** "commit or pass." on the argument blocks `choice_pair` in v38, even when the tool text is neutral.
- **Schema.** Without an enum, no shared tool survives in either version. Without `additionalProperties: false`, `choice_pair` never accepts, so v38 falls back to v14's counts.
- **Full runs, unchanged sources** (`stores_e2e.py`; shared tools on R58-01, separate tools on R58-10). The outcomes match the direct test. With the simulator's texts all nine stores fail in both versions. `concludeOrder` commit/pass with "Finish the task." passes in v38 and stays open in v14. `Conclude` checkout/none stays open in both for all four texts tried. With `ends`, `ConcludeOrder` with `Justification` passes in both, so the second argument harms nothing else in this scenario.
- **One ending lost.** If only the buy tool is lost, both versions decline a feasible order (3/3 stores). If only the refuse tool is lost, orders work, but a justified refusal stays open after 19 steps (3/3 stores).
- **One-argument assumption.** Only `ConcludeOrder` breaks it. Of 63 calls 60 were applied and 3 refused. Only 48 carried `Justification`, so at least 12 calls were applied without it and it looks optional. That it is in the schema is inferred from the calls.
- **Cart replies (root cause 2).** Three real stores answer a cart edit with only an id and a count: `units_total` (57 w-67b94f84c8b8), `qty_total` (58 w-e5163ac589ba), `item_amount` (59 w-e6548df6c91f). None of these keys is on the accepted list in either version, so this half of root cause 2 does not depend on the simulator's wording. The blocked view does.

## Later corrections to the snapshot report

1. **Trigger of root cause 1 (correction).** The snapshot report counted 4 of 17 wordings as passing, and `commit/pass` as failing with a neutral tool text. My test had kept the argument text "commit or pass.". With that text empty or neutral, v38 passes `commit/pass`, `buy/skip` and `commit/abstain` (without a second argument). The cause, branch and fix do not change. Evidence: `stores_v38.json`, `stores_e2e_v38.json`.
2. **Reach of the 0/23 (clarification).** It is a result for the simulator's texts. It must not be read as the expected result on the real stores, whose texts are unknown.
3. **Cart view (clarification).** In v38 the view works when the tool is named like `bagList` and its text is "Show the basket.".

No ranking, causal test or recommendation of the snapshot report changes. Two acceptance tests should be added to its item 1: the pair `checkout/none`, and an ending tool with an optional second argument. One more recommendation for v38: a page fee should not end in a silent decline. Change both guards (2174-2175 and 2259-2261) together; changing one is not enough. Buying without the unread page can miss a cheaper item, so the shopper should be asked about the fee, or told that the comparison is incomplete, before the order. Accept when R59-02 with the fee text buys the right phone and no paid page is read without approval.

## Gaps

- v14 code not read: the same regions as listed for v38, except where the function comparison showed a change. The 51 changed functions were read as differences, with long lines cut.
- The comparison says what the code does under a stub. It does not show which version does better with real models or real stores.
- The official descriptions and schemas are unknown. The per-store counts depend on my choice of texts; only "none" and "some" should be used, not the ratios.
- The stalled stub was not run on v14 with all corrections, and neither version unchanged.
- Not attributed: the four failures of the degraded stub with all corrections (R58-09, R58-11, R59-03, R59-12), the same as for v38. I did not trace why the unit "USD cents" fails with the approve wording in both versions.

## Isolation record

| # | Item | Kind of text | Short quote | Flags |
|---|---|---|---|---|
| 1 | Background blocks from the coordinator session | Two one-line user requests and a placeholder | "check the status and resume working" | None |
| 2 | Assistant system prompt, subagent rules, environment block, attribution reminder | General operating instructions; general AI model names; a project path under /home that I did not open | "Working as a subagent" | No shopping agent names. Guidance files named only as a concept |
| 3 | Tool, connector, skill and agent-type documentation, including a second long listing late in this phase; mode and run-time notes | Product documentation | "Available agent types" | None about this project |
| 4 | Coordinator messages, including the one that assigned this phase | Instructions | "accepted as frozen" | States the version names and that the sources are one family. No results, ranks or causes |
| 5 | Notices that large output was saved under /home, with short previews of my own assigned sources or comparison | Tool notices | "Output too large" | None. I did not open those files |
| 6 | File-change notices, requests to summarize, and my own context summaries of both phases | Housekeeping | "ran out of context" | My own findings only. The last summary names a transcript path under /home that I did not open |

No guidance or memory file content, outside score, ranking, competitor name, description of another implementation or suggested cause is in my context. None of these items was used as evidence or influenced a conclusion. The interface files also hold task and episode counts; I did not use them.

Nothing was written outside `work/` in this phase. `problem_pack/__pycache__` from phase 1 is still as I reported it.

## Files

In `/tmp/claude-1000/s/391201569130/scratchpad/iso/fork5/work/`: `results_earlier.json` (46 records, v14 unchanged), `e14_*.json`, `v14/` (the phase 1 variant scripts with only the source path changed, and their results), `ast_diff.py`, `ast_diff.json`, `stores*.py`, `stores_*.json`, `refuse_*.json`, `gen_new.py`, `new_*.json`, `probe_fee.py`, `fee.txt`, `probe_fee_hold.py`, `fee_hold.txt`, `probe_new38.py`, `new38.txt`, `probe_refuse.py`, `verify_earlier.py`, `FREEZE_EARLIER.txt`.
