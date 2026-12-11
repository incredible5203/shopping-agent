# fork_2 update plan: `agent_v5.py` (confirmed)

**Status.** Confirmed by the user on December 11, 2026, about 09:33 UTC, with the spend raise of section 5 ("The v5 plan is
confirmed and the budget raise is approved. Start the build.", translated). The build is recorded in
[build-log-agent-v5.md](build-log-agent-v5.md). The draft was written about 09:30 UTC. The user asked for it after
[Wesley's v4 review](../../notes/review-fork2-v4-2026-12-11/README.md) and the builder's
[assessment of it](build-log-agent-v4.md) (the last section there):
- "Write the v5 plan draft." (translated)
- "If the attempt at a fixed version is not completed, I will decide whether to enter the race with v3."
  (translated)

**Builder and author.** Kevin's session. **Reviewer.** Wesley.

**Baseline.** v4 (`agent_v4.py`, `d95a7a0c…`), which is not a submission candidate. v5 = v4, with the review's
findings removed at their cause, plus the new packages below. v3 (`d16586b8…`) stays the frozen race-51 candidate
until v5 passes every gate.

**Method (binding).** The v4 method holds:
- **The principle.** A package removes an invariant defect of our own code. No rule depends on a race's rates,
  dialect or catalogue.
- **The judge.** An exact decision replay.
- **The build rules.** The $0.0377 ceiling with its pre-call check, the size limit, no identity or explanatory text,
  no code from other lines, and D44.

**Two additions from the v4 review:**
- **Every reproduction in the review becomes a check.** Each case gets its right outcome, not v4's. They are rebuilt
  in our own checks from the review's scripts (`scripts/code/`, `d5_cases.py`, `d5_numeric.py`).
- **Every plan item is built or reported as not built.** The build log lists each rule of this plan with its state.
  v4's unreported omission (D2's order of authority) is not repeated.

## 1. Fixes to v4's packages (tier A: required for any v5)

### F1. D2 orders through the checkout's own checks (C1-C4)

**Cause.** `order_proven` is a second checkout path. It re-implemented the checks the existing checkout already makes,
and left four of them out:
- the gate's answer (C1);
- the gate's step threshold (C2);
- the cap and budget for held lines (C3);
- refused cart replies (C4).

**Change.**
- **The gate.** `order_proven` calls the gate under the same rule as the forced buy in `finish`: when
  `left() >= gate_steps`. It honours `(go, said)`. On "no", there is no checkout. The path returns to the decline it
  was called from, as v3's `forced_buy_held` does.
- **The basket.** `proven_basket` takes every line, held or not, only from `proven_candidates`:
  - strict proof;
  - buyable and in stock;
  - within the item's cap;
  - within the budget, for an "each" scope as well as a total.

  A held line is preferred when it is among them. Picks for the same listing add up their quantities instead of
  overwriting.
- **The cart replies.** Every cart reply is read with `_cart_refused`. On a refusal, `order_proven` stops before the
  checkout and traces `proven_order_refused`. The cart as the store last showed it must equal the basket before the
  buy call.

**Decision replay.** The review's `s3_gate`, `s3b_gate_off`, `s2c`, `s2e` and `s10b` become cases of
`checks/no_wrong_decline.py`:

| Case | Right outcome |
|---|---|
| "No, please don't order it." at the gate | No purchase |
| Two steps left, approval due | Cart, the approval message, then checkout |
| A held line above an "each" budget | Not ordered |
| A refused add | No checkout of a partial basket |

The six recorded wrong declines must still end in the proven order. `decline_tasks` 3/3, `decline_verify` 9/9 and
the review's `decline_other_aisle.py` must still decline.

### F2. D1 and D3: lines belong to items, and swaps are verified (C5, C6)

**Cause.**
- `item_number` gives a line to the first item that owns its shelf. Two items on one shelf then share one line.
  E''s `check_overruled` (v3) uses the same mapping.
- `swap_line` drops the old line before adding the new one, and counts any reply as success.

**Change.**
- **New `line_items()`.** It assigns cart lines to items one to one, among each line's owners (`line_owners`). A line
  that proves one owner's requirements and not another's goes to that owner. A line still owned by several items
  after that is ambiguous: D1, D3 and E' do not act on it, so the code fails closed.
- `pick_swap`, `silent_hold`, `proven_basket` and `check_overruled` use `line_items()` instead of `item_number`.
- **`swap_line`.**
  - It adds the new line first and reads the reply with `_cart_refused`.
  - It removes the old line only after a successful add.
  - It reports success only when no reply was refused.
  - A swap that cannot add leaves the cart as it was.

**Decision replay.**

| Case | Right outcome |
|---|---|
| `s1_shared_shelf`: a blue and a red cardigan, cheapest pick | Each keeps its own line |
| `s10_addfail`: the add is refused | Trace `moved: False`, and the old line is still in the cart |

`pick_code` 9/9, `silent_search` 2/2 and `overrule_strict` 20/20 must still pass.

### F3. D8 chooses a union branch by its discriminator and never rewrites a value (C7, C8)

**Cause.**
- `_branch` takes the first branch whose type fits.
- `_shape` replaces a value that differs from a `const` with the `const`.
- The `allOf` merge copies only a few keywords.

**Change.**
- **`_shape` never rewrites a value given by the model.** A value that differs from a `const` is a fault. `_filled`
  still supplies a missing required `const`.
- **`_branch`** shapes the value against each branch on a copy. It takes the first branch with no fault. If none fits,
  it takes the first branch whose type fits and reports its faults. A `const` or single-`enum` field therefore
  decides the branch.
- **`allOf`** merges every keyword:
  - properties, recursively;
  - required, as a union;
  - enum and type, as an intersection;
  - const;
  - minimum and maximum, the stricter of each;
  - items, default, additionalProperties and description.

**Decision replay.** `checks/nested_schemas.py` gets the review's `s8_disc` and `s7_d8` cases:

| Case | Right outcome |
|---|---|
| A nested or top-level `const` union | `{"op": "remove"}` stays "remove", with no fault |
| An `enum` union | No false fault |
| An enum under `allOf` | An invalid value is flagged |

The seven existing cases must still pass.

### F4. D4 asks and never overrides (C9, C10)

**Cause.**
- The code drops a total itself (`brief_total_dropped`).
- Checks 2 and 3 are lexical.
- A re-reading is adopted for having fewer conflicts, which is not the same as being a better reading.

**Change.**
- **The code drop is removed.**
- **Only check 1 stays:** a total below an item's own limit, or equal to one. It is raised as a conflict that quotes
  the request's own sentences carrying those amounts.
- **The re-reading** may change only the budget fields the conflict names: the total, its scope and the item
  limits. Its other fields are not taken. It is adopted only when its budget fields are consistent with every amount
  the quoted sentences give. Otherwise the first reading stands.

**Decision replay.** `checks/brief_conflicts.py` adds the review's `s5_brief` cases:
- no conflict for "20 pounds" of weight, "$10 each", a reference price, "50 cents" in a specification, or "It has to
  arrive before the weekend";
- "altogether no more than $180" with a $200 item limit keeps its total of 180.

The recorded run30, run32 and run38 misreadings must still raise conflict 1.

### F5. D5 grounds a need with the comparison our proof code already uses (C11)

**Cause.** D5 compares plain words. A value the answer states in another form is then dropped: a number in words, a
plural, a unit spelled out, or a size letter.

**A correction to the review.** It attributes C11 to HEAR asking for the store's spelling. HEAR asks for the answer's
own words ("Copy the value word for word as the answer says it"). The contradiction is between D5's plain word
equality and how readers write values, and our own code can remove it.

**Change.** A need stands when either holds:
- **(a) The answer names the property** (v3's H rule). This keeps "The size should be extra large." for "size: XL".
- **(b) The answer states the value,** and the property, or a word of the value, is named in the question:
  - every number of the value appears among the answer's numbers, written in digits or in words ("two", "six"), and
    units are not compared;
  - every other content word of the value is in the answer, under English inflection (-s, -es, -ies) or
    `_word_alike` in either order.

"speed: quick" for "just as long as it's quick" fails both, as before.

**Decision replay.** `checks/heard_named.py` adds the review's `s6b`, `s6_d5`, `d5_cases` and `d5_numeric` cases:
- every true need is kept;
- the invented ones are still dropped.

"color: black or navy" for the answer "Black." stays dropped and is reported, because the answer does not state the
or-list. The 116 recorded readings must still keep 83 of 83 true needs and drop 11 of 11 invented ones.

## 2. New packages (tier B: in v5 only if each passes its check by the cut line)

### V1. Bind each requirement to the store's vocabulary of its aisle

**The defect.** The review's principle-level finding: 81 of 548 recorded requirements are proven by no correct
listing. The reading names the property in the shopper's or the model's words ("fabric", "frame", "dietary",
"fastening"), and the store uses its own ("material", "frame type", "dietary needs", "closure"). E', D1, D2 and D3
cannot act on them.

**Change.** In strict mode, when no read record of the aisle has a key named exactly for the property,
`need_stated` asks `bound_key(aisle, property, value)`:
- **The candidates.** Keys of the aisle's read records whose value, in at least one record, strictly holds the
  required value.
  - A key named exactly for another requirement of the same item is excluded.
  - Twin keys (one key's words contained in the other's, as `material` and `clothing_material`) count as one.
- **The binding.**
  - A unique candidate that shares a content word with the property ("frame" in "frame type") is bound.
  - Otherwise, a unique candidate is bound.
  - None, or more than one, leaves the requirement unbound and unproven, as today.
- **How it is used.**
  - The binding is cached per aisle and requirement.
  - Strict proof then reads the bound key, under the same whole-word rule.
  - D3 searches with the bound key's store spelling of the value.
- **Not bound by code:** an explanation value ("one can or one bottle, not a multipack") or a date relation
  ("arrives before the 15th"). It stays unprovable and is not used by D1-D3.

**Decision replay.** New `checks/vocab_binding.py`:
- **The gain.** The strict-proof replay over the 548 recorded requirements: how many of the 81 become proven on a
  correct listing. This is reported as a count; there is no threshold.
- **The control: no new false basket proof.** Every listing in a replica order labelled `request_not_met`,
  `needs_not_found` or `not_the_best_option` is checked. None may become strictly proven for every requirement of
  its item through a binding, because D1 and D2 would then order it.
- **A synthetic case.** A "trim: blue" requirement on an aisle with both "colour" and "trim colour" holding blue
  stays unbound.

### V2. D2's order of authority, as the v4 plan stated it

**The defect.** The two judges with no rule between them, which the v3 review named. The code's loose ruling
(`ruled_out`, `swap_ruled`) can swap out a line that strict proof shows meets every requirement. Steps then run out.

**Change.**
- **The strict proof outranks the loose ruling.** `ruled_lines` does not return a line that strictly proves every
  requirement of its item (`line_proven`).
- **A settled line stays.** A line that strictly proves every requirement of its item is settled. `swap_ruled` does
  not swap it out unless new evidence arrives:
  - a sold-out note;
  - a changed price;
  - a requirement added or changed (`self.version`).
- **What stands.** A model objection the code cannot test still stands: the kind of product, stock, or the pick.

**Decision replay.** `checks/no_wrong_decline.py` adds run35's one-step case (`t-a9bf915ffc`). It was reported, not
judged, in v4. It is now judged at the step where the ruled swap started: the proven line is kept and ordered.

### V3. A general D1-D3 replay (evidence, no code)

**The defect.** D1-D3 were judged on rebuilt loss cases and controls only (the review's process finding).

**Change.** New `checks/d123_replay.py` covers every recorded checkout of the replica runs (runs 27-41). It loads
the listings the episode had read from the replica's catalogue, with the item's requirements as read. It asks:
- what D1 would have swapped;
- what D3 would have searched;
- what D2's basket would have been.

Each choice is compared with the replica's label for the resulting order.

**The bar.**
- No choice turns a checkout labelled correct into an order labelled otherwise.
- The number turned from wrong to correct is reported.

## 3. Gates

1. **Build gate:** size, `agent_main`, security, identity, explanatory text, cost and refusal rules, and team
   originality.
2. **Decision replays.** Every check in sections 1 and 2 for the packages built passes, the review's cases included.
3. **Existing checks.** All 26 pass unchanged, or each change is adjudicated in the build log.
4. **Paid smoke, no regression only.**
   - One R20 replica run (30 goals) and one four-goal basket run.
   - They are read against v1 to v4's range, runs 27-41.
5. **Freeze** as `agent_v5.py`, then Wesley's review of the v4-to-v5 change and its plan-item list.
6. **Before any upload,** the hotkey check (emerald/hot2) on the frozen bytes.

## 4. Schedule and the cut line (UTC, December 11)

| When | What |
|---|---|
| ~09:45 | The user confirms this plan |
| 09:45-12:45 | Tier A: F1-F5 with their checks |
| 12:45-14:00 | Tier B in order: V1, V2, V3 |
| **14:00, the cut line** | A tier B package whose check has not passed stays out of v5 and goes to the next race. Tier A is never cut: without it there is no v5. |
| 14:00-14:45 | Gates 1-3 and the paid smoke |
| ~14:45 | Freeze, then Wesley's review |
| ~17:15 | Small review fixes, if any, with their checks rerun; the hotkey check |
| ~18:00 | The user decides between v5 and v3, and uploads before 19:00 |

**If v5 is not frozen by 15:00, or the review finds a defect that cannot be fixed and checked by 17:30,** the user
decides whether to enter race 51 with v3. The work goes on for race 52.

## 5. Spend

- **The balance.** D-F2-1 ($6.50) has $0.4802 left.
- **What the smoke costs.** At v4's costs, one replica run (~$0.40) and one basket run (~$0.12) come to about $0.52.
- **The request.** Raise D-F2-1 by $0.50 to $7.00. That covers the smoke and one basket rerun. It needs the user's
  word.
- **If it is not raised,** only the replica run is made. The basket reading is then missing from gate 4, and the
  build log says so.

## 6. Not in this plan

- **Reducing an explanation value to the store's value by a model.** This covers "one can or one bottle" against
  "single". The code-only binding cannot do it, and a model binding would put a model's judgment into strict proof.
  It is left for the next plan, with its own control.
- **The proof side's plural rule** (`_singular` keeps "boxe" for "boxes"). It is seen while planning F5, but changing
  it changes every proof and needs its own replay. F5 uses the inflection rule in grounding only.
- **D6, D7 and the world-dependent items.** These are as in the direction document.
