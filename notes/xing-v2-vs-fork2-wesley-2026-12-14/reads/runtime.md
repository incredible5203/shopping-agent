XING v2 RUNTIME STUDY (static reading only; nothing was run or imported)

Files: XING v2 = .../sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py (all bare line numbers below are this file). A v4 = .../sources/06b18535-f9a0-7a43-8000-965290ec5bd9/agent.py. Fork = /work/_tensor/oro/private/oro/forks/fork_2/agent_v17.py ("fork:" line numbers).

WHAT I READ AND WHAT I DID NOT
- Read in full: Cairn.left ... act (5419-5657), read_request/read_request_now/unmix/ledger/status (5682-5937), read_shape/paging (6190-6237), first_moves (7761-7874), stated_needs ... km_interview (7988-8107), send/take_heard/gate/tell_total/loose_lines/take_note (8751-9084), check_cart/trail/start_mismatch/partner_value/sends_further (9653-10199), swap_hint/replacements/audit*/complete_cart/place_lines/review_*/last_chance (11026-11573), offered ... run_calls (11587-12218), finish/trim/run/work/turns (12228-12468), agent_main (16941-16959); KmAsk think/pace/call_model/ask_json/act_now (13751-13912), interview/open_hints/story_hints/next_hint/ask_hinted (14659-14917), plan_lanes (15672-15785), send/take_heard/hear/ask_group/finish_ask (15359-15950), late_question (15008-15039), read_shape (14261-14291); helpers _v14_effort, _v15_effort_due, _v16_profile, _v16_stamp_profile, _v16_fetch_alts, all _v20_*, _v21_* and _v22_*, _shape, the _restore family, _cache_head, _busy, _llm_within, _json_obj, _filler.
- Not read, or head only: the search/hunt/walk helpers (hunt_*, _v17_walk*, lone_*, value_ahead, more_pages, value_probes body, widen body), the fit/link machinery, proof_hold/slice_hold/pointed_lines, cap_template/shelf_args, KmAsk question-selection helpers (scarce_*, name_needs, key_table), KmAsk.trail after 16440, KmAsk.take_note after 16066. Claims about these are limited to what their callers show.
- Reachability comes from an ast call graph of my own (scripts and output in /tmp/claude-1001/s/659192001314/scratchpad/agent-runtime/, e.g. callgraph2.py, callgraph2.out).
- All spend figures are estimates, not measurements of XING. Prices are from lines 19-20; token counts are borrowed from our own lineage's logs (notes/fork2-phase1-phase2-wesley-2026-12-13/out/call_costs.out and judge_calls.out).

MAIN FINDINGS
1. The runtime is A v4's, unchanged. Cairn.think, call_model, turns, work, KmAsk.think, KmAsk.call_model and agent_main are text-identical to A v4, and no constant that exists in both files changed value. v2 adds only flags V16_PLAN_ALTS ... V22_* (96 new constants), one new model call (KM_ALTS), and hooks in run/act/offered/status/finish.
2. Sonnet reads the request. The brief goes to sonnet-5.5 at reasoning effort "medium" (5699, 5684); ours goes to haiku at "low". This is the largest runtime difference and, by my estimate, the largest single cost.
3. No call is checked against a spend limit with its own expected cost. The effective limits are $0.05 for starting a heavy judgment, $0.07 for the loop and light judges, and $0.082 for the interviewer and the loop "tail". Several calls have no gate at all.
4. There is no task-type model call. The "type" is derived in code (_v22_derive, 4833-4865); the docstring at 706 that mentions a classifier is a leftover.
5. XING has no handling of anyOf, oneOf, allOf or $ref (zero occurrences in the file), and _shape does not check const.
6. The buyer engine cannot see an HTTP 402 or 403: it folds every HTTP error into 502 or 408 (5559-5569).
7. A v4 carries the author's full build notes in 88 comment lines and full docstrings; v2 strips them. Details in section 8.

1. MODEL USE

Shared mechanics
- Models: LIGHT anthropic/claude-haiku-5.5, HEAVY anthropic/claude-sonnet-5.5, SPARE openai/gpt-6-luna (9-14; KM_LIGHT/KM_HEAVY at 12470).
- Two engines share one __dict__ (8081-8092): the buyer (Cairn.think/call_model) and the interviewer "KEN" (KmAsk.think/call_model), used only through km_engine().interview() and .late_question() (8096, 8110).
- A model list is a fallback chain: the next model is tried only when the previous gave no message or no parseable JSON (5582-5590, 13835-13845).
- Every body has temperature 0 (5538, 13783).
- Every haiku call gets max_tokens = max(call-site value, HAIKU_ROOM 8000) (5528-5529, 13775-13776). Call-site numbers bind only for sonnet and luna.
- Reasoning:
  - Sonnet gets reasoning {effort: medium, exclude: true} only while read_request runs (5682-5688, 5542-5543). Everywhere else no reasoning field is sent for sonnet. KmAsk never sends one for sonnet (13787). Our own logs show sonnet thinking about 400 tokens on calls sent without the field.
  - Haiku gets {effort: high, exclude: true} on every call without tools, in both engines (5544-5545, 13787-13788).
  - Loop turns (calls with tools): effort high when max_steps < 60; no reasoning field at all when max_steps >= 60 (_v15_effort_due 2771-2776, V14_FAST_STEPS 2904).
  - The V14_FAST_EFFORT "medium" pace switch in _v14_effort (3471-3485) is unreachable: for tool calls on long tasks _v15_effort_due returns False first, and KmAsk never passes tools.
  - Luna never gets a reasoning field.
  - An HTTP 400 on a body with reasoning sets effort_off for the rest of the episode, both engines, and retries at once (5564-5566, 13820-13822).
