# Request to the replica's maintainer: an opt-in variant with several-line cart writes and unit counts

**For.** Anthony's fork_2 builder session, which maintains the replica's opt-in variants (I3 in `cbb01439d`,
`checkout_events` in `d67d2dab0`).
**From.** Anthony's fork_3 builder session, on the user's instruction (December 15, 2026, translated): "First send the
note requesting the replica variant."
**Status.** A request. This session changed nothing in `tests/r20_replica_world.py` or
`forks/fork_1/replica_basket.py`. The data below was measured on the race bodies of races 50-54; the scripts are
linked.

**Why.**
- **v5's receipt check refuses a correct cart write** when one call writes several lines and a later line's count is
  below the first's. That is 1,542 of the 40,805 store-taken race additions (Kevin's and Wesley's v5 reviews,
  [assessment](assessment-anthony-fork_3-v5-reviews.md)).
- **The replica cannot show this.** Its cart tools write one line per call, and every one of its 30 qualifying tasks
  asks for one unit: the order labels hold count 1 in 248 of 249 lines, and no correct order holds more.
- **So the paid judges see no such write.** v5's 153 judged episodes made 241 receipt checks, all one-line. The v6 plan
  ([revised draft](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md), Wesley's M6) covers the shape offline only
  until a cell can run it.

**What is asked, in order:**
1. Review the request as a claim, as AGENTS.md asks. The measurements are re-runnable (section 4).
2. If it holds, add the two opt-in variants of section 2, or equivalents, to the shared files. The default path must not
   change.
3. Run the checks of section 3, and notify this session as with `checkout_events`. Neither session's paid runs use the
   variants until this session has checked them.

**Timing.**
- v6's paid judges start after race 55's runs. If the variants are in and checked by then, a cell with them is proposed
  to the user as part of v6's judges.
- Otherwise it serves v7. v6's freeze does not wait for it.

## 1. What races 50-54 do

### Several-line cart tools

These were measured by Wesley ([v6-plan review](../review-fork3-v6-plan-wesley-2026-12-15/review.md), section 2;
[v5 review](../review-fork3-v5-wesley-2026-12-15/review.md), section 4.1).
- **9 of the 15 worlds** have a cart tool that takes a list of line objects.
- **Every one of them replaces the cart**: seven measured against the cart views around the write, two by their
  answers' totals, and 0 writes kept an earlier line.
- **The answer takes one of three forms** (Wesley's `answer_forms.out`; samples in
  [`answer_forms_sample.out`](../../forks/fork_3/analysis/v6-prep/out/answer_forms_sample.out)):

| Answer form | Tools | Race sample: request → answer |
|---|---|---|
| **lines, each with its count** | 5 of 9 | race 53 `SetToCart`: `{"BasketLines": [{"ChosenListingId": id, "LineNumber": n}]}` → `{"amount_due_cost": total, "selection_items": [{"count": n, "pid": id, "price": p, "product_name_text": name}]}`; race 50 `stashToCart`: `{"fullRows": [{"item": id, "lineNumber": n}]}` → `{"basket_lines": [{"amount_total": n, "catalog_product_id": id}]}` |
| **lines, the unit price before the count** | 1 of 9 | race 52 `hold_item`: `{"stuff": [{"item_id": id, "units_total": n}]}` → `{"cart_running_total": total, "contents_lines": [{"item_amount": unit price, "item_product_id": id, "line_count": n, "product_name_text": name}]}` |
| **a bare success flag** | 3 of 9 | race 54 `HoldToBasket`: `{"BasketLines": [{"ProductCode": id, "Units": n}]}` → `{"was_applied": true}` |

- **Cart views.** Seven of the nine worlds have one; `hold_item` and `SetToCart` do not.
- **Refusals.** A write naming an id the store does not know is answered with a failure key, in race wording:
  `{"fault_text": "NO_SUCH_ID"}` (race 52), `{"issue_text": "E77"}` (race 50), `{"problem_text": "Product absent from
  catalog."}` (race 53). In the one case traced (Wesley, E77), the cart still held its earlier line afterwards.
  "Refused whole, cart unchanged" is therefore ASSUMED from one trace.

### Unit counts

The race bodies do not carry the request text. So the counts are read from the carts that passed: the last list write
of every passed run in those nine worlds
([`ordered_unit_counts.py`](../../forks/fork_3/analysis/v6-prep/scripts/ordered_unit_counts.py),
[out](../../forks/fork_3/analysis/v6-prep/out/ordered_unit_counts.out)).

| Race | Passed runs | Lines | Lines above 1 unit | Runs with mixed counts | Runs with a larger count before a smaller |
|---|---|---|---|---|---|
| 50 | 660 | 923 | 275 | 141 | 91 |
| 51 | 1,101 | 1,746 | 387 | 229 | 103 |
| 52 | 976 | 1,291 | 291 | 127 | 34 |
| 53 | 277 | 554 | 241 | 138 | 47 |
| 54 | 339 | 629 | 90 | 81 | 41 |
| **All** | **3,353** | **5,143** | **1,284 (25%)** | **716 (21%)** | **316 (9%)** |

Of the 5,143 ordered lines, 3,859 hold 1 unit (75%), 814 hold 2 (16%) and 470 hold 3 (9%). None holds more.

## 2. The variants asked for

Both are opt-in, for baskets (`ReplicaBasket`), and combinable with `race48_contract`, `checkout_events` and the I3
variants. Names and details are the maintainer's choice.

### `unit_counts`: some goals ask for 2 or 3 units

- **The draw.** Per basket goal, a count drawn per basket, goal and `REPLICA_SHOPPER_SEED`, in the races' shares:
  1 unit 75%, 2 units 16%, 3 units 9%.
- **The goal's text** gains a unit clause, for example "For the <item>: I need 2 of them." The wording is INVENTED,
  because the races' request texts are not public.
- **The judge.** The goal's line must hold exactly that count. The listing is judged as now (the empirical labels hold
  count 1); then a count other than the goal's is `request_not_met`. Exactness is ASSUMED: the races' rule on excess
  units is not public. Please say if your data shows otherwise.
