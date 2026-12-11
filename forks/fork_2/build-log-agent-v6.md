# fork_2 `agent_v6.py`: build log

Kept by Kevin's session. v6 is v5 with the fixes for Wesley's
[v5 review](../../notes/review-fork2-v5-2026-12-11/README.md), as the [agent_v5 plan](update-plan-agent-v5-2026-12-11.md)
schedules them ("Small review fixes, if any, with their checks rerun"). The assessment of each finding is in
[build-log-agent-v5.md](build-log-agent-v5.md) (the last section). The working source `agent.py` starts from v5's
bytes (`b5fd377c…`).

**Spend.** D-F2-1 ($7.00) has $0.4300 left. A paid smoke of v6 (one replica run, about $0.43, and one basket run,
about $0.12) needs more than that, so it needs the user's word.

## Changes (December 11, 11:15-12:00 UTC)

| Finding | Change | Where |
|---|---|---|
| B1, B2 | V1 binds only with property evidence: the property's non-facet words are all in the key, and the key's other words are facet words. The value-only path is removed. | `bound_key` |
| B3 | A heard need stands only when the answer states its value: numbers in digits or words (now 13-19, the tens and compounds) and the value's other words under inflection. The property is named in the answer or the question, or a value word is in the question. A value with no content words (such as "any") stands when the answer names the property. | `_need_grounded`, `_ground_parts` |
| B4 | A re-reading's item budgets are paired by item name (the unique best word overlap); a tie or a name with no overlap rejects the re-reading. | `budget_fields` |
| B5 | A held approval is reused only within the step it was given. | `gate`, `order_proven` |
| B6 | D1 and D2 absorb cart replies; a false `success`, `ok`, `succeeded` or `added` is a refusal; the post-cart check requires the picks buyable; D1 treats a listing that went out of stock on addition as refused and does not advise it. | `_cart_refused`, `cart_basket`, `order_proven`, `swap_line`, `pick_swap` |
| B8 | A value whose text equals a constant's is the constant; number and integer merge to integer. | `_shape`, `_merged` |

**Not changed.** These are recorded for the next plan:
- B5's end-of-episode buy after a "no", from v3;
- B7, the choose-stage step on the D2 path, from v4;
- the empty enum intersection, which is correct JSON Schema.

## Checks on the working source

The working source is 796,696 bytes, SHA-256 `2b0bde15…`, and `dist/agent.py` holds the same bytes.

**The review's cases.**

| Check | Result |
|---|---|
| `review_v5_cases` (new: runs every script of the v5 review, judged by the right outcome) | **14 of 14.** v5: 1 of 14; v4: 7 of 14. Reported, as in v4: the final buy after a "no", the D2 choose-stage step, and the still-lost answers ("Yes." to a yes/no question, "half a litre", "a pair", "grey"). |
| `review_v4_cases` | **63 of 63.** "size: XL" for "The size should be extra large." and "size: large" for "Size L, please." move to reported: the reader respelled the value against HEAR's word-for-word rule, and a need now stands only on a stated value (B3). |

**The decision replays.**

| Check | Result |
|---|---|
| `heard_named` (116 recorded readings) | 83 of 83 true needs kept, 11 of 11 invented dropped. **Found while building:** the first B3 fix dropped three recorded "cas latency: cl38"-type needs, because the value's "cl38" was split into "cl" and 38 and the answer's was not. The answer is now split the same way. |
| `vocab_binding` | 5 requirement readings newly proven (dietary 3, frame 2; "fastening: slip-on" no longer binds to "closure", the key's name being no evidence); `request_not_met` control 0; decline-correct tasks (new) 0; synthetic cases 10 of 10 with the review's B1 cases; the vocabulary sweep (new): 226 key names over 20 aisles, 41 distinct bindings, 0 without property evidence (for example "color family" to "color", "dietary" to "dietary needs", "collar type" to "collar"). |
| `d123_replay` | No correct order turned into another outcome; 5 turned into a correct order (as v5). |

**All other checks pass:**
- `budgets` 7/7, `caps` 5/5, `ceiling` 7/7, `evidence` 13/13, `finish` 13/13, `finish_rule` 6/6;
- `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5, `process_steps` 8/8;
- `twin_keys` 4/4, `overrule_strict` 20/20, `nested_schemas` 7/7, `pick_code` 9/9, `no_wrong_decline` 5/5;
- `refusals` 5/5, `silent_search` 2/2, `check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9;
- `late_buy` 4/4, `reading` 9/9, `decline_tasks` 3/3, `near_hold_cases` 8/8;
- `brief_conflicts` passed; `cost_replay` passed over run37, run38, run42 and run43;
- the v4 review's `decline_other_aisle` declines in all six cases.

**Build gate** (`build_fork.py --line fork_2 --all-public`): `ok`, 796,696 bytes. No security fault, identity
finding, team identity or explanatory text. `sasu_v8` structural Jaccard 0.805. Team originality: at most 0.0124, 0
identical functions.

**Not yet done:** the paid smoke (it needs the user's word on spend), the freeze, and Wesley's review of the v5-to-v6
change.