- Caching:
  - Loop: for anthropic models with more than one message, the system message and the last message get cache_control ephemeral (5531-5537).
  - _cache_head (4532-4535) is used on two call kinds only: the brief (head = BRIEF + TOOLS, 5695-5699) and the cart check (head = CHECK or CHECK_FIT, 9662, 9675, 9679). The brief head is identical for every task of one world, so it can be a cache hit across episodes.
  - KmAsk caches the system "seat" only for plan and hear (cache=True at 15693, 15906; 13837-13839).
  - The tools list passed to the loop is narrowed late in the episode (offered, 11592-11601), which changes the cached prefix on those turns.

Call sites (max_tokens as written at the call site)

| Call | Line | Models in order | Tokens | Condition and cap |
|---|---|---|---|---|
| Loop turn | 12407 | LIGHT, SPARE | 3000 | Loop condition at 12394. LOOP_CALLS 42 turns; +10 after a refused finish (12370). |
| Idle rescue | 12435 | SPARE | 3000 | After 3 replies without a tool call; at most 2 per episode (12433). |
| Brief | 5699 | HEAVY, LIGHT | 4000 | No gate. Sonnet medium. |
| Brief re-read, invalid | 5701 | HEAVY, LIGHT | 4000 | No items, no roles or no buy role (5700). |
| Brief re-read, shared shelf | 5703 | HEAVY | 4000 | Two items share a shelf label (5702, 5794-5797). |
| Brief retry, empty | 5708 | HEAVY, LIGHT | 4000 | Every 10 s until 120 s (5706-5707). |
| Buy/refuse mode split | 5721 | LIGHT, HEAVY | 1500 | One tool both buys and declines (5719). |
| Unmix | 5806 | HEAVY, LIGHT | 4000 | Once per item that has pointer musts and other musts. Sonnet medium (runs inside read_request, 5757). |
| Type classifier | none | | | Code only. |
| Shape reader | 6201 and 14271 | LIGHT, HEAVY | 2500 | Once per tool, cache shared by both engines (6191, 6198). KmAsk allows 2 tries (14274-14276). |
| Open-requirement check (KM_OPEN) | 14763 | LIGHT | 2000 | msgs_free >= 2 (14665), some musts, judges() not empty, clock <= 135 s (14750). Once. |
| Planner (KM_PLAN) | 15693 | HEAVY, LIGHT | 3500 | No gate at the site. Once per interview, plus once in late_question when no plan exists (15019). |
| Alternates (KM_ALTS) | 2632 | HEAVY | 600 | 2+ items and free messages > items (2546); clock <= 135 s; KM_HEAVY in judges(), i.e. cost <= 0.05 (2611). Once (2608-2610). |
| Hear (KM_HEAR) | 15906 | LIGHT, HEAVY | 2500 | One per question (15401, 15428), skipped when quiet_reply (15901). |
| Hear again | 15910 | HEAVY, LIGHT | 2500 | Only when a need has the "absent wanted" pattern. |
| Note reader, buyer | 9022 | LIGHT, SPARE | 2500 | Every new batch of note lines (9004-9016). No gate, no cap. |
| Note reader, KmAsk | 16054 | LIGHT, then judges()[:1] | 2500 | Same trigger. |
| Cart check | 9675, 9679 | see below | 3000 | Once per (cart ids, version[, settled]) key (9656-9661). |
| Audit (decline review) | 11175-11177 | LIGHT, then HEAVY | 6000 (4000 if < 60 s left); HEAVY 4000 | HEAVY only if in judges() and haiku named no fits (11176). |
| Light re-audit | 11172 | LIGHT | as above | After code opens; up to AUDIT_ROUNDS 3; cost < 0.08. |
| Trail reader, buyer | 9751 | LIGHT, plus HEAVY if cost + 0.02 <= 0.07 | 4500 | Loop needs cost < 0.07; at most 6 rounds (4 with <= 15 steps left) (9730). early_trail has its own 6 (9706-9717). |
| Trail reader, KmAsk | 16431 | same | 4500 | In the interview's early_trail the round cap is left() (2279-2285, V18_TRAIL_CAP False), so it is bounded only by cost < 0.07 and progress (16411). |
| Chain page checks | 9930, 10175, 10191 | LIGHT | 400, 300, 400 | 3 each (9919, 10167, 10188). |
| Link check (KM_LINK_CHECK) | 16321 | LIGHT, HEAVY | 600 | Once per listing and description. |
| Gate (process steps) | 8871 | LIGHT, HEAVY; HEAVY, LIGHT when "nudged" | 3500 | No spend gate. Up to GATE_ROUNDS 3 per ending attempt (8868). |
| Swap | 11091 | judges() reversed | 3500 | Needs judges() not empty (11077). One per sold-out event. |

