# fork_2 `agent_v5.py`: build log

Kept by Kevin's session under the [agent_v5 plan](update-plan-agent-v5-2026-12-11.md). The working source is
`agent.py`. It starts from v4's bytes (`d95a7a0c…`).

**Spend.** The user raised D-F2-1 by $0.50 to $7.00 with the plan's confirmation. Spend is $6.0198, leaving $0.9802
at the start. Paid runs fall under the user's standing approval of the paid evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|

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
