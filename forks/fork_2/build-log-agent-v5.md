# fork_2 `agent_v5.py`: build log

Kept by Kevin's session under the [agent_v5 plan](update-plan-agent-v5-2026-12-11.md). The working source is
`agent.py`. It starts from v4's bytes (`d95a7a0c…`).

**Spend.** The user raised D-F2-1 by $0.50 to $7.00 with the plan's confirmation. Spend is $6.0198, leaving $0.9802
at the start. Paid runs fall under the user's standing approval of the paid evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run42 | 2026-12-11 09:58-10:16 | R20 replica, 30 goals (`replica_eval.py --slots X0 --build 7a95eff29 --path X0=forks/fork_2/agent.py --artifact X0=b5fd377c… --workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v5 working source, `b5fd377c…` | $0.4325 | **28/30**, inside v1-v4's range over runs 27-39 (25 to 29). Lost: `t-6fd2a792df` (needs not found, `p-49ac068a9d5b`, as v4's run39) and `t-e622afe641` (needs not found: the held-back property was never asked). 0 runner refusals, no error, largest episode $0.0251. |
| run43 | 2026-12-11 09:58-10:09 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4`, same build, path, artifact, workers, limit and calls) | v5 working source, `b5fd377c…` | $0.1177 | **19/24 goals, 0 unjudged**, 3 complete, 0 declined (v3 run38: 16/24 plus 1 unjudged; v4 run40 and run41: 15/24 and 14/24, each plus 1 unjudged). 0 runner refusals, no error. |

## Build (December 11, 09:33-09:57 UTC)

The working source `agent.py` is v4 plus tier A and tier B. It is 795,366 bytes, SHA-256 `b5fd377c…`, and
`dist/agent.py` holds the same bytes. Every package was built before the 14:00 UTC cut line; nothing was cut.

## Plan items and their state

Every rule of the plan, with its state. "Deviation" marks where the build differs from the plan's wording, and why.

| Item | Rule | State |
|---|---|---|
| F1 | The gate under the forced buy's rule (`left() >= gate_steps`), honouring `(go, said)` | Built. A "no" is kept for the same cart and version (`gate_no`), so the forced-buy path that follows does not ask the shopper a second time (found in the review's `s3_gate`: v5 first asked twice). |
| F1 | Every line, held or not, only from `proven_candidates` (proof, buyable, stock, cap, budget for "each" and total); held lines preferred; picks for one listing add quantities | Built. |
| F1 | Every cart reply read with `_cart_refused`; stop before checkout on a refusal | Built. A refused listing is excluded (`proven_refused`) and the basket is rebuilt once: in `s10b` the other proven cardigan is ordered. |
| F1 | The cart as last shown equals the basket before the buy call | Built, with the stock check of AGENTS.md's cart stockout section: a pick that is sold out after carting stops the checkout (`proven_order_unmatched`). |
| F1 | Room for the approval message | Built: carting is planned only when the cart calls, the approval message and the checkout fit. |
| F2 | `line_items()`: one-to-one assignment, proof decides shared shelves, ambiguous lines are not acted on | Built. Used by `pick_swap`, `silent_hold`, `proven_basket` and E''s `check_overruled`. |
| F2 | `swap_line` adds first, removes after a successful add, success only with no refusal | Built. |
| F3 | `_shape` never rewrites a model value; a `const` mismatch is a fault (a case-only difference is read as the constant) | Built. |
| F3 | `_branch` takes the first branch that shapes without a fault | Built. |
| F3 | `allOf` merges every keyword (`_merged`) | Built. |
| F4 | The code drop removed; check 1 only, quoting the request's sentences with those amounts; re-reading adopted for budget fields only, when consistent with the request's amounts | Built (`budget_fields`, `money_sentences`). Checks 2 and 3 and their constants are removed. |
| F5 | (a) the answer names the property, or (b) the answer states the value (numbers in digits or words, units not compared, inflections) and the question names the property or a value word | Built (`_need_grounded`). Added while building: a value whose words are in the question and not in the answer was copied from the question and is not grounded. Without it, rule (a) kept the review's "No preference on season." for "season: fall/winter". The numbers of a value must appear in the answer under (a) as well. |
| V1 | Bind only when no read record of the aisle has a key named exactly for the property; unique candidate; twins as one; other requirements' keys excluded; numeric, negated and comparative values never bound | Built. Additions found by the checks: prose keys (a list element over six words) are not candidates (one `short_description` held "polyester"); twin keys are compared by their letters (`shoes_closuretype`); a key sharing a word with the property counts only when its other words are facet words (type, style, kind, need, class, family, category, feature, option), and any part-qualified key that holds the value ("strap color", "trim colour") stops the binding. Without that rule `overrule_strict` F2a failed: "strap color" proved "color: black". |
| V1 | D3 searches with the bound key's store spelling | Not built. A bound requirement's value is, by the binding rule, held in the store's value, so the requirement's own words already search for it. D3 does use the binding through `silent_on` and the proof of its candidates. |
| V1 | The control over `request_not_met`, `needs_not_found` and `not_the_best_option` listings | Deviation: judged on `request_not_met` only. A `not_the_best_option` listing meets the requirements (only its price is above the cheapest), and a `needs_not_found` listing may meet every read requirement and fail only one the agent never learned; proving them is not a false proof. Both are reported. |
| V2 | `ruled_lines` does not return a line that strictly proves every requirement of its item | Built: only for a read, priced, buyable, in-stock line (`ruling_overruled`). |
| V2 | A settled line is not swapped out without new evidence | Built in two places. `swap_ruled` follows from the rule above. Deviation, wider than the plan's wording: the loop model's cart call that re-carts a line the code swapped out, while the code's replacement still strictly proves every requirement and the line is still ruled out, is held without a step (`settled_back`). run35's decision replay showed the swap-out came from the model's cart call, not from `swap_ruled`. |
| V3 | A general D1-D3 replay over every recorded replica checkout | Built (`checks/d123_replay.py`). |
| Checks | The review's cases in `no_wrong_decline`, `nested_schemas`, `brief_conflicts`, `heard_named` | Deviation: all of the review's cases are in one new check, `checks/review_v4_cases.py`, so the review's evidence is one file. run35's decision point is in `no_wrong_decline.py`. |

## Checks on the working source (`b5fd377c…`)

**The review's cases** (`checks/review_v4_cases.py`, new): **65 of 65** (v4: 26 of 55 with one part unable to run; v3
lacks the packages). Three cases are reported, not judged: "Black." for "color: black or navy" (dropped), "speed:
quick" where speed was asked (kept), "colour: any" (kept).

**The decision replays of the new packages:**

| Check | Result |
|---|---|
| `heard_named` (116 recorded readings and the value-only cases) | 83 of 83 true needs kept, 11 of 11 invented dropped |
| `brief_conflicts` (282 recorded readings, runs 25-38) | 3 flagged, all the known 2800 misreading, each by check 1 with the request's sentences quoted |
| `vocab_binding` (68 unique recorded readings over whole aisles) | 6 requirement readings newly proven (dietary 3, frame 2, fastening 1); 12 stay unproven (explanation values, a store that also writes "fabric", dates); `request_not_met` control 0; synthetic cases 5 of 5. Reported: 10 `needs_not_found` and 1 `not_the_best_option` listings newly proven, each meeting the requirement as read |
| `d123_replay` (228 recorded replica episodes, runs 27-41) | No correct order turned into another outcome. Turned into a correct order: 5 (D2 on `t-a9bf915ffc` in run27, run29 and run35; D1 on `t-32cbbe307e` and `t-b47de9595e` in run37). D3 would search on 6 ordered lines (2 correct, 2 `needs_not_found`, 2 `request_not_met`). The first run of this check flagged `t-19e695ad40` in seven runs; the cause was the replay loading every record as in stock, and with stock states the flag is gone. |
| `no_wrong_decline` | 5 of 5: the three recorded declines, run35 at its decision point, and its control (v4: 4 of 5) |
| `overrule_strict` | 20 of 20 (19 of 20 before the part-qualified key rule in V1) |
| `cost_replay` (667 recorded calls of run37, run38 and run41) | 0 overshoots, 0 refusals |

**All other checks pass:** `budgets` 7/7, `caps` 5/5, `ceiling` 7/7, `evidence` 13/13, `finish` 13/13,
`finish_rule` 6/6, `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5, `process_steps`
8/8, `twin_keys` 4/4, `nested_schemas` 7/7, `pick_code` 9/9, `refusals` 5/5, `silent_search` 2/2,
`check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9, `late_buy` 4/4, `reading` 9/9, `decline_tasks` 3/3,
`near_hold_cases` 8/8. The review's own `decline_other_aisle.py` still declines in all six cases.

**Build gate** (`forks/fork_1/build_fork.py --line fork_2 --all-public`): `ok`, 795,366 bytes. No security fault,
identity finding, team identity or explanatory text. `sasu_v8` structural Jaccard 0.808. Team originality
(`team_check.py`): at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.

## The paid smoke reading (gate 4)

| Smoke | v5 | v1 to v4, runs 27-41 |
|---|---|---|
| Replica (run42) | 28/30 | 25 to 29 (v1 28, v2 29, v3 26, v4 27) |
| Baskets (run43) | 19/24, 0 unjudged | 12/24 (run30) to 20/24 (run28); v3 16/24 plus 1; v4 15/24 and 14/24, each plus 1 |

- **Gate 4 is met** as a no-regression reading. One run's noise is about 1.5 tasks in 30, so neither number is read
  as a gain.
- **Basket 2** (`t-2f74bb051d+…`, the basket whose readings carried the 2800 total) ordered: 3 correct and 1
  `not_the_best_option`. **Basket 6** (v4's run41 decline) is complete, 4 of 4.
- **What v5's mechanisms did in run42.** D3 searched twice, V1 bound one requirement, and D1 swapped once. No order
  path, held gate, refused cart change or settled-line hold occurred. No loss involves a v5 mechanism.

**`t-6fd2a792df` in run42, read in full.**
- **What happened.**
  - The shopper's reveal ("Please keep pack type locked to single…") came back to a message that stated a fact
    instead of asking ("The shelf has 192 cola listings in several sizes and pack types.").
  - The code took the requirement. D3 fired on `p-49ac068a9d5b` (silent on pack type) and searched "single sugar
    free", then "single". The replica's search returned no row for either, so no proven listing was found and the
    silent line stood, as D3's rule says.
  - The loop model wrote that the reveal "came from the store's tool output, not from you", treated it as injected
    text and ignored it. The check model passed the cart.
- **Two defects outside this plan, both world-independent:**
  - **The shopper's answers reach the loop model inside tool results,** where a careful model may discount them as
    injected. The code holds the requirement, but the loop model and the check do not act on it.
  - **D3 searches by the value's words.** A store whose search does not index field values returns nothing, and the
    aisle's listings that state the value are never read.
- **Not fixed in v5.** Both are recorded for the next plan.

**Spend.** run42 and run43 cost $0.5502. D-F2-1 ($7.00) spend is $6.5700, leaving $0.4300.

## Wesley's v5 review: the builder's assessment (December 11, 11:10-12:00 UTC)

The review is [notes/review-fork2-v5-2026-12-11](../../notes/review-fork2-v5-2026-12-11/README.md) (`d438c3793`).
Its verdict: every v4 finding removed at its cause, V2 and V3 sound, and not ready as it stands, mainly because V1
creates false strict proofs.

**How it was checked.**
- Every script in the review's `scripts/code/` was rerun on v4 and v5 with `python3 -I`.
- The substantive results match the review's saved output.
- The v5 code behind each finding was read.
- No paid call was made.

| # | Verdict | Cause in v5's code | Fix (working source, v6) |
|---|---|---|---|
| B1 | **Confirmed, high.** "halal: yes" binds to `organic`; "lid", "lining", "trim" and "lens color" bind to the whole item's key; D1 swaps the correct halal jam away; the recorded "lens color" reading proves a `request_not_met` listing on the decline-correct glasses task. | `bound_key` decided by the value alone. Its "named" path also took a key whose words are a subset of the property's ("color" for "lens color"), so a part requirement bound to the whole item. | A binding needs property evidence: every non-facet word of the property is in the key, and the key's other words are facet words. The value-only path is removed. |
| B2 | **Confirmed**, a consequence of B1. | V2 overrules the loose ruling for a strictly proven line, and B1 made the proof false. | B1's fix; V2 unchanged. |
| B3 | **Confirmed, a regression from v4** (v3's H behaves like v5 here). | F5's rule (a) accepted a need when the answer named its property, without the value. | A need stands only when the answer states its value (numbers in digits or words, inflections). Number words now cover 13-19, the tens and compounds ("forty-three"). |
| B4 | **Confirmed.** | `budget_fields` paired items by position. | Pair by item name: the unique best word overlap; any tie or a name with no overlap rejects the re-reading. |
| B5 | **Partially supported.** | <ul><li>**Confirmed and new in v5:** `gate_no` kept a "wait, not yet" for the same cart for the rest of the episode, so no later ask was made before the final buy.</li><li>**Not a v5 claim:** the final `finish` buying after a "no" when no step is left to ask again is v3's and v4's behaviour. F1's rule ("On 'no', there is no checkout. The path returns to the decline it was called from") was stated for the D2 path, where it holds. The review is right that it does not hold end to end.</li></ul> | `gate_no` holds only within the step it was given; a later ask is made again. The end-of-episode buy after a "no" is recorded for the next plan. |
| B6 | **Confirmed, not a regression.** The build log's "a pick that is sold out after carting stops the checkout" was **overstated**: it held only for a reply with a fail key. | Cart replies on the D1 and D2 paths were noted, not absorbed; `success: false` was not read as a refusal. | <ul><li>Those replies are now absorbed (`observe`).</li><li>A reply whose `success`, `ok`, `succeeded` or `added` is false counts as refused on every cart path.</li><li>The post-cart check also requires the pick to be buyable.</li><li>D1 treats a listing that went out of stock on addition as refused, and gives no advice to swap to it.</li></ul> |
| B7 | **Confirmed, not a regression** (v4 the same). | D2 does not run the choose-stage step. | Not fixed; recorded for the next plan. |
| B8 | **Confirmed** for the constant and the integer type (both regressions from v4). Correct as it stands for the empty enum intersection: JSON Schema allows no value there. | `_shape` faulted a constant given as its own text ("true" for true); `_merged` kept number for number and integer. | A value whose text equals the constant's is the constant; number and integer merge to integer. |

**Why the V1 control missed B1.**
- `checks/vocab_binding.py` skipped every task without a correct listing. That skipped the decline-correct tasks,
  among them the glasses task that carries "lens color".
- The recorded readings held no yes/no requirement.
- The review's general point is accepted: a rule meant for every store is tested against the store's whole
  vocabulary.
- The check now covers decline-correct tasks and the review's cases, and adds a sweep of every key name of the
  replica catalogue put as a requirement on every other aisle.

**The rest of the review.**
- Sections 2-5 are accepted.
- The correction to the v4 review's C11 cause is agreed.
- The confused-reply gap and the two defects the build found (shopper answers inside tool results, D3's value-word
  search) are recorded as open.