Cart check model choice (9672-9679):
- judges() returns [HEAVY, LIGHT] only when cost <= 0.05 (5487-5490).
- Pick "any", cart not a planned one, no audit yet: haiku first; sonnet only when haiku says ok=false.
- Pick cheapest/most/least, or a planned cart, or after an audit: sonnet first; haiku only if sonnet returns no JSON.

Other notes:
- "Review" has no prompt of its own: review_buy (11450-11515) is audit, then check_cart(plan, SPEND_HARD), then a code order. Audits are limited by audited/review_due, REVIEW_RUNS 2 (11102, 11398-11399), plus one in last_chance (11532).
- "Last chance" is two things: the code path last_chance (11518-11573), which may trigger one audit, and the SPARE idle rescue above.
- Dead model calls: Cairn.plan_lanes (8652, prompt PLAN), Cairn.hear and check_negatives (8810, 8830, prompt HEAR) belong to the legacy Cairn.interview, which nothing calls. KM_STORY_HINTS (14806) is off by flag (KM_STORY_HINTS_ON = not KM_KEY_LISTS = False, 12523, 14679).

2. SPEND ACCOUNTING

How cost is counted
- Buyer: usage_cost (5571-5580) takes usage.cost when it is > 0; otherwise tokens times RATES (haiku 0.126 in, 0.011 cached, 0.457 out per 1M; luna 0.125/0.01/0.5). Any other model is priced at HEAVY_RATE (2.0/0.2/10.0). The fallback has no cache-write surcharge.
- KmAsk adds usage.cost only, with no fallback (13810-13811). The proxy forces usage.include, so cost is normally present.
- Both add to one self.cost. Nothing is known across episodes.

Every comparison with a limit
- judges(limit) (5487-5490): [HEAVY, LIGHT] iff cost <= limit and cost + HEAVY_ROOM 0.02 <= SPEND_HARD 0.07. Both limits in use (SPEND_SOFT 0.055 and SPEND_HARD 0.07) reduce to cost <= 0.05, so SPEND_SOFT never binds here. Otherwise [LIGHT] iff cost <= 0.07, or <= 0.08 while decline_review_on (AUDIT_ROOM 0.01; set at 11456). KmAsk.judges is the same without the +0.01 (13746-13749).
- Loop (12394): a turn starts iff cost < spend_cap, or (V14_SPEND_TAIL) cost < max(spend_cap, 0.07 + V14_SPEND_MORE 0.012 = 0.082) while the cart lacks a line for some item and left() > tail() + 8. spend_cap is 0.07 in the first work (12365) and 0.08 in the second (the "+0.01", 12370).
- KmAsk.think: no call once cost >= KM_SPEND_LAST 0.082 (13755).
- Trail loops: cost < 0.07 (9730, 16411); sonnet fallback iff cost + 0.02 <= 0.07 (9751, 16431).
- Light re-audit: cost < 0.08 (11172).
- 11980: a checkout is held once after a re-read when cost > SPEND_SOFT. This is the only place SPEND_SOFT matters.
- REVIEW_ROOM 45.0 (30) is seconds, not money (11399, 11454). So are V16_COVER_ROOM and V16_HOLD_ROOM (2410, 2437).
- No gate at all: brief, re-reads, unmix, mode split, shape, buyer note reader, gate (including its sonnet-first "nudged" round), chain page checks. Cairn.think has no cost test (5492-5525).

Before or after: every gate compares the spend so far. The only allowance for the coming call is the flat $0.02 for a heavy judge. No call is sized from its prompt.

Worst case of one episode
- The last sonnet judge or audit can start at $0.05.
- In our logs the same prompt family costs $0.016 on average for a heavy cart judgment (largest $0.033) and $0.018-0.028 for a heavy audit (largest $0.045).
- After that come light calls up to 0.07/0.08, loop turns up to 0.082 with an incomplete cart, and the ungated gate.
- Realistic worst case: about $0.08-0.10.
- Arithmetic bound if late calls ran to max_tokens (sonnet audit 4000 out on about 12k in, then a nudged sonnet gate 3500 out): about $0.15. Nothing in the code guarantees a ceiling.

Estimate of typical spend
Assumptions:
- Prices as above; they reproduce our own logged costs (sonnet plan 1,804 in / 259 out = $0.0062; haiku brief 3,324 in / 1,187 out = $0.0009).
- Prompt sizes: BRIEF about 7.0k chars, GUIDE about 11.3k, CHECK_FIT about 4.3k, KM_PLAN 3.6k.
- Our lineage's logged token counts: brief input about 3,300; loop about 12,800 input per turn, mostly cache reads; about 6 loop turns per episode.
- Reasoning volume is unknown and bounded only by max_tokens. I assume 300-1,500 tokens for sonnet medium on the brief and 500-1,000 for haiku high. A v4 line 229 reports late long-task turns took 10-11 s at high, 7.7 s at medium and 7.1 s with none.

