XING v2 INTERVIEW vs fork_2 v17 — static code study (nothing executed or imported from the agent files; reading plus `python3 -I -B` ast scripts only)

Citations: X:n = line n of /work/_tensor/oro/private/oro/winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py ; F:n = line n of /work/_tensor/oro/private/oro/forks/fork_2/agent_v17.py.
My scripts (ast only): /tmp/claude-1001/s/659192001314/scratchpad/agent-interview/scripts/refs.py, consts.py, prompt_diff.py, sizes_sim.py (the last is my own hand transcription of the size rules, used as an arithmetic check; it imports nothing from the agents).

Read in full in XING: every function named in the brief, plus Cairn.first_moves, Cairn.read_request_now (message/reserve part), Cairn.stated_switch, Cairn.gate/tell_total, Cairn.offered, KmAsk.__init__/think/call_model/ask_json/key_table/widen/widen_singly/fill_facts/name_needs/keys_first/lane_keys/described/trail/keep_ref/take_note, and the _km_* reply helpers. NOT read (only seen as call targets): KmAsk.find_link, read_on, candidates, Cairn.trail, _v14_partner_pick and the _partner_* helpers, _v22_walk/_v22_rows, cart checks (check_cart, audit). In fork_2 v17 I read class Interview whole, _Limits, CALLS, keep_messages, value_search, key_table, widen; not Chains.early_trail, single_values, open_order.

HEADLINES
- XING v2 does not classify the shopper before the first message. It types the TASK: "clue" or "no clue", taken from the planner's own answer (X:1293-1299), plus basket single/many and budget==2 by code. The shopper is learned from replies only (lists off after a "crowded" reading; long lists allowed after a list was answered).
- Clue task: the hinted property goes first, ALONE at budget 3 and 4, with one partner at budget 2; every message of a clue task names at most 2 properties (X:1302-1311, 15516-15517).
- No-clue task: lists. One item: 2 first, then 3; at budget 2 the last list is 8 after a "don't mind"; at budget 3/4 lists jump to 12 once any list was answered and 2 or fewer messages remain.
- "Crowded" is recognised only by the reply model (KM_HEAR key "crowded"); "did not follow" has no class and no rule: it reads as nothing heard and the same question is never asked again.
- Things fork_2 v17 has no counterpart for: the hint-first walk, a pre-pass that removes vague requirements and asks about them (KM_OPEN), alternates for unanswered hints (KM_ALTS), a filter keeping only heard needs keyed to an asked label or a store key, removal of heard values no listing states, value probes after the interview, and a switch that skips the interview for requests written "The X of the Y is Z."

====================================================================
1. TIMELINE
====================================================================
Who triggers: the driver code, never the buyer model. The ask tool is taken out of the model's tool list (X:11598) and a model call to it is refused (X:11784-11786).
- Trigger A, top of every loop turn: Cairn.ready_to_ask (X:8039-8049) then km_interview (X:12395-12399).
- Trigger B: the model's first cart/buy/refuse call before any interview is not run and the interview goes first (X:12455-12462), if left() > 8 and clock <= 165 s.

