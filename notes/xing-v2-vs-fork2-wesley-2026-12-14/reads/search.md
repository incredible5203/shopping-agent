XING v2 SEARCH AND PICK-RULE HANDLING, AGAINST fork_2 v17 (static read only; nothing run or imported)

Notation: "X n" = line n of the XING v2 agent.py; "F n" = line n of fork_2/agent_v17.py. Lineage words (new / changed after A4 / same since Ken8) are from unit_trace.out.

WHAT I READ AND DID NOT READ
- XING, read in full: every function and helper named in the task, plus Cairn.run/turns/run_calls/act/take_note/check_cart/others/offered/ready_to_ask/km_interview/slice_hold/shows_need/free_text_lines/audit_order/replacements/join_opens, KmAsk.act_now/interview/late_question/search_template/value_words/value_template/value_search/long_list/value_pages/read_on/cap_template/unnamed_cap/shelf_args/cap_keys/cap_modes/widen/widen_singly/read_shape/paging/take_note, and constants X 1-360, 2901-2908, 3521-3748, 4682-4701, 12469-12618.
- XING, NOT read: pointer chains (trail, early_trail, walk_link, find_link), gate, reread_offers, find_sold, proof_hold, pointed_lines, review_buy, last_chance, _v18_complete, _v21_end_plan/_replan, screened, pair_fits, open_rows, the interview's question planning and hearing, record parsing helpers.
- fork_2 v17, read in full: SearchStore, SearchDepth, SearchCaps, SearchRank, SearchHunt, SearchOpening, SearchQuery (F 4082-7557), CatalogPages (F 3472-3684), _Limits (F 1569-1764), run_calls/call_reply/buy_holds/refuse_holds/carry_out/run/late_fit (F 13221-13803), Interview.ready_to_ask/interview/late_question/late_value_search (F 7579-7731), take_note (F 3917-3980), check_cart/verdict_listings (F 11610-11728), cheaper_fits, stated_fit, early_line, silent_hold, item_pick, status.
- fork_2, NOT read: Follow bodies (outline only: it is the pointer-chain and shop-sweep follower, not pick-rule search), Chains, Ending, CartFit, ruled_out, ranked_fits, audit, _EnvLane.foresee. control/agent_v8.py (sasu_v8) was not opened.

0. IN BRIEF
1. The skeleton is the one we already have. Opening gate and queries, cap_template/cap_keys/cap_modes, the 24-step hunt, the 2-page auto batch, wider_hold, cheaper_rows, cheapest_here and value_search exist in both with mostly identical constants.
2. What XING adds on search:
   - whole-result reads of small searches that name a requirement value (value_ahead);
   - code-run value probes for every item after the first interview;
   - a price-capped category listing as fallback when a post-reveal search is too long to page (long_list);
   - a cheap descending price-cap walk at the checkout call, with a probe that can prove an unnamed numeric argument is a price cap;
   - re-pick routines after store notes (u1_repick with three search modes, _v22_best_repick, _v22_budget_rows);
   - page budgets typed by rows per page and task length (V22);
   - small query changes (typed all-values query, rewrites on tasks over 60 steps, split spelling, same-search memo).
3. Pick-rule enforcement is lighter than ours. At the checkout call XING opens the 2 cheapest unread rows below each cart line, shows a judge a cheapest-first list of up to 15 other listings, and holds only if the judge or a code check names a cheaper fit. It never holds the checkout to make the model open every cheaper row; fork_2 does (F 13554-13560).
4. For one-item tasks neither agent's code searches before the first model turn. Outside the search code but relevant to "what is done with rows on screen": XING's loop model is haiku-5.5 with reasoning effort "high" and 8000 tokens on tasks under 60 steps, and no effort parameter on tasks of 60 or more (X 9-13, 5528-5529, 5544-5545, 2771-2776, 12407); fork_2's loop is haiku-5.5 at effort "low", 6000 tokens (F 148, 1789).
5. I found no world-specific trick (no tool names, no fixed sort order). The regularities it does lean on are in section 8.

1. THE OPENING (before the first model turn)
Order in run() (X 12339-12372): brief by model (X 5690-5712), profile (_v22_start, X 4737-4762), absorb the store's opening note (X 12348-12351), first_moves (X 12352), not_x_pass (X 12353), then the first model turn (X 12364-12365).

Gate (X 7762-7764): first_moves returns '' unless a word-search template exists, max_steps >= OPEN_MIN_STEPS = 20 (X 3559) and items >= OPEN_ITEMS = 2 (X 3561).
- One-item tasks, and tasks under 20 steps: the code runs no search. The intro tells the model to search and open several listings (X 12363).
- At step 0 the template comes from the brief's "search_words" (X 8257-8266), else from the schema: exactly one free-text argument named like QUERY_WORDS, mode enums resolved (X 8267-8282).