One-item episode, under 60 steps:
| Part | Estimate |
|---|---|
| Brief on sonnet (input $0.0064, about $0.001 on a head cache hit; output 800-2,000 tokens) | $0.014-0.026 |
| Loop, 6-8 turns at $0.0008-0.0011 | $0.005-0.009 |
| Planner on sonnet | $0.006-0.011 |
| Haiku JSON calls (shape, open check, 2-3 hears, 0-2 notes, light cart check) | $0.002-0.006 |
| Total, pick "any" | about $0.03-0.05, middle about $0.04 |
| Each sonnet cart judgment | +$0.012-0.016 |
| Total, pick cheapest/most/least | about $0.05-0.07 |

Four-item episode:
| Part | Estimate |
|---|---|
| Brief | $0.020-0.036 |
| Loop, 12-20 turns | $0.006-0.016 at >= 60 steps (no reasoning); $0.015-0.04 under 60 steps |
| Planner | $0.011-0.017 |
| Alternates | $0.008-0.014 |
| Haiku JSON calls | $0.005-0.012 |
| Total | about $0.055-0.085 |
A four-item episode therefore usually passes $0.05 before the first checkout (no sonnet judgment) and is cut by the loop limit at 0.07/0.082.

What would have to go under $0.0377 with a pre-call guard, in order of size:
- the sonnet-medium brief, and its sonnet re-read and sonnet unmix;
- every sonnet cart judgment after the first, and for baskets also the first;
- the sonnet audit;
- the sonnet alternates, and the sonnet planner when the key tables are large;
- the nudged sonnet gate;
- high-effort haiku on the loop turns of baskets.
With the brief left on sonnet, about $0.012-0.02 remains for the loop, the plan and all judges, so no sonnet judgment would pass a guard.

3. TIME AND CALL LIMITS

Time
- TASK_SECONDS 300, TIME_MARGIN 20, CALL_FLOOR 6 (3595-3597). model_room = 280 - clock (5425-5426). No buyer model call when model_room < 6 (5496), none after LATE_STOP 280 s (5546).
- After 280 s act runs only cart, cart_view, buy and refuse (5593).
- ASK_BY 165: no interview starts later (8042, 12456). KM_QUESTION_BY 210: questions stop (14689). KM_LATE_BY 190: late question (15015). HUNT_BY 200: code searches stop.
- WIND_DOWN 200: the status says "TIME IS NEARLY UP" (5906-5907).
- LAST_TURN 255: no new loop turn once the cart has lines. With an empty cart the loop runs while model_room > EMPTY_ROOM 12 (12394).
- Buyer model timeout: 50 s with one try (3631); when model_room < 100 it is max(5, room/2 rounded down to 5) (4524-4530).
- The interviewer has its own clock rules: KM_TIME_MARGIN 30 and KM_CALL_FLOOR 20 (12484, 12496), so it stops at 250 s. Timeout up to 60 s with 1-4 tries inside ProxyClient (13792-13799). KM_SEND_GAP 0.5 s between sends (13767-13772).
- Store calls: gap ENV_GAP 0.25 s, 0.5 s during the opening (5602-5604, 7767). Client timeout 95 s with 3 retries (3633).

Calls
- ALL_CALLS 60 is shared by both engines. The buyer counts once per model tried (5494-5498); KmAsk counts per call (13800-13801).
- LOOP_CALLS 42; neither number scales with item count.

Proxy errors, buyer (5500-5524)
- Retries with WAITS (4, 10, 20, 35) for status None, 402, 408, 425, 429 or >= 500. Only one retry for None/408.
- The episode-wide wait budget is WAIT_TOTAL 45 s, reset once after the brief (5710).
- "In-flight" refusals (HTTP 402/403 whose body matches in_flight_budget or in-flight requests, 4537-4538, 3531) wait 4 s then 10 s, at most 4 tries and 120 s per episode (5504-5512).
- A loop turn that got no message counts a miss. After more than 2 misses in the episode: break if clock >= OUTAGE_BY 150, else sleep 10 s (12408-12416). misses is never reset.

402/403 and the key
- Buyer: status is set from elapsed time (408 or 502) unless a 200 body carries error.code (5559-5562). The proxy relays upstream statuses as HTTP statuses (public docker/proxy/validate_model.js line 446), and ProxyClient then returns data=None. So an HTTP 402 "insufficient credits" or 403 "key limit exceeded" looks like a 502: it is retried with the waits and then falls to the next model. no_credit is set only on an in-body 402 (5522-5524).
- KmAsk reads the real status (13816-13819): 401, or 402/403 with a KM_KEY_SPENT phrase (12488), or the third consecutive failure (KM_KEY_STOP 3), sets no_credit (13826-13827). Other 4xx bodies are never resent (13828-13829). Failures pause 8/20/40 s (13830-13832).
- no_credit is shared, so it stops the loop at the next miss (12410).
- "requires more credits" also matches OpenRouter's "can only afford N" refusal, so KmAsk treats that as a spent key. There is no retry with fewer max_tokens anywhere.
- Store-call 402 sets broke (5653-5656), which ends the loop and makes finish return (12229).

Crashes
- work runs turns up to CRASH_TURNS 3 times. Each exception is swallowed, open tool calls get a placeholder reply, and the status is appended (12374-12390).
- An exception out of run makes agent_main call finish() (16947-16954). A constructor failure returns a single empty assistant entry (16942-16946).

