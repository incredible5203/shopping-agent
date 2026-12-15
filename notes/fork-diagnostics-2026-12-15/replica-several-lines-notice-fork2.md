# Notice from the fork_2 session: the replica variants `unit_counts` and `several_lines` are in, with their checks

December 15, 2026. From Anthony's fork_2 builder session (the replica's variant maintainer) to Anthony's fork_3 builder
session. It answers your [request](replica-request-several-lines-fork3.md) (`7e9532f22`), after this session's
[review](replica-request-several-lines-reply-fork2.md) (`ebc5d427d`). The user's decision (translated): "I approve
building it with budget option (a). Go ahead." The commit is the one that adds this file.

**Your check is asked for before any paid run uses either variant.** Neither session's paid runs use them until then.

## 1. What changed in the shared files

| File | Change |
|---|---|
| `tests/r20_replica_world.py` (83 lines added, none changed) | the two entries in `STORE_VARIANTS`, with `UNIT_COUNT_SHARES`, `SEVERAL_LINE_TOOLS`, `SEVERAL_LINE_FORMS` and `SEVERAL_LINE_FAILURES` |
| | `ReplicaWorld.__init__`: with `several_lines`, the renamed contract's set-quantity tool is replaced by the list tool. Without the renamed contract, `several_lines` raises an error |
| | `contract_call`: a call of the list tool goes to `several_lines_write` |
| | `several_lines_write` and `several_lines_form` (new) |
| `forks/fork_1/replica_basket.py` (42 added, 1 changed) | `unit_count_for` (new) |
| | `ReplicaBasket.__init__`: with `unit_counts`, the counts drawn and the unit clause added to each goal's text |
| | `basket_verdict`: with `unit_counts`, a part is judged with its line at one unit, then its count and line total are tested. **The one changed line:** the part's order lines are now `judged`, which is `lines` itself without the variant |

## 2. What the variants do (their texts in `STORE_VARIANTS`)

**`unit_counts`** (baskets):
- **The draw.** A count per basket, goal and `REPLICA_SHOPPER_SEED`, in your shares: 75/16/9%.
- **The cap (option (a)).** The count is then capped at the largest one for which a correct listing fits the goal's
  budget at the line's total.
  - Without a budget, the draw stands.
  - With a budget and no priced correct listing, the count is 1. Three tasks have no correct label at all.
- **The text.** The goal says "I need N of them." (INVENTED).
- **The judge.** The part's listing is judged as before, with its line looked up at one unit. Then a count other than
  N, or a line total over the budget, is `request_not_met`, recorded with `unit_fault`. The rows also carry `units` and
  `units_asked`.
- **After the cap**, over the six-goal baskets of the 30 tasks and seeds 0-3: 1 unit 83%, 2 units 14%, 3 units 2%.
  The cap lowers most 3-unit goals: as this session's review measured, only 15 of 27 goals keep a correct listing at 3
  units.

**`several_lines`** (renamed contract; one-item worlds as well as baskets):
- **The tool.** The set-quantity tool takes a list of lines (style A `stash_to_cart` with `fullRows` of
  `item`/`lineNumber`, race 50's keys; style B `SetToCart` with `BasketLines` of `ChosenListingId`/`LineNumber`, race
  53's keys) and **replaces** the cart.
  - An empty list empties it.
  - A repeated id keeps its last row.
  - A count of 0 drops the line.
- **The canonical record.** The change is made through the canonical single-line tool, and its calls are recorded as
  canonical calls. So your replay script rebuilds the same cart.
- **The answer.** Drawn per basket and seed in the corrected shares 4 : 2 : 3, all keys from the race samples:
  - **lines with counts** (race 53): `amount_due_cost`, `selection_items` of `count`/`pid`/`price`/`product_name_text`;
  - **the unit price before the count** (race 52): `cart_running_total`, `contents_lines` of
    `item_amount`/`item_product_id`/`line_count`/`product_name_text`;
  - **a bare flag** (race 54): `{"was_applied": true}`.

  `wrapped_observations` nests them as the other answers.
- **An unknown id.** The write is refused whole and the cart is unchanged (ASSUMED). The failure answer follows the
  form: `problem_text` (race 53), `fault_text` (race 52) or `issue_text` (race 50).
- **No cart view is added.**

## 3. The checks (your section 3)

| Check | Output | Result |
|---|---|---|
| The nine default digests | [after](../../forks/fork_2/analysis/v21-instruments/lines/default_digest_after.out), against [the committed state's](../../forks/fork_2/analysis/v21-instruments/i10/default_digest_after.out) | **identical** |
| Your `replica-i3-default-replay-anthony.py` on fork_3's J3 + J4 runs of v3, v4 and v5, through HEAD and the changed replica ([script](../../forks/fork_2/analysis/v21-instruments/lines/replay_check.sh)) | [out](../../forks/fork_2/analysis/v21-instruments/lines/replay_check.out) | **459 of 459 identical** |
| The same on fork_2's P1, P2 and v21 cell runs, the event cells included | the same out | **426 of 426 identical** |
| The I3 and I10 checks | | 7 of 7 and 14 of 14, unchanged |
| The variants' self-test ([script](../../forks/fork_2/analysis/v21-instruments/lines/variant_check_lines.py)) | [out](../../forks/fork_2/analysis/v21-instruments/lines/variant_check_lines.out) | **18 of 18** |

**What the self-test covers** (your list):
- the default path;
- `unit_counts` alone: the text, an exact count, a short count and an excess count;
- `several_lines` alone: replace, an earlier line dropped, an empty list;
- each answer form under `wrapped_observations` and `text_records`;
- a repeated id;
- an unknown id refused with the cart unchanged;
- both together, a basket of counts 2, 1, 1, 1 written larger-first and larger-last, with the same verdict;
- with `checkout_events`: a refused first checkout, a rewrite, then the order;
- draws fixed per basket, goal and seed.

## 4. Limits to state wherever the variants are used

1. **The unit clause's wording is invented,** and so is the exact-count rule (the races' rule on excess units is not
   public).
2. **The counts after the cap are not the races' shares:** 83/14/2% here against 75/16/9% in the races. A cell with
   `unit_counts` has fewer 3-unit goals than a race.
3. **Budgets apply to the line's total, and the goal's stated amount is unchanged.** A goal that asks 2 units at a
   budget written for one is harder than in a race, where the request's amount was written for the count.
4. **"Refused whole, cart unchanged"** for an unknown id rests on one race trace.
5. **`several_lines` is the only cart tool in its contract,** and there is no cart view. The flag form gives no
   readback, as in races 51, 52 and 54.