Step ceiling: stop_at = step + left - tail - free messages - 2 per item (OPEN_LATER) - 5 (HUNT_KEEP // 2) (X 7768).

Queries per item (X 7774-7782):
- wanted = values of the item's musts that are not pointer requirements and not own-model fits, at most 3 words, no OPEN_NOT word (not/no/at most/at least/under/over/or/same ..., X 3564).
- A "yes/true" value is replaced by the property's name (_v14_query_value, X 4599-4606).
- The words "or" and "of" are removed (_v18_plain, X 2165-2175).
- noun = the item name if 3 words or fewer, else its last two words (X 7777; V14_QUERY_NOUN is off, X 206).
- tries = [all values + noun, only when the item has more than 2 searchable values and the store is not any-word (_v16_full_query, X 2488-2495)], then [first 2 values + noun] (the "lead"), then [noun].
- A "figure + noun" query is computed but never sent: V18_NO_FIGURE is on (X 315, 7779-7781).

Pages per query (X 7785-7829):
- All-values query: one page only (X 7798-7799).
- Lead query: value_ahead, else more_pages (X 7805-7806; budgets in section 4). On a cheapest task that paged, it reads on until first page + pages = _v22_open_pages (X 7807-7821): 4 on short tasks; on tasks of 60+ steps max(4, min(1 + free pages, 12 // rows per page + 2)) (X 4940-4944).
- Otherwise _v16_more_rows (X 2342-2370): on short tasks one next page if the item has fewer than 6 rows (more_rows_for_keys, X 7881-7893); on 60+ step tasks up to 4 pages until the item has max(6, min(15, (max_steps // items) // 2)) rows (_v16_open_each, X 2334-2339), cut once the item has 6 rows and a third of the steps or 60 s are used (X 2353).
- A query whose first page is under 50% the item's kind is not paged, except the last query (_v18_skip_pages, X 2178-2193; V18_KIND_SHARE 0.5).
- Querying an item stops when it has its row count (_v16_open_done, X 2529-2535, 7826).

Rewrites (X 7783-7784, 7830-7860; _v14_rewrites X 4647-4679): one extra query per item in head-noun-first form ("noun value", "noun property number", units joined as "15cm"). Only when max_steps > 60, strictly (V14_REWRITE_SHORT 60, V14_REWRITE_EACH 1, X 211-212).

Listings opened (X 7861-7870): only if a question tool exists and a message is free. widen() repeats until every item with rows has OPEN_EACH = 6 opened records, or max_steps // 5 steps are used.
- With a compare tool: one batch per call, min(maxItems or 4, compare room) (X 7906-7952).
- Singly (X 7954-7975): up to 6 per item for 2 items or fewer, else 4, first 4 per item round-robin; cheapest tasks sort by price, then all by overlap with requirement words.
- Opening stops when left <= max(22, 60% of max_steps) for the first batch and max(30, 60%) for the second (_v18_widen_keep, X 2271-2276; V18_ASK_SHARE 0.4). On 35 steps that is after step 13; on 60 steps after step 24.

not_x_pass (X 7438-7521; same since Ken8): runs for every task while clock <= 100 s, with step budget max_steps // 10. For the first "not X" must of up to 2 items it collects the other values of that property from opened listings, searches "[one other value] value noun" for the 2 most frequent (up to 3 pages each) and opens up to 2 hits. With nothing opened it needs budget >= 5 to open and >= 6 to search (X 7473, 7477), so on a one-item task under 50 steps it does nothing.

One-item tasks: the first code-built searches come at the interview. ready_to_ask (X 8039-8049) fires at 3 x items + 1 opened listings (one fewer on a short one-item task with 2+ messages, _v22_ask_opened X 5205-5210) or at step max(8, max_steps // 4). KmAsk.interview then opens listings itself through widen (X 14663), up to 6 for one item.

2. PRICE-SORTED PAGES
Decision: price_sorted (X 6239-6245) calls _v14_sorted (X 3505-3520; V14_PRICE_ORDER on, X 193).
- A page counts only with 3 or more rows, all priced.
- 5 or more non-decreasing prices: sorted (V14_SORTED_MIN 5, X 213).
- 3 or 4 non-decreasing prices: sorted only when at least 4 distinct earlier pages rose and none did not (V14_SORTED_VOTES 4, X 214). Votes are one per distinct page (_v14_page_vote, X 3488-3502), also cast from every search observation (_note_ranks, X 4133-4148).
- A separate tally in _v22_seen (X 4799-4803) types the store "price" order after 2 rising pages and no other page; one non-rising page makes it "mixed".

When the page is sorted, cheapest pick only:
- no automatic next pages: value_ahead X 10761, more_pages X 6453, fresh_search X 10836;
- the cap walk stops as complete: X 1714, 1744, and list_below X 6752;
- store type "sorted" keeps the 36-row window (X 4847, 4921).
The model is not told the page is sorted. When not sorted it is told "in no price order" (X 6460) and gets "buyable rows here, cheapest first" (cheapest_here, X 6504-6511, 12152). The hunt and the post-reveal value_pages do not consult the sort (X 7107-7121, 15299-15323).

3. THE PRICE-CAP MACHINERY
Detection from schemas and use (same since Ken8/A2):
- Cap argument (cap_keys, X 6681-6690): a numeric argument whose name has no CAP_NOT word (result|row|page|count|size|num|item|step, X 3616) and no CAP_LOW token (X 3618). Priority: proven by use; named like CAP_ARG (cap|max|maximum|ceiling|under|up_to|at_most, X 3615) and priced (CAP_PRICED, X 3617); priced; named.
- Department argument (shelf_args, X 6649-6679): a free-text argument named like SHELF_ARG (X 3626), else exactly one argument proven by use: sent alone, and all of 2+ returned rows carry that value as their category.
- List mode (X 6621-6642): for each enum argument, the mode cap_modes saw working; else the mode of an earlier department call without words; else the single option named like LIST_MODE (X 3627); else, for a single required enum, the one option never used with words.
- cap_template (X 6614-6647) needs exactly one cap key and one department argument on some tool. It scans every tool, not only search.
- Proof by observation (cap_modes, X 6692-6718): a call is False if a shown price exceeds the number; True if the chance that that many rows of those departments all fall under it is below CAP_CHANCE = 0.05 (X 3620).
- cap_ignored (X 6484-6502) tells the model when its own capped search was not applied and which mode to use.

Probe (new; V17_CAP_PROBE on, X 284): when no template exists, _v17_probe_plans (X 1510-1543) proposes (department argument, numeric argument) pairs on the search tool.
- Any numeric argument that is not the page key and passes CAP_NOT/CAP_LOW is a candidate.
- Department candidates are ordered by earlier use, then position in the tool description (_v17_shelf_order, X 1555-1565); enum values come from _v17_list_mode (X 1489-1507).
- First probe call lists the cart line's department with cap = int(price) + 1 (X 1679). It "fits" if rows come back, all priced at or under the cap, all of that department (X 1712).
- Proven at once if the chance is under 5% (_v17_chance, X 1546-1552, 1729). Otherwise the pair is "held" and a second, lower call proves it: fitting rows or an empty reply (X 1717-1721, 1729-1732).
- A misfit rules the pair out (X 1722-1728). At most V17_PROBE_CALLS = 3 probe calls per task (X 290, 1686). Proven templates are returned by _v17_proven (X 1481-1486).

The walk below the cart line (_v17_walk X 1610-1642, _v17_walk_line X 1645-1774; new; V17_WALK_FIRST on, X 286):
- When: at the model's checkout call with more than 2 steps left (X 11879-11887), needing left > tail + 8 (V17_WALK_KEEP 3 + V17_WALK_CALLS 5). After a refused checkout with keep 3 (X 12185). After a refusal with a price change, on lines re-read since (X 12182, 12205-12209). Only pick == cheapest, with a category key and a price key (X 1612-1616).
- Per department of the cart, from its dearest line, lines priced under 2 skipped (X 1617-1628).
- Each call is one step: department + cap. First cap is the largest integer below the line's price (X 1674-1677). Each next cap is one below the lowest price the last call showed (X 1757-1761).
- Stops: empty reply (X 1742); the page shows the whole set or is price-sorted (X 1714, 1744-1746); the set fits in two pages, then one more page is read (X 1747-1756); cap below 1; or 5 calls in this invocation (X 1682). State is kept per department, so a later checkout call resumes (X 1650-1658, 1765-1766).
- It is a descent to the department's cheapest listing, not a sweep of everything between. Its sentence names one listing: "the cheapest listing of that kind is X at P; check it against the requirements in force" (X 1597-1607).
- That text reaches the model only if the checkout is then held (X 11889-11893, 11970). The rows reach cheaper_rows and the judge in any case.

Older walker list_below (X 6720-6763; changed after A4): same descent, at most WALK_CALLS = 4 per line (X 3625), needs cap_template (not the probe's result) and paging info. Called from cheaper_rows (X 6774) and u1_repick (X 6824). Lines the new walk covered are skipped through self.capped (X 6729, 1657, 1769).

After a reveal: KmAsk.long_list (X 15228-15297) lists the item's category at or below (lowest price among its cart lines and candidates) - 1, else the budget. It halves the cap up to twice while the set is still more than "walk" pages, then reads the pages. Only when the result set cannot be paged through (X 15238-15243).

Model-facing: the prompt says to list the category below the price of the current best pick when a search takes a maximum price (X 3643); swap_hint repeats it after a sell-out (X 11042-11043).

Store with no cap argument: probe plans are empty when the search tool has no candidate numeric argument (X 1526-1528), so the walk spends 0 steps (X 1664-1665); list_below and long_list return at once (X 6723, 15248). What remains: paging at each search, the word hunt at checkout (hunt_cheaper), wider_hold if the hunt spent nothing (X 6513-6518, 7004-7005), and after a dropped requirement _v21_drop_search (X 6831-6834).

4. AUTOMATIC STEPS VERSUS THE LOOP MODEL; PAGE BUDGETS
Hooks on every model search (X 12102-12109), each next page one step:
- value_ahead (X 10747-10783; picks cheapest and any, not most/least): first page of a word search whose first 4 words contain every non-stop word of some requirement value (named_values, X 10691-10703). Reads pages_wanted (X 10739-10744) more pages.
  - Cheapest: the whole set if it has at most the window's rows, else nothing here (X 10742, 10765).
  - Any: up to 3 pages in all, for sets of at most 60 matches.
  - Task budget: KM_CHEAP_PAGE_BUDGET 10 / KM_VALUE_PAGE_BUDGET 8 pages (X 12580, 12571; page_room X 10728-10734). On cheapest tasks with 2+ items, a per-item share (_v17_item_room, X 1783-1791).
  - Stops when left - tail < 12 + 2 x items, or after 200 s (read_pages, X 10705-10726).
- more_pages (X 6440-6482; cheapest/most/least; skipped when sorted): reads "each" pages, 2 by default, within a task total of AUTO_PAGES = 6, keeping 12 steps; else gives a hint.
- page_ahead (X 6247-6282; pick any): after the model itself pages, up to AHEAD_PAGES = 2 more while left - tail >= 20.
- last_page_first (X 7360-7389), shorter_search (X 7411-7434: first 2 non-code words after an empty search of 3+ words), split_search (X 10844-10873).
- v15_burst (X 6408-6438): only tasks of 60+ steps with 2+ items. Reads 1 next page (pick any, set up to 8 pages) and opens the 2 best unread rows. Bounded by max_steps // 6 steps in total and 12 kept (X 6287-6289).

After the first interview:
- KmAsk.value_search: budget min(8, left - tail - 8) (X 15137); up to 2 searches per item, pages, up to 3 opens.
- value_probes: budget 12 (cheapest) or 8, minus the steps the interview already spent on searching and opening (X 10905, 8099).

At the checkout call on a cheapest task, in this order (X 11879-11982):
1. walk, up to 5 calls per department;
2. hunt_cheaper (X 6975-7006): up to HUNT_STEPS = 24 searches, room = min(24, left - tail - 10 - 2 x items), needs room >= 3; plus up to 12 unread pages of earlier searches when spare; at most HUNT_ROUNDS = 2 per task, one more after a refusal;
3. wider_hold, once, only if the hunt spent nothing, needs left >= 14 + 2 x items;
4. re-read of the cart offers, one cart view;
5. cheaper_rows (X 6765-6787): list_below, then opens the 2 cheapest unread rows below each line, at most 6;
6. judge;
7. cheaper_fit_hint.

At a decline: hunt_fits (X 7187-7243), _v14_open_unread (up to 4 opens, X 3352-3390), audit.
The model keeps all first searches on one-item tasks, all cart writes, and every decision to open beyond these.

V22_PAGES (on, X 4683). It applies always on tasks of 60+ steps; on shorter tasks only after a message has gone to the shopper (X 4895-4904).
- Rows per page: largest full page seen, else "N rows a page" in the tool description, else 12 (X 4879-4884).
- Free pages: half of (left - tail - 8 - free messages), divided by items without a cart line (X 4887-4892).
- Page budget: 10 cheapest / 8 other, x2 if rows per page <= 4, x2 if long: 10/20/20/40 and 8/16/16/32 (X 4907-4912).
- Store type (X 4845-4855): lone, sorted, capped, sweep (ranked pick and totals shown), plain.
- Window = rows a set is read to (X 4915-4937):
  - lone, sorted, capped: unchanged, 36 rows for cheapest; 3 pages and at most 60 matches otherwise.
  - cheapest or sweep: unchanged when pages hold more than 4 rows on a short task; else max(old, min(rows x (room + 1), 96)).
  - plain: max(3 pages, min(36, or 72 if long, rows x (room + 1))).
- more_pages batch: 4 instead of 2 on small pages; total 6 x2 small x2 long (X 4955-4960).
- Post-reveal walk: 4 pages, x2 small, +2 long, capped by free pages (X 4947-4952).

5. PICK RULES: REPRESENTATION AND ENFORCEMENT
Representation: brief["pick"] in cheapest/most/least/any, plus "pick_measure", read once by the brief model for the whole order; there is no per-item pick (X 3650, 5699).
- Ledger: "pick: the cheapest listing that fits (lowest price)", plus for 2+ items "this holds for every item" (X 5870-5876, 1382-1386).
- System prompt CHOOSING section (X 3643).

During search (cheapest):
- widen opens price-first (X 7966-7967);
- cheapest_here after each search;
- v15_picks, probe_line and value_search sort by price (X 6398-6404, 10889-10890, 15189-15190);
- whole-set reads and the cap paths above.

At checkout (cheapest):
- check_cart (X 9653-9696) calls a judge, sonnet first for ranked picks (X 9672-9679), with "OTHER LISTINGS SEEN INSIDE THE BUDGET (cheapest first; ROW = only its search row was read)".
- That list is _v14_cheap_view (X 3393-3419; V14_CHEAP_VIEW on): up to 15 listings of a requested kind inside the budget, of which up to 5 unread rows (V14_VIEW_ROWS, X 215).
- The judge may name "better" ids, which holds the checkout (X 11967-11972).
- cheaper_fit_hint (X 10980-11024): code-only. An opened, buyable, cheaper listing of the cart line's category, inside the budget, whose record shows every requirement (shows_need, X 10621-10638), gives a hold naming the swap. At most CHEAP_HOLDS = 2; skipped for items in a fit pair.
- cheaper_set (X 9303-9372): for fit pairs, finds the cheapest device-plus-parts set, has the judge pass it, and swaps the cart itself; at most 2 tries. cheapest_sets (X 9435-9459) only prints the 2 lowest sets in the fit plan.
- If none of these fires, the checkout runs in the same call.

Most/least:
- _v16_measure_at (X 1152-1169) reads the measure: the price if the measure is a price word, else the first number under the attribute key that names it.
- _v16_by_objective (X 1177-1190; V16_OBJECTIVE on) orders ids by it within the majority unit. Used for the judge's list (X 9172-9173), the rescue plan (X 1227), the decline review (X 11430-11432) and _v22_budget_rows (X 5097).
- slice_hold (X 10511-10591), once, at the checkout call: for an item with an "at least N" requirement it searches "noun N+1 ... N+8", opens rows whose title carries the figure, and ranks them by the measure.
- more_pages pages ranked picks; value_ahead does not (X 10750).

Re-pick triggers (take_note, X 9018-9084 and KmAsk X 16052-16132; a model call classifies each store note):
- Price moved on a cheapest task: u1_due, u1_price (X 9062-9068).
- Dropped requirement or budget change on a cheapest task: u1_due with the items touched and the dropped texts; wider_hold and cheaper_rows are re-armed (X 9071-9078).
- Most/least with a drop or budget change: v22_best_due (X 4990-4992).
- Raised budget on a non-cheapest pick: v22_budget_was (X 4976-4979).
- An added requirement sets none of these. It only bumps the version, which re-arms the judge, cheaper_rows and the hunt mark (X 9081, 9638, 6768, 6976).
- All run at the end of the tool call that carried the note (X 12199-12204).

u1_repick (X 6790-6873):
- Search mode: with 10+ spare steps and a cap template, list_below; else one capped sweep for a one-item task whose item has no requirement left (_v15_one_sweep, X 1052-1073; V15_LATE_SWEEP on); else with no cap, _v21_drop_search (X 642-702): re-runs up to 2 earlier searches of the item with the dropped value's words removed, plus more_pages.
- Then opens up to 3 cheaper unread rows per line and lists up to 6 cheaper listings to check.
- If there are no cart lines and the budget rose, u2_new_budget (X 6876-6899) opens up to 2 and lists listings between the old and new budget.

_v22_best_repick (X 5015-5038): the same drop search, and a note to re-compare the measure.
_v22_budget_rows (X 5072-5103): names rows and proven listings that now fit the budget.
After a refused checkout on a cheapest task: walk, hunt_cheaper(True) with room min(8, ...), and cheaper_rows (X 12183-12190).

6. AFTER A REVEALED VALUE; QUERY CONSTRUCTION
KmAsk.value_search (X 15130-15209), for items whose answers gave a value (X 14698-14700):
- Queries: all the item's plain values joined, one-word and amount values first; then the same without the last stated value; a single value is tried as "value + item name" (X 15145-15149).
- Cheapest: reads all further pages if they number at most min(budget - 3, walk) (value_pages, X 15299-15323); else long_list (section 3).
- Opens up to 3 rows of the item's kind inside the budget, cheapest first, home label first (X 15187-15196).
- If the search found no listing of the kind, the set was whole and no seen listing states the single new value, the value is removed from the requirements as unusable (X 15201-15206).

value_probes (X 10899-10978; once, after the first interview; off in lone stores):
- Per item, for the first 2 values, told first: "v1 + v2 + noun" when 3 words or fewer; an all-values probe when more than 2 values (_v16_full_probe, X 2498-2507, one page); each single value + noun; split spellings.
- Queries are cut to KM_STORE_READS = 4 words (X 2513, 12582); the noun is the last word of the item's home label.
- Each is a fresh_search (X 10818-10841), with whole-set paging for cheapest.
- Output per probe: up to 8 buyable rows of the kind, cheapest first.

Query details:
- value_words (X 8214-8229, 15075-15093) drops values with limit or negation words; "at least N" floors are kept only when the shopper told them.
- No learned word cap: V14_WORD_CAP is off (X 196); the fixed cut is 4 words.
- learn_words (X 7523-7559): any-word versus all-word votes from pairs of first-page searches where one word set contains the other and counts differ; one-word hit counts; id-order votes. Only searches made through Cairn.act vote (X 7344); the interview engine's do not (X 14532-14538).
- store_vocab and split_word (X 10785-10816): a word of 8+ letters is also searched split in two when a half of 5+ letters occurs in more than one listing.
- _v20_reuse and _v20_keep (X 498-545): the same search at the same store state returns the stored result without a step, once per real search, until something is carted.
- In the hunt: stem choice among values + noun, values, noun (X 7134-7151); unit-joined and split forms (HUNT_FORMS 2); sizes taken from the 3 cheapest titles (cheap_sizes, X 6957-6967); title words found in 2 rows up to 60% of rows (hunt_words, X 6932-6955); an in-range figure as listings write it (_v14_range_seen, X 3241-3301); stale-value skip (_v14_stale, X 2911-2927); known-set stop or jump (_v17_set_jump, X 1837-1865).
- Hunt paging goes on while a page brings 5+ new rows of the item, or the set has 49 rows or fewer (X 7114).

7. fork_2 v17 COUNTERPARTS AND DIFFERENCES
Counterparts by point:
1. Opening: first_moves (F 6953), opening_queries (F 7009), more_rows_for_keys (F 7148), early_pages (F 7158), edge_pages (F 7050), widen_opening/widen/widen_singly (F 7021/7195/7249), judge_store/single_moves (F 4158/4249). Same gate (F 6955, 44, 1584).
2. Sorted: price_sorted (F 3351-3353), used only in more_pages (F 4812); walk_below has its own 3-row check (F 5233-5234).
3. Cap: cap_template (F 5394), cap_keys/cap_group/unsaid_numbers (F 5440-5467), cap_modes (F 5469), shelf_by_use (F 5335), probe_shelf (F 5361), coverage (F 5505), walk_below/walk_deeper (F 5180/5241), list_below (F 5627), first_lines (F 5711), change_walk (F 5740), unsaid_hold (F 5650).
4. Paging: more_pages/read_next_pages (F 4794/4824), deep_on/deep_any/deep_several/change_any (F 4921-5055), unread_pages/read_set (F 5154/5129), hunt_cheaper/hunt_item/read_through (F 6426/6557/6478), hunt_fits (F 6766).
5. Pick: item_pick (F 2858), cheaper_rows/read_below_cart/cheaper_picks (F 5775-5816), judge_rows (F 5841), below_cart (F 6106), check_cart/verdict_listings/cheaper_fits (F 11610/11707/10723), late_fit (F 13222), early_line (F 12086).
6. Reveal: value_search/pages_ahead/single_values (F 7451/7512/4432), late_value_search (F 7728), silent_hold (F 12863).

(a) XING v2 does, fork_2 v17 does not:
- Whole-set read of a small value-named search at any model search (value_ahead). Ours reads 2 pages per ranked search, 6 per task (F 4814-4817), plus a continuation while pages show cheaper new rows (F 4848-4855).
- page_ahead; split_search and split spellings; v15_burst.
- value_probes for every item after the interview.
- long_list: capped listing fallback after a reveal.
- A probe that proves an unnamed numeric argument as a cap, and the cheap descending walk at the checkout call. Ours probes only the department argument (probe_shelf, at most 2) and treats a lone undescribed number as the cap without a probe (F 5450-5460).
- u1_repick's "re-run the earlier searches without the dropped words"; u2_new_budget; _v22_best_repick; _v22_budget_rows; slice_hold for most/least; measure ordering.
- cheaper_fit_hint (code-only hold) and cheaper_set (set swap for pairs). Ours prints cheapest_sets (F 11224) but has no swap.
- The judge's cheapest-first view including unread rows. Ours shows the judge only opened cheaper listings that code has not ruled out, at most 5 (F 11717, 1632).
- not_x_pass; typed all-values opening query; rewrites; yes-to-property-name; dropping "or"/"of".
- _v20_reuse inside act(). Ours answers a repeated model search with "Not run" text (known_result, F 6349).
- _v14_dear: no-step refusal of the first open of a listing priced over the whole budget (X 3331-3349, 11821-11824).
- Vote-based sorted detection; V22 typed budgets.
- Dropping a told value that no listing states (X 15201-15206).

(b) fork_2 v17 does, XING v2 does not:
- Store mode measured by a one-word probe on any multi-word search, including one-item tasks (judge_store, F 13631), and the single-word regime (single_moves, single_stated, single_values) with status text (F 2914-2917). XING's any-word detection is by votes, with a probe only in the multi-item opening when the lead query matches 200 or more (X 7656-7676).
- Paging reach (order_reach, count_probe, F 4102-4118, 6698-6743).
- Coverage ledger (coverage, claim_sets, category_read) and a cap walk that bisects toward whole coverage under the line (walk_below, F 5180-5228).
- The walk right after the model carts (after_cart/first_lines, F 13338-13345, 5711-5723).
- A checkout hold that lists every cheaper unopened row (F 13554-13560).
- Row judge by model (judge_rows, open_order, row_mark).
- Opening early_pages for cheapest, up to min(7, steps // 5 // items) pages (F 7166), and edge_pages.
- Deep reads when no shown listing meets the stated rules.
- unsaid_hold, maker_misuse, strip_dead/probe_code, known_result's every-word proof, query maxLength fitting (fit_query).
- near_hold, rank_unstated, silent_hold, refusal_repair, refused_again, late_fit with automatic swap and checkout.
- early_line: provisional cart for cheapest (F 12086-12135).
- Per-item pick and budget (F 1524-1525, 2858-2865); version-aware known_page (F 3649-3652).

(c) Constants only:
- Sorted page: XING 5+ rising, or 3-4 with 4 votes; ours any 3+ rising page.
- Widen keep: XING max(22, 60% of steps) and max(30, 60%); ours min(22, steps x 11 // 20) and min(30, steps x 3 // 4) under 60 steps, 22/30 from 60 (F 1721-1722). On 35 steps XING stops opening at step 13, ours at 16; on 60 steps XING at 24, ours at 38.
- Widen head: XING 4; ours 3 under 60 steps (F 1628).
- Hunt idle: XING 4 (X 3574); ours word_idle 3 (F 1638). Hunt after a refusal: XING room 8 and 225 s; ours 232 s (F 1676).
- Cap walk: XING 5 calls per department per call; ours half of the spare steps shared among lines (F 5115-5118, 5639).
- Post-reveal pages: XING at most 4 (8 on small pages, +2 long); ours all remaining pages if fewer than the budget (F 7514-7517).
- Value-search room, keep and budget are the same (12 / 8 / 8).
- CAP_ARG: Cairn's adds "at_most" (X 3615; KmAsk's does not, X 12644); ours has none (F 71), but also reads the argument's description for price words (F 5449).
- Time: XING wind-down 200 s, last turn 255 s for all tasks (X 3600-3601); ours 175/240 from 60 steps (F 1669-1670).
- Spend: XING soft 0.055, hard 0.07 (X 17-18); ours hard min(0.8 x 2 / 30, 0.8 x 5 / 90) - 0.0067 = 0.0377, soft 70% (F 25-29).
- Loop effort and tokens: section 0, point 4.
- Identical: OPEN_MIN_STEPS 20, OPEN_ITEMS 2, OPEN_EACH 6, OPEN_SHARE 5, OPEN_LATER 2, HUNT_STEPS 24, HUNT_KEEP 10, HUNT_ROUNDS 2, HUNT_PAGE_NEW 5, HUNT_WHOLE 49, HUNT_FORMS 2, auto pages 2/6 keep 12, wider_hold 14 + 2 per item, cheaper opens 2 per line (max 6), CHEAPER_SHOWN 4, CAP_NOT, CAP_PRICED, CAP_LOW, CAP_CHANCE 0.05, SHELF_ARG, LIST_MODE, QUERY_WORDS.

8. FRAGILE, BUGGY, UNREACHABLE, OR TUNED TO ONE KIND OF WORLD
Unreachable:
- Cairn.interview, Cairn.late_question, Cairn.value_search and lone_values (X 8112-8184, 8284-8337, 7731-7759). The interview always runs through the KmAsk engine (X 8096, 8110), and KmAsk has no base class (X 13530). So the one-word value search for any-word stores after a reveal never runs, and KmAsk.value_search sends joined multi-value queries there (X 15130-15209 has no lone branch).
- KmAsk.value_search(changed=True) is never passed; its "held"/"under" branches and KM_HELD_ROOM/KM_HELD_KEEP are dead (X 15132-15153). search_again is written but never used (X 13663, 14702, 16079, 16098).
- _v17_mark is never called (X 1476).
- Flags off: V14_WORD_CAP (X 196; _v14_learn_cap and the status hint at X 5914), V14_QUERY_NOUN (X 206), V15_OLD_PRICE (X 220; the "price rose" texts at X 6857-6859), V14_REFUSAL_ROOM (X 189).
- OPEN_ROWS = 5 is unused (X 3560). The figure query is computed and dropped (X 7779-7781).
- not_x_pass carries the @_soft decorator twice (X 7436-7437); harmless.

Looks like a bug or inconsistency:
- Store type "capped" is set only when a probe proved the cap (X 4805-4806, 4849). A template found by argument names never writes v17_caps (X 1716-1737), so stores with a named price cap are typed sweep or plain and get the widened windows, against the stated intent (X 4916).
- Rewrites need max_steps > 60 (X 7783) while "long" elsewhere is >= 60 (X 2904, 4691): a 60-step task gets long budgets but no rewrites.
- long_list uses KmAsk.cap_template, which accepts a lone unnamed numeric argument of the search tool as the cap without proof (unnamed_cap, X 14414-14417; "limit" is not excluded by X 12646). It never checks returned prices, yet tells the model the category was listed "priced at or below L" (X 15297).
- Cairn.read_shape stores None before its model call (X 6198), so one failed shape read removes paging and the price key for that tool for the whole task. KmAsk allows two misses (X 14274-14276) but both share the stored None. fork_2 has the same pattern (F 3509).

Fragile assumptions:
- All automatic paging needs a total count, a next value and a next argument from the shape reader (X 6226). A store with no total gets none of value_ahead, more_pages, opening pages, hunt paging or list_below (X 6752). Only _v17_walk_line descends without it (X 1713-1761). Same dependency in fork_2 (F 3540).
- Everything below the cart line needs a category key on rows (X 6012-6031; used at X 1615, 6770, 6800-6802, 10983-10985) and the price key from the shape reader (X 6219).
- Whole-number prices: caps are int(price) - 1 or int(price), and lines under 2 are skipped (X 1674, 6732, 1062, 1623). In a store with decimal prices a 12.80 line is capped at 12, missing 12.01-12.79.
- A rising page is read as "the whole result is sorted" (X 6453, 1714). On small pages 4 rising pages must be seen first.
- The walk finds the department's cheapest, not the cheapest fit: only 2 unread rows per line are opened and the judge sees at most 5 unread rows (X 6786-6787, 3415).
- Probe proof is statistical (5% chance, or two fitting calls) and the price pool includes the probe's own rows, since observe runs before the test (X 1707, 1729). I found no path where a page-size argument passes both calls unless every row shown is at or under the lower cap.
- _v20_reuse returns a stored search result while the version is unchanged (X 514-529); a silent stock change is not seen until then.

Tuned to one kind of world:
- Rows-per-page threshold 4, reference 12, and reading "N rows a page" from tool descriptions (X 4692-4696, 4726-4734).
- Argument and option name patterns CAP_ARG, SHELF_ARG, LIST_MODE, QUERY_WORDS (X 3615-3630), softened by proof-by-use.
- Any-word detection needs ids strictly rising within a page (X 7534, 7562) and its probe needs 200+ matches (LONE_PROBE, X 3587, 7661).
- "A store reads only its first words": 4-word cut and dropping "or"/"of" (X 12582, 2165-2169).
- slice_hold assumes integer measures printed in titles (X 10539-10546, 10555-10572); cheap_sizes assumes sizes in titles (X 6964).
- Short tasks with 2 items or fewer are typed "event prone", which moves the checkout nudges earlier (X 4857-4858, 5167-5174).
- The deadline text asserts that stores often change things at checkout (X 1573-1579).

Scratch script (ast outline only): /tmp/claude-1001/s/659192001314/scratchpad/agent-search/outline.py