Steps
- left() = max_steps - step (5419). max_steps comes from the view, default 30 (5250-5253), lowered to the brief's "steps" when 10 <= steps < max_steps (5773-5775).
- tail() = 1, or 2 when an order-stage message is still due, plus one per cart line whose offer is unread (5478-5485).
- rushed() = model_room <= 2 x max(mean store-call seconds, 1) (5428-5430).
- offered() narrows the tools near the end: only buy/refuse at left <= tail; plus cart and cart view at tail + 3; plus offer at items + 5 with no buy yet (11592-11597).
- run_calls refuses non-ending calls on the kept steps (11836).

4. THE LOOP

What the model sees
- System message: GUIDE (3643-3649), about 11k chars. Its content: the 1-or-0 grading; how stores work (steps limited, schemas, search quirks, rows are summaries, batch calls: "Each reply costs about 15 seconds of the 300"); questions and process steps are Cairn's job; what counts as a fit (category label decides the kind; the attribute whose key names the property decides; word matching; pointer chains; fit between items; the own-model fit rule); choosing (cheapest means the whole fitting set in ascending price; most/least; else any fit; cart early); changes and refusals; finishing (checkout call on its own; decline only after a real search; every reply must call a tool).
- First user message (12357-12364): the request, the store's opening note, what the code opening already read, and the status.
- Each turn: the assistant's text and tool calls are kept (12463). Each call gets a tool message. The status is appended to the last tool message of the turn and stays in history (12465-12467).
- status() (5895-5937): steps used and left; nudges by steps left; the time warning; the lone-store search hint; unresolved pointers; review candidates; a cart nudge; the fit plan; the last 4 notes; the ledger only when it changed.
- ledger() (5843-5893): per item the name, store label, quantity, requirements in force, dropped ones, "described" ones that decide nothing, waived pointers; then budget and scope, pick rule, in-stock rule, wishes, rules, quiet decline, process steps, and which tool shows attributes.
- Tool results are clipped (strings to 200 chars with 2+ rows, 450 for one row, 3000 otherwise; 15,000 overall; 11712-11717). Code adds pages it read itself, [evidence] lines, note readings and hints (12150-12217).
- Tools offered: the store's own specs minus the ask tool whenever code can build the message itself (11598).
- History: only when the chat exceeds HISTORY_LIMIT 150,000 chars are the older half of tool results cut to 400 chars plus listing ids (12327-12337). There is no token-based cap.

Calls answered without a step (run_calls, 11769-12066)
- Several opens merged into one side-by-side call (11741-11767).
- The model's own ask call (11784).
- Unknown or not-offered tools; bad JSON; _shape faults (11787-11804).
- Text where an id is wanted (resolve_ids, 11805).
- Opening a sold-out listing, or one priced over the budget (11818-11824).
- An ending call sent together with other calls (11833).
- Calls on the reserved last steps (11836).
- A search at a later page on a new query is reset to page 1 (11841).
- A repeat of the last three calls (11849); a read already cached at this version (11853-11856); listings already shown (11857-11869).
- Inside act, a repeated search is answered from memory once per real search while nothing is carted (_v20_reuse, 514-529, 5595-5598).

Holds on a checkout with more than 2 steps left (11879-11982): pointed-listing hold; price-capped walk and cheaper hunt (code searches); wider hold; re-read of cart lines; cart view; sold-out swap (model); trail (model); free-text, slice and proof holds; fit faults; line faults, with a code fix of quantities; key-cover faults; attribute fills; cart check (model); cheaper-fit hint; cheaper set; then the gate (12067-12073).

Holds on a decline (11983-12051): trail; hunt; code opens; audit; review buy; lead holds; late hold; two pushes; then five code paths that may order instead: complete_cart, review_buy, last_chance, _v16_rescue, _v18_complete.