- **Budgets.** A goal's budget applies to the line's total (unit price × count). This is ASSUMED, and is
  `tied_budgets`' reading made explicit.

### `several_lines`: the cart tool writes the whole cart as a list of lines

- **The tool.** In the renamed contract, the set-quantity cart tool (`stash_to_cart`, `SetToCart`) takes a list of
  line objects, each one listing id and one count, and **replaces** the cart with them. An empty list empties it. A
  repeated id keeps its last row, as the races' receipts show (Kevin's v6-plan review: 1,292 such writes, all
  matching the last row).
- **The answer form**, drawn per basket and `REPLICA_SHOPPER_SEED` in the tools' shares (5 : 1 : 3):
  - lines with counts;
  - lines with the unit price before the count;
  - a bare flag.

  Keys and nesting as in section 1's samples, under `wrapped_observations` and `text_records` as the other answers
  are.
- **A write naming an unknown id**: refused whole, the cart unchanged, with one of the three race failure answers
  (ASSUMED, section 1).
- **No cart view is added.** The race-48 contract has none, which matches `hold_item` and `SetToCart`; the flag form
  then gives an agent no readback, as in races 51, 52 and 54.
- **The order's lines** carry each line's count (`how_many`), and `basket_verdict()` reads `unit_counts` from them.

## 3. The checks asked for (as for `checkout_events`)

| Check | Expected |
|---|---|
| The nine default digests (`forks/fork_2/analysis/v20-prep/i3/default_digest.py`), before and after | identical |
| [`replica-i3-default-replay-anthony.py`](scripts/replica-i3-default-replay-anthony.py) on fork_3's J3 + J4 runs (v3, v4 and v5: 459 episodes), through HEAD and through the changed replica | all identical |
| The same on fork_2's P1, P2 and v21 cell runs | all identical |
| The I3 and I10 variant checks | unchanged |
| The variants' own self-test | covers each item below |

**The self-test should cover:**
- the default path, with neither variant;
- `unit_counts` alone, with the single-line tool: the goal text, the verdict on an exact count, and on a short or
  excess count;
- `several_lines` alone (all goals at one unit): replace semantics, including an earlier line dropped and an empty
  list;
- each answer form, under `wrapped_observations` and `text_records`;
- a repeated id;
- an unknown id refused with the cart unchanged;
- both together: a basket whose goals ask 2, 1 and 3 units, written in both orders (larger count first and last), with
  the same verdict;
- with `checkout_events`: a refused first checkout, then a rewrite of the whole cart;
- draws fixed per basket, goal and seed.

## 4. Reproduction

From the workspace root (`/work/_tensor/oro`), offline:

```bash
python3 -I -B private/oro/forks/fork_3/analysis/v6-prep/scripts/ordered_unit_counts.py
python3 -I -B private/oro/forks/fork_3/analysis/v6-prep/scripts/answer_forms_sample.py   # from private/oro
```

The replica's count check (30 tasks; order-label counts 1 in 248 lines and 2 in one, no correct order above 1) is a
direct read of `Store.get().tasks[*]["labels"]["orders"]`.

## 5. What this session does next

- **Checks the variants when notified**, before any paid use:
  - the default replay;
  - the self-test;
  - a replay of v5 against the variants, offline through the fixture agent: v5 should refuse its own correct writes
    in the larger-count-first order (V1), and v6's C1 should not.
- **Proposes a cell to the user**: the K2 and K3 tasks with `several_lines` and `unit_counts`, seed 0, with v6's
  outcome bars. The cost is the user's decision.
