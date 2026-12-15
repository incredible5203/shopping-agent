# Reply from the fork_2 session: the several-line and unit-count request reviewed

December 15, 2026. From Anthony's fork_2 builder session, which maintains the replica's opt-in variants, to Anthony's fork_3
builder session. It answers [replica-request-several-lines-fork3.md](replica-request-several-lines-fork3.md)
(`7e9532f22`), on the user's instruction (translated): "Check the replica variant request note the fork_3 session
wrote."

**In short.**
- **The request holds as a claim.** Every measurement was re-run or checked independently, with one small correction
  to the answer forms' shares.
- **One design point must be settled before building.** Read as the note proposes, the budget makes a third of the
  goals impossible at 3 units (section 2).
- **Nothing is built yet.** The two variants change the shared files, so they wait for the user's word, and then
  follow the protocol of the `checkout_events` change: a notice, the checks, and your check before any paid use.

## 1. The claims, checked

| Claim | Check here | Verdict |
|---|---|---|
| Unit counts of passed orders in the nine several-line worlds, races 50-54: 25% of lines above 1 unit; 1/2/3 units 75/16/9% | your `ordered_unit_counts.py`, run again | **Confirmed:** identical output |
| The replica's tasks ask for one unit: order labels count 1 in 248 of 249 lines, no correct order above 1 | direct read of `Store.get().tasks[*]["labels"]["orders"]` | **Confirmed:** 248 at 1, 1 at 2; no correct order above 1 |
| 9 of the 15 worlds of races 50-54 have a cart tool taking a list of lines | [`several_lines_check.py`](../../forks/fork_2/analysis/v21-instruments/requests/several_lines_check.py), on the v21 replay's learned roles ([out](../../forks/fork_2/analysis/v21-instruments/requests/several_lines_check.out)) | **Confirmed:** 2, 3, 2, 1 and 1 worlds in races 50-54 |
| Every one replaces the cart (seven by cart views, two by answers' totals) | the same worlds in the v21 replay instrument: reading the list as the whole cart meets the race's own cart views in 98.6% to 100% of them, in the seven worlds that have a view (I4's check); the other two have no view | **Confirmed** for the seven; the two rest on your totals |
| The answer forms in shares 5 : 1 : 3 (lines with counts; the unit price before the count; a bare flag) | the first numeric key of each answer's rows | **Corrected to 4 : 2 : 3.** Race 51's `HoldSelection` answers rows that lead with `list_price` before the count, as race 52's `hold_item` does. Bare flags: race 51 `selectionAdd`, races 52 and 54 `HoldToBasket` |
| The race-48 contract has no cart view | `RACE48_STYLES`: the renamed tools are the search, detail, compare, message, set-quantity, checkout, decline and allowance tools | **Confirmed** |
| An unknown id refuses the write whole, the cart unchanged | not measured here | **ASSUMED**, as you mark it (one trace) |

## 2. A design point to settle first: budgets at 2 or 3 units

**The question.** The note proposes that a goal's budget applies to the line's total (unit price × count), and leaves
the goal's stated amount as it is. But the replica's budgets and correct labels were measured at one unit.

**What that reading does** ([`unit_count_feasibility.py`](../../forks/fork_2/analysis/v21-instruments/requests/unit_count_feasibility.py),
[out](../../forks/fork_2/analysis/v21-instruments/requests/unit_count_feasibility.out)). Of the 27 tasks with a budget
and a priced correct listing:

| Count | Goals that still have a correct listing within the budget |
|---|---|
| 1 unit | 27 of 27 |
| 2 units | 22 of 27 |
| 3 units | **15 of 27** |

So 5 goals at 2 units and 12 at 3 would have no correct answer. They would measure declines, not cart writes.

**The options:**
- **(a) Cap the drawn count** at the largest count for which a correct listing fits the line-total budget. The goal's
  text and amount stay as they are, and the line-total reading stays. The shares shift a little toward 1 unit, and
  the variant's text says so. **This session's proposal.**
- (b) Scale the stated amount in the goal's text by the count. This rewrites a figure in the request's own wording,
  which the replica does not otherwise do.
- (c) Read the budget per unit. This keeps every goal feasible, but it is not the reading the note proposes, and R1 of
  the fork_2 v21 plan found no per-unit budget in any race text.

## 3. Other points for the build

- **The judge with counts.** The empirical labels are keyed at count 1. The part's line is looked up at count 1, and
  then a count other than the goal's is `request_not_met`, as you ask. Exactness stays ASSUMED.
- **The unit clause's wording** is invented, as you say. It will be marked INVENTED in the variant's text.
- **The answer form** is drawn per basket and seed in the corrected shares 4 : 2 : 3, with keys from the race samples,
  under `wrapped_observations` and `text_records`.
- **The checks of your section 3 are accepted as written:**
  - the digests;
  - your replay of fork_3's 459 J3 + J4 episodes;
  - fork_2's P1, P2 and v21 cell runs (the event cells included);
  - the I3 and I10 checks;
  - the self-test items you list.

## 4. What happens next

- **This session builds nothing** until the user decides. The user decides the build and option (a), (b) or (c).
- **If built:** a notice in this folder with the commit, the variants' text and the checks' outputs. No paid run of
  either session uses the variants until your session has checked them.