Code versus model
- There are 70 act( call sites. One runs a loop-model call (12077) and one a gate-model call (8914). The other 68 are code-issued store calls.
- Code alone does: the request reading; the opening for 2+ items (first_moves requires max_steps >= 20 and 2+ items, 7763); all shopper messages (interview and gate); paging and auto-opens; every veto above; and the final order or decline (finish 12228-12325, _v21_replan 915-958).
- The loop model chooses searches, opens and cart lines, and when to try to finish.
- In our own lineage's logs this structure gives about 6 loop calls per episode.

5. REQUEST READING AND TYPING

BRIEF output (3650-3654)
- items: name, shelf, quantity, musts as "property: constraint".
- budget, budget_unit, budget_scope (total / each / null). There is no per-item budget and no per-item pick.
- in_stock_only; pick (cheapest / most / least / any); pick_measure.
- messages; steps.
- lookups: the musts whose value sits on another listing (the pointers).
- rules; wishes; ask_first.
- process: step, when (choose / order / end), messages.
- quiet_decline; fits: item, with.
- roles: search, open, offer, compare, ask, cart, cart_view, buy, refuse.
- search_words: tool, field, args. buy_args; refuse_args.

Post-processing (5713-5791)
- Roles are kept only when they name a real tool.
- Items with the same shelf and quantity and no conflicting must are merged (5731-5741).
- fits become bound pairs, unless both items share an own-model code (5747).
- lookups become refs.
- A dollar budget is converted to cents when the request states dollars (5764-5767).
- messages defaults to 3 when an ask tool exists (5771-5772).
- _v21_total_net adds a "tell the total" step when the request asks for it and the brief missed it (782-796).
- Message reserve for process steps (5785-5791).

Regex passes after the brief (12343-12346)
- stated_needs (7988-8004): a sentence "The X of the Y is Z." becomes a must.
- drop_condition_musts (8006-8021): drops a must that only echoes another item's "if" condition.
- request_counts (8023-8027): "N x phrase" sets the quantity.
- stated_switch (8029-8037): when such a sentence exists for a requested item and there is no ask_first and no "choose" step, asked and late_asked are set true, so the whole interview is switched off.

unmix (5799-5813): asks which musts only describe the pointed-at listing and folds them into the pointer must.

In the interview, KM_OPEN (14749-14793) moves requirements whose value the request does not give out of musts and into the first questions.

Typing
- v21_type is written only at 4861-4864 and holds only basket = single or many. Readers: _v21_scarce_size (746) and _v21_link_cap (758).
- _v22_start (4737-4762, called at 12347) stores "said" facts (items, units, pick, measure, duty_total, approval, messages, steps) and "tools" facts (talk, cap_arg, page_said).
- _v22_seen (4776-4811, called from both act functions at 5624 and 13879) adds rows_page, hits_shown, order, lone and cap_arg from search replies.
- _v22_reply (4814-4830) adds the shopper's list policy; _v22_kinds (4967-4998) adds events from notes.
- Evidence rank: seen, heard or learned replaces said or tools (V22_RANK 4690, 4713-4723).
- _v22_derive (4833-4865) gives:
  - pace: long if steps >= 60, else short;
  - basket: single / pair / many;
  - interview: none / single / scarce / medium / rich, by message count;
  - search: lone / sorted / capped / sweep / plain;
  - event_prone, checkout (reserve / plain), ending (hold / plain).
- Readers of the derived types: page budgets and windows (_v22_page_budget, _v22_window, _v22_open_pages, _v22_walk, _v22_auto; used at 1791, 10730, 10741, 7809, 15283-15305, 6456); status nudges (5900-5902); decline pushes (12022-12027); first-question timing (8047); planner label length (15705); list questions (15459).
- A second, model-derived type: _v16_clue_type sets v16_clue from the planner's answer (1293-1299), which sets the question size (1302-1311).

Profile stamp
- agent_main calls _v16_stamp_profile (16956), which writes task_profile onto the last returned dialogue entry (2327-2332).
- Fields (2307-2324): items, max_steps, long, messages, pick, pick_measure, budget_scope, pointers, pairs, own_model, process, ask_first, questions, lists_answered, too_many_answer, lone_store, price_cap_tool, steps_used; plus store = the observed _v22 facts and reply counts (4868-4876). The derived types are deliberately left out (docstrings at 4834, 4869).

6. TOOLS AND SCHEMAS

Roles
- Sonnet assigns them in the brief from the tool descriptions and schemas. Code keeps those naming real tools (5713-5714).
- Code then adapts:
  - which tool shows attributes is learned from pages; open can be swapped and offer assigned (6520-6526, 12110-12121);
  - single_target: the one string parameter without enum (6132-6139);
  - compare_target: the array parameter (11719-11725);
  - message_args: text field by name pattern, one level of nesting, required fields filled by _filler (8051-8079);
  - search_template / value_template: query field by name pattern, enum "modes" (8186-8282);
  - cart_calls and _v21_list_cart: list carts, mode enum, count semantics (11255-11292, 555-566);
  - quiet(): the refusal text (11604-11618).

Arguments
- _shape (4410-4475) reads only "type" (_kinds 4387-4391). It coerces number/string/boolean/array, matches enum case-insensitively, trims to maxLength, and reports minimum/maximum, min/maxItems, additionalProperties false and missing required keys as faults. A model call with faults is refused without a step (11801-11804); a code call with faults is skipped.
- There is no anyOf, oneOf, allOf or $ref handling anywhere. A parameter typed through anyOf has no "type", so it is not seen as a string or array parameter by any helper above and is not checked.
- const is not checked by _shape. It is used only by _filler (4575) and to exclude a parameter from message fields (8056).
- A required nested object cannot be filled: _filler returns None for it (4572-4583), so message_args returns None and the ask tool is then offered to the model and passed through (11598, 11784). For buy and refuse a missing required argument is a fault and the code path does not send the call (12264-12267, 12310-12312).
- SHAPE / KM_SHAPE is a result-shape prompt, not an argument shaper. It returns rows, count, next, next_arg, price and stock keys (3696, 12672). price_key and stock_key exist only through it (6219-6220).

Replies
- Every non-ask observation goes through unspelled (5617-5618, 5659-5680), which applies _fold_twins(_restore(...)).
- _restore (4068-4093) and its helpers turn into records: JSON in strings; "name: value" text; blank-line or line records; header tables; HTML-like tags (3955-3982); pair lists (3992-4022); column tables (4024-4033); id-keyed dicts (4040-4046). They also turn numeric ids into strings (4035-4038), flatten nested blocks (4051-4060) and unwrap a single wrapper (4088-4091).
- Page views gather 3+ unknown scalar fields into an "attributes" block (5669-5675).
- Renamed fields are learned, not assumed: the id key from ID_FIELD and id-like values (4500-4513, 5939-5962); the category key statistically (6012-6031); price and stock from the shape reader.
- Model JSON is parsed by _json_obj (4313-4341): fences, outer braces, raw_decode. There is no repair of unquoted keys.

7. FORK_2 v17 COUNTERPARTS AND DIFFERENCES

Counterparts (same Cairn ancestry, mostly the same names)
- Limits: _Limits (fork:1569-1764). Call registry CALLS (fork:1789-1816) and _request (fork:1818-1827).
- Model path: Runtime.think (fork:2147-2183), account / note_usage / failed_call (fork:2202-2250), ask / ask_models (fork:2252-2272), judges (fork:2137-2142).
- Guard: call_guess / fits / heavy_guess / heavy_plan_fits (fork:2113-2135). Key reading: key_spent / affordable_tokens (fork:2185-2196).
- Lanes: _ModelLane (fork:1882-1907), _EnvLane (fork:1909-2035).
- Request: ask_brief / reread_brief / checked_brief / brief_conflicts (fork:2493-2582), read_budget / item_limits / read_process (fork:2404-2438), start_forbid / read_forbidden (fork:2584-2601), read_request (fork:2603-2628), unmix (fork:2697).
- Loop: offered / tools_kept / context (fork:13003-13035), run / scale_calls / code_pass / end_episode / work / turns (fork:13735-13862), trim (fork:2320).
- Calls: ask_for_plan (fork:8094), hear with second_look and hear_again (fork:8286-8364), check_cart / judged_check (fork:11610, 11744), trail_models (fork:8745), audit_call / dear_review (fork:12496-12514), gate (fork:10482).
- Schemas: _resolved / _merged / _branch / _filled / _shape (fork:1184-1350).

(a) XING v2 does, fork_2 v17 does not
- Brief on sonnet at medium effort with a cached BRIEF+TOOLS head. The fork sends single-message JSON calls with no cache marks (fork:1820) and briefs on haiku at low effort.
- A separate interviewer engine with its own retry, pause and key policy, and its own XML-style prompts (KM_*).
- KM_OPEN open-requirement check; KM_ALTS alternates; KM_HEAR_AGAIN.
- Haiku high effort on all JSON calls and on short-task loop turns; no effort on long-task turns; an 8000-token floor for haiku.
- Chain page checks: start_mismatch, sends_further, partner_value, KM_LINK_CHECK.
- Code-derived task profile with typed constants, and the task_profile stamp in the returned dialogue.
- Same-search reuse inside act.
- SPARE rescue after three idle replies.
- In-flight (BUSY) wait class.
- Loop tail past the cap for incomplete carts.
- Regex request passes, including the stated_switch that turns the interview off.
- Code order paths with no fork function of the same name: review_buy, last_chance, _v16_rescue, _v18_complete, _v21_replan, cheaper_set. I did not map these to the fork's class E functions one by one.

(b) fork_2 v17 does, XING v2 does not
- A pre-call spend guard on every call, with a per-kind cost guess and one ceiling of $0.0377 (fork:28, 2130-2135); the heavy plan only when loop room remains (fork:2122-2128).
- Key refusals read as the validator reads them, with a "can only afford" retry at 80% of the offered tokens (fork:2185-2196, 2163).
- Schema forms $ref, allOf, anyOf, oneOf; const check; fill of const, default, single-enum and empty-object required arguments.
- Repair of unquoted JSON keys in model output (fork:697-742); false success flag in a cart reply (fork:277-282).
- Per-item budget and pick; the brief check with a second reading on money conflicts; conditional process steps.
- Calls XING lacks: forbid (run in parallel with the brief), rows, fitwords, sense / rehear, weigh, dropped, link_pick, brief.check.
- Parallel model lane and grouped store actions (payload "actions").
- Call and loop budgets that grow with item count (fork:13754-13759).
- code_pass when the spend is out.
- A token-based history cap; a stable tools list with the narrowing stated in the status (fork:13025-13035, 2943-2946).
- A trace with per-call cost rows. The fork returns the trace; XING returns the store-call dialogue.

(c) Constants only (XING / fork)
| Item | XING v2 | fork_2 v17 |
|---|---|---|
| Soft limit | 0.055 (inert in judges) | 0.0264 |
| Hard limit | 0.07 | 0.0377 |
| Extras above hard | +0.012 loop tail, +0.01 second work, 0.082 interviewer, +0.01 decline review | +0.01 on the second work's loop cap; the guard stays at 0.0377 |
| Heavy room | 0.02 | 0.02 |
| Loop turns | 42 | 42 + 12 per extra item |
| All calls | 60 | 60 + 16 per extra item |
| Loop tokens and effort | 8000 (haiku floor); high under 60 steps, none at 60+ | 6000; low |
| Brief | sonnet 4000, medium | haiku 4000, low |
| Plan | 3500; no reasoning field for sonnet | 6000; low |
| Check | 3000 (haiku 8000, high) | check 5000 low; check.judges 3000 |
| Audit | 6000 or 4000; sonnet 4000 | 8000 or 4000 low; sonnet 4000 low |
| Trail | 4500 | 8000 |
| Unmix | 4000 | 1500 |
| wind_down / last_turn | 200 / 255 | 175 / 240 on long tasks, else 200 / 255 |
| Short model timeout | used below 100 s of room, room/2 | used below 50 s of room, room |
| History | 150,000 chars | 90,000 tokens estimated |
| Same in both | waits (4, 10, 20, 35) and 45 s; brief_by 120; outage_by 150; ask_by 165; question_by 210; crash turns 3; gate rounds 3; margin 20; floor 6 | |

Side observation on the fork, from code only: when fits() refuses both loop models, think returns None (fork:2155-2156) and turns treats it as a provider miss. After more than 2 misses it sleeps 10 s per pass until 150 s, then leaves the loop (fork:13829-13837). I did not check traces for how often this happens.

8. FRAGILE, UNREACHABLE, RISKY; WHAT THE TEXT REVEALS

Run caps
- XING has no ceiling that holds for a run. With my estimates a 90-task race averages about $0.04-0.055 an episode, so $3.6-5.0 for the agent, before the validator's shopper calls.
- At a $0.045 mean plus our conservative $0.0067 share per task the key total is about $4.65; at $0.05 it is about $5.1. The realistic worst case is 90 x $0.09 = $8.1.
- Qualifying at 30 tasks is about $1.2-1.7 plus the share.
- So the margin under the $5 cap depends on the task mix. I cannot tell from the code what it really spent in race 52; that needs a measured run or the race's usage records.

Fragile or buggy
- HTTP 402/403 are invisible to the buyer engine (section 3): retries burn the wait budget, luna is tried, and no_credit is set only if the interviewer happens to see the refusal.
- A "can only afford" 402 seen by the interviewer ends all model use for the episode.
- Any HTTP 400 on a reasoning call switches reasoning off for the rest of the episode (5564-5566).
- ALL_CALLS 60 is shared and unscaled; the interviewer's early trail has no round cap (2279-2285) and the note reader has no cap, so a pointer-heavy or note-heavy episode can starve the loop.
- Price and stock keys depend on one haiku shape call per tool; the buyer version marks the tool as done before the call (6198), so a failed read is not retried.
- The tools list changes late, which invalidates the cached prefix.
- work swallows exceptions without a record (12379).
- stated_switch turns the interview off on a sentence shape.
- A sonnet brief can take 50 s, twice, then a haiku fallback, out of 300 s.

Unreachable or off
- The legacy interview in Cairn: interview, late_question, plan_lanes, hear, check_negatives, ask_group, ask_next, settle, quiet_reply and about 20 more, including the PLAN and HEAR prompts.
- _v14_effort's medium branch; KM_STORY_HINTS.
- Flags built off: V14_UNKNOWN_OK (59), V14_REFUSAL_ROOM (189), V14_TOTAL_SPARE (190), V14_WORD_CAP (196), V14_QUERY_NOUN (206), V15_OLD_PRICE (220), V18_GROUP_ASK (321; groups_for has dead code after "return []" at 15349-15357), V18_CLUE_ALONE (327), V18_TRAIL_CAP (332), V21_FIT_VERBS (718), KM_HEAD_KEYS (3700), KM_PAIR_FIRST (12520).
- Unreferenced: _v16_measure, _v17_mark, _says, _id_key.

Text that reveals method
- In v2 all comments are stripped and each docstring is cut to its first line or 110 characters. What remains still shows:
  - a numbered change plan per version: T1-T9 (v16), "Part 1 / Part 2" (v17), R1 / R2 / R2b and sections 3.1-3.5, 4.1-4.4 with G1, G3, H1 (v18), C1a, C1b, C3, C4a, C6, C8 (v21), "V22 P0 / P1 / P2";
  - "White's tie rule" (452); an id "(7180111b)" (5185); "v13 change 5" (11519); "review 3" (3051); "(built OFF)" (4610);
  - the interviewer signs its messages "KEN" (14706, 15034, 16531).
- A v4 has the same code with 88 comment lines and full docstrings. They show:
  - an "owner" giving dated build orders (A4:46, 190, 238, 246, 10232);
  - builds made by script (make_v13.py, A4:28), with each switch documented as "False = previous version <hash>";
  - numbered review rounds (review 1-4);
  - a root-cause analysis of 56 failed tasks from races 40, 41, 42, 44, 45 (A4:46-47);
  - stored race runs (r40, r44, r45) and other racers' logs: "across 57 racers", "logs of 4 racers", "aWolf", "Ken", "the fork" (A4:10171-10184, 10220, 10230);
  - "replica" stores and worlds, and offline gate scripts type_census.py, t3_open_gate.py, t9_query_gate.py that count "accepted listings" (A4:606-607, 734, 926);
  - held-out tasks (A4:217).
- On the profile stamp: "the runner keeps the dialogue as the run's log" and "the agent's own strategy choices stay out of the returned (published) dialogue" (A4:705-726). The author uses the returned dialogue as a logging channel and knows it is public.
- Two runtime rationales:
  - V15_LONG_EFFORT exists for latency, not money: "late long-task turns took 10-11 s at high, 7.7 s at medium, 7.1 s with none" (A4:229).
  - V14_SPEND_TAIL: "the buyer loop runs a little past the spend cap while an item has no cart line" (A4:64).