Conditions of ready_to_ask (X:8039-8049): not asked yet, ask tool known, msgs_free() > 0; left() > 8; clock <= ASK_BY 165 s (X:3598); either 2 buyer turns done (ASK_TURNS 2, X:3553) or every item has a read listing; then opened listings len(self.full) >= _v22_ask_opened, else step >= max(8, max_steps // 4).
- _v22_ask_opened (X:5205-5210): 3 x items + 1; minus 1 for a one-item task under 60 steps with 2+ messages. So 3 listings for a short one-item task, 7 for two items.
- One-item tasks get no code opening (first_moves returns '' under OPEN_ITEMS 2, X:7763); the buyer model searches and opens (intro text X:12363). Tasks with 2+ items: first_moves searches and widens until each item has OPEN_EACH 6 read listings or max_steps // 5 steps went into it (X:7861-7870).
- Inside the interview, before the planner: widen() (X:14663) opens more: per item up to 6 read listings (4 for 3+ items), first batch of at most 8 and a second up to 10 in all (X:14606-14627). V18_ASK_EARLY on, V18_ASK_SHARE 0.4 (X:330-331): opening stops when left() <= max(22, ceil(0.6 x max_steps)), second batch max(30, same) (X:2271-2276). On a 30-step task that is step 8; on 50 steps, step 20.
- Skipped entirely: Cairn.stated_switch (X:8029-8037, called X:12346) sets asked and late_asked when the request has a sentence "The <prop> of the <item> is/are <value>." naming a requested item and the brief has no ask_first and no "choose" step. No interview, no late question.

msgs_free() = msg_limit - msg_used - max(0, reserve - gate_msgs) (X:13715-13716). msg_limit is the brief's "messages", default 3 (X:5768-5772). reserve holds messages for order-stage steps that are not pure tells and for end-stage steps; at budget 2 the end-stage one is not reserved (V18_NO_END_RESERVE on, X:338, 5786-5789).

Model calls of KmAsk.interview (X:14659-14719). KM_LIGHT = haiku-5.5, KM_HEAVY = sonnet-5.5 (X:12470). Every LIGHT call gets max_tokens raised to HAIKU_ROOM 8000 and reasoning effort "high" (X:13, 12, 13775-13776, 13787-13788, 3471-3485); HEAVY calls from KmAsk carry no reasoning field; temperature 0 (X:13783).
1. name_needs (code, X:14664, 16134-16164).
2. KM_OPEN, 1 call, LIGHT only, nominal 2000 tokens (X:14763, 12527); only if msgs_free() >= KM_OPEN_FREE 2 (X:14665, 12526), some item has musts, judges() not empty, clock <= 135 s (X:14750).
3. KM_PLAN, 1 call, HEAVY first, LIGHT as fallback, KM_PLAN_TOKENS 3500, system prompt cache-marked (X:15693, 12492). COUNT = max(messages left, 12 for one item / 8 for several) (X:14671-14672, 15451-15452). Not gated by judges(); only by think(): calls < 60 and cost < KM_SPEND_LAST 0.082 (X:13751-13756).
4. Per message: one store step, then KM_HEAR: LIGHT first, HEAVY fallback, KM_HEAR_TOKENS 2500 nominal (X:15428, 15906). A second read with KM_HEAR_AGAIN, models swapped, only when a need reads "not/without/no X" while the reply says "anything ... without/not ... X" (regex _km_absent_wanted X:13243-13250; X:15908-15911). No call at all for a one-property question when quiet_reply holds (X:15901-15902, see 3).
5. KM_ALTS, at most 1 call, HEAVY only, 600 tokens (X:2632, 12715), see 3.
6. After the questions: early_trail (KM_TRAIL, LIGHT then HEAVY, only with pointer needs, X:14697, 16303-16313, 16431), value_search (store steps, X:14700), then Cairn.value_probes (store steps, X:8097-8104).
Each question needs left() > 6 and clock < 210 s (X:14689, 14893, 15846).

====================================================================
2. HOW MANY PROPERTIES PER MESSAGE, AND IN WHAT ORDER
====================================================================
Task type, set right after the planner call (X:15782-15783, 1293-1299):
- v16_clue True when any planner pick has a non-empty "hint" not in ('none','null','n/a','unknown') and not void, or an ask-first line was matched (v15t_alone), or KM_OPEN queued a property (open_first).
- v16_clue False when the planner answered with picks and none of that holds; None when the planner gave no usable answer.
- Cap per message, _v16_ask_cap (X:1302-1311), applied in fit_ask (X:15516-15517): 2 for True or None (V15_ASK_CAP 2, X:235; V16_TYPED_ASK on, X:245); no cap for False.
- A hint is void (_v18_hint_void, V18_HINT_VOID on, X:325, 2222-2250) when its words restate the pick rule, contain all value words of one of the item's musts, or (several items) speak of fitting another requested item.

Lane of an item (plan_lanes X:15672-15785), front to back:
1. KM_OPEN properties (X:15764-15766).
2. Planner picks in planner order, each respelt to the store key when equal up to plural s and -our/-or (X:15733-15735, 15743-15746). Guard (KM_GUARD_KEYS 3, KM_GUARD_GAP 0.34, X:12602, 15747-15762): each of the item's 3 most carried keys missing from the first three picks is put in, displacing an un-hinted pick whose carried share is 0.34 lower; a hinted pick never leaves the first three. Then keys_first (X:15798-15808): ask-first labels, hinted keyed labels, other keyed labels, and last the names no key carries.
3. Every remaining store key of the item, most carried first, minus keys a must names (X:15776-15778, 15612-15624); catch-all keys last (X:15779).
Hint order per item (X:15768-15775): KM_OPEN properties, ask-first labels, hinted labels that are store keys, then hinted labels no key carries.

Message text: one item per message. "What A, B or C would you like for the ITEM?" for 2+ labels, "What A would you like for the ITEM?" for one (X:15507-15513, 15830-15832). Sample values are never shown (shown is always False). fit_ask drops labels from the end until the text fits the tool's maxLength (X:15518-15523, 13380-13381).

Phase 1, hint walk (KM_HINT_FIRST on, X:12511; ask_hinted X:14890-14917; next_hint X:14865-14888): hinted labels round-robin over items by rank, items in the order the planner first hinted them.
- Budget 3 or 4: each hinted label ALONE, one message each, while hints and messages last (scarce_partner returns [] above budget 2, X:14970-14971).
- Budget 2 with 2 free: hinted label + partner(s) from the same lane, skipping look-alike names (X:14987-15006); scarce_size - 1 partners, cut to 2 labels in all by the clue cap.
- A label matched from an ask-first line naming one item: alone at any budget, and that item leads (X:996-1031, 14899).
- Alternates (V16_PLAN_ALTS on, X:262): only with 2+ items and more free messages than items at plan time (X:2542-2546). When the first-pass hints run out, one KM_ALTS call asks for up to 2 other listed keys (V16_ALT_MAX 2) per hinted pick that was asked and not answered (X:2605-2695); each goes out as alternate + next lane label (V16_ALT_PAIR on, X:2746-2768).

Phase 2, list phase (X:14688-14696): groups_for always returns [] (V18_GROUP_ASK off, X:321, 15348-15350), so every message is ask_next -> next_ask (X:15472-15481): the item with nothing revealed yet, then fewest questions, then planner order; labels = first N unused, untold lane labels, N = list_now() (X:15454-15470), or 1 once lists are off. A queued follow-up goes first (X:15527-15529). list_asks restarts at 0 after the hint walk above budget 2 (X:14686-14687).

list_now:
- Budget 2 (msg_limit == 2, scarce_lists X:14962-14965; V21_SCARCE_TYPED on, X:715; _v21_scarce_size X:744-751): with 2 free: 2 for one item (V21_SCARCE_FIRST_ONE), 3 for several (KM_SCARCE_FIRST). Last message: one item 8 if the previous reply class was "free" (V21_SCARCE_LAST_FREE) else 3 (V21_SCARCE_LAST_TOLD); several items 5 (V21_SCARCE_LAST_MANY) (X:723-726, 43). Budget 2 with only 1 free message (one reserved): 1 property (X:15458).
- Budget 3/4: "taken" = profile field shopper == 'lists' (X:15459). If msg_limit - msg_used <= 2 and taken: 12 (KM_LIST_SIZE, also for several items) (X:15460-15461). Else steps: one item (1,3) with the first raised to 2; two items (3,8); three or more (3,3); after the steps 12 / 8; and never above 3 until taken (X:12598, 15462-15467).

DECISION TABLE (properties per message; R = revealed, F = "don't mind", N = nothing read (did not follow, silence), C = crowded)

No clue, list phase only:
  budget 2, one item:      2, then 3 after R or N | 8 after F | 1 (first label again, alone) after C
  budget 2, several items: 3 (item 1), then 5 (next item) after R, F or N | 1 after C
  budget 3, one item:      2; then 12 after R or F, 3 after N, 1 after C; third: 12 once any list was answered, else 3; always 1 after any C
  budget 4, one item:      2; 3; then 12 once any list was answered, else 3; fourth the same
  budget 3, two items:     3; then 12 after R or F, 3 after N; third 12 if taken else 3
  budget 4, two items:     3; then 8 after R or F, 3 after N; then 12 if taken else 3
  budget 3/4, 3+ items:    3; 3 (12 at budget 3 if taken); then 12 if taken else 3
Clue:
  budget 2, one item:      [hint + 1 partner] = 2; then 2 (next hint + partner, or the next two lane labels); 1 after C
  budget 2, several items: [hint of item a + partner] = 2; then [hint of item b + partner] or 2 labels of the other item
  budget 3/4:              hint alone, next hint alone, ... ; alternates as pairs where typed; then pairs of 2 from the lanes; 1 each after any C
  planner failed (None):   as no clue, but every list cut to 2

Stated explicitly, one-item task, first message:
- Budget 2: two properties. No clue: "What A or B would you like for the ITEM?" (lane positions 1 and 2). Clue: "What HINT or PARTNER would you like for the ITEM?". One property only if the label came from an ask-first line, or one of the two messages is reserved.
- Budget 3: no clue: two properties, same sentence. Clue: ONE property, the first hinted label alone: "What HINT would you like for the ITEM?".

Late question (X:15008-15039, called on the model's buy call X:12062-12066): if a message is still unused, left() >= 8, clock <= 190 s, judges() not empty; at budget 3+ only when no order-stage step needs a message. One property at budget 3+ (X:15480).

====================================================================
3. AFTER EACH KIND OF REPLY; HOW REPLIES ARE RECOGNISED; TYPING BEFORE THE FIRST MESSAGE
====================================================================
Recognition
- By the model, KM_HEAR (X:12717-12731): "needs", "free" (don't mind), "crowded" ("complains that the message asked about too many things or wants them asked one at a time; not answers that only say they did not follow it or want it in simpler words"), "drop", "budget". Code tests crowded for question 1 (X:15439).
- No regex classifies a reply. KM_ASK_WORDS (X:12604) is used only inside quiet_reply (X:15997-16017): after at least one model read, a reply to a ONE-property question with no digit, no word of the items/keys/read values/question and no word of that list is taken as empty without a model call.
- "Did not follow" and silence are not a class: empty reading.
- Reply class, _v22_reply (X:4814-4830): 'split' if crowded, else 'reveal' if a need was added, else 'free' if the model returned a "free" entry, else 'neutral'. Stored as v21_last_reply; its only reader is _v21_scarce_size (X:751).
- When crowded is flagged, any needs in the same reading are thrown away (X:15927-15931), so a crowded reply never reveals.

After a ONE-property message (settle X:15552-15569): the label is used whatever the reply.
- Revealed: need stored. Don't mind: appended to item.free (X:15893-15896), which nothing reads. Did not follow / silence: nothing, no re-ask.
- Crowded: lists off for the rest of the episode (X:15556-15557). With nothing revealed: if the item's name is "Xs and Ys", the same label is asked again naming one part (X:15560-15563, 15817-15828); else, once per episode, if other keys of the item share a word or values with the label, "Apart from the K1 and the K2, which LABEL would you like for the ITEM?" (X:15564-15568, 15510-15512, 15487-15505).

After a LIST message (finish_ask X:15423-15449, settle X:15573-15596):
- Crowded: listing = False for good (X:15574); the FIRST label is asked again alone as the next message, at any budget (X:15575); v16_crowded set (X:15441).
- Not crowded, budget 2: every label of the list is marked used and never asked again (X:15444-15447).
- Not crowded, budget 3/4:
  - Revealed, matched to list position h (answered_label X:15598-15610: shared property words, else overlap of the heard value with that key's seen values): labels up to h used, labels after h move to the lane's front (X:15578-15579, 15596).
  - Nothing read, or a need matching no label: first label used. First 2-label list of a one-item task: the second label goes to the lane front and the first is not asked alone (V21_NO_SINGLE on, X:716, 15582-15585). Longer lists: labels 2-4 in reverse, then 5+, go to the lane front (KM_LIST_FRONT 4, X:15578, 15596); on the second miss in a row for that item they go behind the rest of the lane (X:15592-15594).
  - Don't mind, no need: first label used; 2-label first list as above; longer: labels 5+ first, rest of lane, labels 2-4 last (X:15589-15591).
- A list that got a need or a "free" sets km_list_taken (X:15430-15431), which makes the profile's shopper 'lists' (X:4822-4824) and opens the 12-long lists. It is sticky.
- Alternates: only inside the hint walk, for a hinted pick named in a question that added no need (X:2617-2627, 2713-2725).

Typing before the first message
- v21_type: a dict set in one place, by code, _v22_derive (X:4861-4864), with one field: 'basket' = 'single' or 'many'. Readers: _v21_scarce_size (X:746) and _v21_link_cap (X:758). The docstring at X:706 speaks of a "classifier"; no LLM classifier exists in this file.
- V22 profile (V22_PROFILE on, X:4682), obj.v22 = {f, d, log}, all code, no model call:
  - _v22_start at step 0 (X:4737-4762, called X:12347): items, units, pick, measure, duty_total, approval, messages, steps from the brief; talk, cap_arg, page_said from the tool schemas.
  - _v22_seen on every search reply (X:4776-4811): rows per page, hit count shown, price order, lone store, cap proven.
  - _v22_reply after each interview reply (X:4814-4830): reply counts and field shopper = 'lists' / 'splits' / 'plain' (guess).
  - _v22_derive (X:4833-4865): pace long/short at 60 steps, basket single/pair/many, interview none/single/scarce/medium/rich for 0/1/2/3/4+ messages, search type, event_prone, checkout, ending.
  - Readers in the interview: _v22_ask_opened (basket, pace, interview) and list_now (shopper == 'lists', X:15459). 'splits' and 'plain' are read nowhere.
- So before message 1 the code knows basket, budget class and clue/no-clue. Nothing about the shopper.
- Side finding: agent_main writes task_profile on the last entry of the returned dialogue (X:16955-16956, 2307-2332): questions, lists_answered, too_many_answer, and store.replies counts by class. If race bodies carry it, XING's own reply classes can be read per run.

====================================================================
4. USE OF A HEARD VALUE
====================================================================
- Filters before it becomes a need (hear X:15900-15950): pointer property fix and leading "as" strip (X:2853-2878); relation words kept for pointers (X:13300-13321); framing and limit words set from the reply's own letters (X:13263-13298); leading words cut when the rest is a value listings state under that key (plain_value X:15972-15995); heard_key (X:15952-15970): the need's property must match an asked label or a key carried by read listings; otherwise _v14_asked_label re-keys it to the one asked label whose words stand in the reply sentence holding the value (V14_HEAR_REKEY on, X:52, 102-125); needs still unkeyed are dropped (X:15944-15945). _v20_tie_fold (V20_TIE_FOLD on, X:346, 451-486): plain needs said after a "same as that listing" tie are folded into the pointer's description.
- New requirement: appended to item.told as "property: value", merged with a restated need of the same property (X:15864-15878, 128-151); "drop" entries drop requirements; "budget" replaces the budget (X:15881-15898). told needs are in needs_now (X:16235-16241) and the ledger in every status (X:5843-5863, 5931-5936). A need of 4+ words on a property no read key names is shown as "described in the shopper's words ... (decides nothing)" (X:13937-13965).
- Searches at once: value_search for every item that gained a need (X:14698-14700, 15130-15209): told values first, at most 2 queries per item; for "cheapest" further pages or a price-capped category listing (X:15173-15174, 15228-15323); up to 3 unread rows of the item's kind opened (X:15196).
- A heard value can be thrown out: one told value, no listing of the item states any word of it, and its complete search found no listing of the kind: the need is removed with "the reply gave no usable value; it is not a requirement" (X:15201-15206, 14701).
- value_probes once per episode after the interview (X:8097-8104, 10898-10978): values (told first) searched alone and paired, with the last word of the item's shelf; 8 steps, 12 for "cheapest", minus steps already spent.
- Pointer values: a need with "points": true goes to refs (X:15879-15880); early_trail runs the chain walk (X:16303-16313, 16403-16538); the value read is kept in ref_values (X:16554-16560), shown in the ledger as "(the page it points at gives: V)" (X:13973), searched when the requirement asks for that same value (X:15079-15080), and the item joins the value search (X:14698). The status repeats "[resolve first ...]" while a pointer is unread (X:5919-5922).

====================================================================
5. PROPERTY NAMES
====================================================================
- Yes, a question can name a property no listing key carries. KM_PLAN still says "An unwritten preference may be on a property that no listed key names" (X:12685). The code keeps any planner label of up to 5 words, up to 8 when the pick has a usable hint (V22_LABEL_WORDS 8, X:4689, 5213-5218, 15705-15706). Ways such a name is asked: a hinted name no key carries stays in the hint order, after the hinted keys (X:15771-15773), and at budget 3/4 gets a message of its own; a KM_OPEN property keeps the model's name when no single key matches (field_name X:14829-14845, 14780-14783); un-hinted invented names sit after all keyed picks and can be reached by long lists.
- What the code does against it: keys_first puts unkeyed names last among the picks (floor KM_KEY_FLOOR 2 carriers once 5+ listings were read, X:15802-15807); the top-3 guard; money labels dropped unless they are the item's own key, only when KM_OPEN ran (X:15707-15710).
- Label to key: equality after plural s and -our/-or, then the STORE's spelling is asked (X:15733-15735). _v20_label_key (V20_LABEL_KEY on, X:341, 366-385) only for labels over 5 words: the key all of whose words are in the label, or whose first word is the label's first word with only generic extra words (type, kind, sort, style, form, format, variety, option, X:352); id and catch-all keys skipped. Planner labels are cut at the first "and", "or", "/", ",", ";", "(" (X:15702).
- Twins: keys of one record with the same words are folded and their values joined (X:13110-13131, 13096-13108); key_table merges keys sharing a word whose values agree (X:14152-14160, 14182-14198); list partners skip names contained in one another or sharing a 4-letter word start (X:15001-15004); alternates skip such twins (X:2573-2577, 2672); a label whose property was already told is skipped (X:15483-15485). No model respelling of misspelt keys.

====================================================================
6. fork_2 v17 COUNTERPART
====================================================================
- Trigger: same two triggers (F:13820-13824, 13854-13861); ready_to_ask F:7579-7589 with opened >= 3 x items + 1 and no minus one; ask tool likewise kept from the model.
- interview F:7625-7643: widen, one planner call, then only ask_next in a loop. groups_for/ask_group exist but nothing calls them.
- Planner: ask_for_plan F:8094-8101, call 'plan' = sonnet then haiku, 6000 tokens, reasoning effort low (F:1803, 152); haiku only when heavy_plan_fits fails (F:2122-2128). PLAN differs from KM_PLAN in two places: no sentence "A property a shopper keeps to themself is usually one that most of the read listings carry ...", and rule 2 ranks by repeated values rather than "what a buyer of that kind chooses between first".
- plan_lanes / lanes_in_order F:8057-8158: labels up to 5 words; same guard (GUARD_KEYS 3, GUARD_GAP 0.34, F:139-141); spelled() also maps a label to the one wider key whose extra words are item-name words (F:8119-8121); remaining keys appended; shelf_order puts up to 2 keys in front once 30 listings of the item were read (F:36-37, 8154-8156, 8160-8187). Hints only protect a pick's top-3 place and set item order.
- Sizes, list_now F:7872-7876: 2 while 2+ messages are free, 3 on the last free one, 4 once wide_ok; 1 after lists_off. Same for one or several items. One item: "2, 3" at budget 2, "2, 2, 3" at 3, "2, 2, 2, 3" at 4.
- After a reply, settle F:7972-8001: one property: used; crowded turns lists off; re-ask only for an "Xs and Ys" item name. List, crowded and nothing new: lists off, first unused label alone. List of 3 or fewer, not crowded: ALL labels settled whatever the reply (F:7992-7995). wide_ok when one list reply answered two labels (F:7863-7866).
- hear F:8285-8295: haiku then sonnet, 2500 tokens, no reasoning setting (F:1804, 7853); same quiet_reply rule (F:8370-8381). Then _reply_limit, a second look (SENSE on haiku, REHEAR on sonnet) for needs with not/no/without (F:8320-8368), and grounded_needs: a need is dropped unless its value's numbers and words stand in the answer (F:8297-8311, 981-989).
- take_heard F:8252-8283: need appended (no merge); a "don't mind" to a one-property question also DROPS a request must on that property (F:8274-8281).
- After the questions: early_trail, trail_glued, value_search (F:7645-7652, 7450-7502). Late question F:7673-7725 with one message held back when an order-stage step needs a reply (F:2440-2446, 2106-2107).

(a) XING v2 does, fork_2 v17 does not
1. Hint-first walk, hinted property alone at budget 3/4; clue cap of 2 per message.
2. Task typing clue / no clue, and list sizes by basket and budget: 5, 8 and 12-long lists.
3. KM_OPEN: a haiku call marks requirements "open"; each is REMOVED from the musts and asked first (X:14749-14793; nothing restores it if unanswered).
4. name_needs: a word of the item's name becomes a must when exactly one key states it (X:16134-16164).
5. KM_ALTS alternates.
6. keys_first; hint voiding; ask-first line label asked alone.
7. Unanswered labels of a list asked again at budget 3/4, the front three reversed; "free" demotes them; the "Apart from ..." re-ask.
8. heard_key filter and re-key, plain_value, tie fold, need merge, needs dropped on crowded, the regex-triggered second read.
9. Removal of a heard value no listing states; value probes; price-capped listing for "cheapest".
10. Store notes riding on the reply split off and read as notes (V17_REPLY_NOTES on, X:279, 1389-1418, 15856).
11. stated_switch: no interview for "The X of the Y is Z." requests.
12. Reading before the first question capped at 40% of the steps; end-stage message not reserved at budget 2; late question allowed at budget 2 with an order-stage message.
13. Profile stamped into the returned dialogue.

(b) fork_2 v17 does, XING v2 does not
1. wide_ok (4-label lists after two labels were answered at once).
2. Short lists settled whole after any non-crowded reply.
3. Textual grounding of needs, limit words set by the reply's letters, second look and re-hear for negated needs; reader told how many things the message asked; irony rules; wider "crowded" wording; BUDGET NOW.
4. "Don't mind" drops a matching request must.
5. One message held for after the approval step; late search only for items whose cart line does not state the new value.
6. shelf_order lead; single-valued keys ranked last (F:8042, SAME_VALUE_MIN 3); "one value on nearly all" flag; wider-key label mapping.
7. Spend guard on the planner and per call, same-prompt reply cache (F:2252-2256); glued forms of read pointer values; trace.

(c) Constant only
- Opened before asking: both 3 x items + 1; XING one less on short one-item tasks.
- Pre-question reading keep: XING max(22, 60% of steps) and max(30, same); fork min(22, 55%) and min(30, 75%) under 60 steps, else 22 and 30 (F:1721-1722). Head per item 4 vs 3 under 60 steps (F:1628).
- Same in both: start by 165 s, questions until 210 s, late question by 190 s and 8 steps, left > 8 to start and > 6 to send, default 3 messages, planner COUNT 12 / 8, table of 18 keys, guard 3 / 0.34, quiet-reply rule and word list, plan sonnet-first, hear haiku-first.
- Tokens and effort: plan 3500 no reasoning vs 6000 effort low; hear haiku 8000 effort high vs 2500 no reasoning.
- Spend: XING soft 0.055, hard 0.07, last 0.082 (X:12480); fork soft 0.0264, hard 0.0377 (F:25-29, 1687-1688).
- First list of a one-item task: 2 in both. Last message: fork 3; XING 3, 8, 12 or 2 by the table.

Against the team's rule names (phase2-verification.md section 5): XING v2 has no H1 (budget 2 is "2, 3/8", singles only after a crowded reading), no H2, a conditional H3 (no-clue tasks only, after a list was answered, never after crowded), no H4, no S1. The note's open question, why XING led with one property in one pacing world of race 52: by this code a one-property first message comes from a clue task at budget 3+, an ask-first line, or a single free message, that is from the request's wording and the budget, not from any shopper signal. That link to race 52 is my inference; I read no race data.

====================================================================
7. FRAGILE, BUGGY, UNREACHABLE, TUNED; SPEND
====================================================================
Unreachable or flag off
- Cairn.interview, Cairn.late_question and Cairn's own plan_lanes/hear/finish_ask/settle/ask_group (X:8112-8184, 8357-8811): the interview runs only through KmAsk. Cairn.send and Cairn.take_heard still serve the approval/total gate (X:8877, 8908, 8978).
- KM_STORY_HINTS_ON False (X:12523): story_hints and merge_story_hints never run.
- KM_PAIR_FIRST False, KM_PAIR_CAP 0 (X:12517-12520): pairs_on, pair_partner, settle_pair dead.
- V18_GROUP_ASK False (X:321): _v18_groups and ask_group dead; groups_for has dead code after its return (X:15351-15357).
- V18_CLUE_ALONE False (X:327); V18_TRAIL_CAP False (X:332); KM_SCARCE_LAST 12 unused while V21_SCARCE_TYPED is on (X:14958-14960); KM_HEAD_KEYS False (X:3700).
- question() with samples would raise on a single sample (X:15832); never reached.

Fragile or likely unintended
- _v16_fetch_alts sets its done flag before checking eligibility (X:2608-2610, 2624-2629): if another item has had no question at that moment, alternates are lost for the episode.
- list_now returns 12 for several-item tasks, past KM_LIST_MIXED 8 (X:15460-15461).
- Crowded rests on one haiku reading with the short definition; a pacing reply it misses reads as nothing, and at budget 2 both labels are then marked used (X:15444-15447).
- No rule for "did not follow": a hinted property asked alone and met by it is lost.
- A hinted name no key carries can take a whole message at budget 3/4.
- At budget 2, after the first label of a pair is answered, the second is marked used though the shopper answers one subject only (X:15444-15447).
- KM_OPEN deletes a requirement on one haiku judgment.
- The clue cap also cuts the last message to 2.

Leaning on an undeclared regularity of some worlds
- stated_switch: the sentence template "The X of the Y is Z." means no question at all (X:8029-8037).
- The reply observation shape assumed by _v17_reply_notes: a dict with exactly one list of sentences beside the reply (X:1389-1398).
- Sizes 2 / 3 / 5 / 8 at budget 2, and "a don't-mind reply means a list of 8 is safe" (X:723-726, 751).
- "A heard value no listing states is a mishearing" (X:15201-15206).
- "Labels listed before the answered one are not held" and the reversal of unanswered tails (X:15578-15579).
- "Xs and Ys" item names as the cause of a crowded reply to a single question (X:15560-15563).
- KM_PLAN's premises that the story hints at the held-back property and that it is a much-carried key with several values (X:12685, 12691).
- One read listing fewer before asking on short one-item tasks (X:5208-5209).

Model spend of the interview per episode. Call counts and limits are from the code; the dollar figures are my estimate from the file's own rate table (sonnet 2.0 / 10.0 dollars per million tokens in / out, haiku 0.126 / 0.457; X:19-20) and prompt sizes (KM_PLAN about 890 tokens, KM_HEAR about 600, KM_OPEN about 280, by character count), not a measurement.
- Calls: 1 sonnet planner + 1 haiku KM_OPEN + 1 haiku KM_HEAR per message: 4, 5, 6 calls at budget 2, 3, 4. Plus at most 1 sonnet KM_ALTS on several-item clue tasks, rare second reads, and haiku trail/link/note calls when pointers or notes occur.
- Estimate: planner about 0.008 to 0.012 dollars; each haiku call about 0.0003 to 0.001, at most about 0.004 if it used all 8000 tokens; alternates about 0.005 to 0.008. A usual interview is about 0.010 to 0.015 dollars, up to about 0.02 with alternates, against XING's caps of 0.055 / 0.07 / 0.082 and fork_2 v17's hard ceiling of 0.0377.
