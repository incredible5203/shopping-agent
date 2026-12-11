# Review of fork_2 v5 by the root-cause principle (December 11, 2026)

For: the user and Kevin. This is the same principle as the [v3](../review-fork2-v3-2026-12-11/README.md) and
[v4](../review-fork2-v4-2026-12-11/README.md) reviews:
- a change counts when it removes a defect of our own code that holds in every world;
- tuning to a race's rates, dialect, phrasing or catalogue does not count.

**What was reviewed.**
- **The version.** [`forks/fork_2/agent_v5.py`](../../forks/fork_2/agent_v5.py) (build U5: F1-F5, V1-V3), 795,366
  bytes, SHA-256 `b5fd377ce3738ced…`. It was frozen in `2edd64a89`, with its plan and build log as committed at
  `20e21fd4b`.
- **Who reviewed it.**
  - Wesley's fork session reviewed the principle, the evidence and the reruns of the v4 review's cases.
  - A separate agent of the same session, given only the code and the builder's notes, reviewed the v4-to-v5 code
    (section 6).
  - Each finding here was rerun by this session.
- **What was not done.** No fork_2 file was changed, and no paid call was made.

## 1. Summary

| | Finding |
|---|---|
| **The v4 review's findings** | **All removed at their cause.** C1-C11, the numeric units and the value-only answers now behave correctly. D2 still declines on the decline-correct tasks (section 2). |
| **V2 and V3** | **Root-cause work.** V2 is the order of authority the v3 review asked for. V3 is the general decision replay the v4 review asked for: 0 correct checkouts turned wrong, 5 wrong turned correct. |
| **V1, the store-vocabulary binding** | **It creates false strict proofs** (section 6, B1). The binding is decided by the value alone ("a unique key of the aisle whose values hold the required value"): <ul><li>on real Jam & Marmalade records, "halal: yes", "vegan: yes" and "sugar free: yes" bind to `organic`;</li><li>a part requirement ("lens color", "lid", "lining", "trim") binds to the whole item's key.</li></ul> D1, D2 and V2 then act on these false proofs: <ul><li>D1 swaps the correct halal jam for one that is not halal;</li><li>D2 orders it;</li><li>V2 overrules the loose ruling that had correctly ruled it out.</li></ul> v4 did none of this. **In the recorded readings:** "lens color: clear or multicolor" (28 readings, on the decline-correct glasses task) binds to the frame's colour. A wrong listing is then proven, and only the co-read lens-power requirement keeps the order from going out. |
| **Other defects in the changed code** | **F5** keeps an invented need when the answer names the property while declining it ("Colour isn't important to me." keeps "colour: black"); v4 dropped these. **F4** pairs a re-reading's item budgets by position, so a correct re-reading listed in another order swaps two items' limits. **F1's "no checkout on no"** does not hold end to end: after "no" or "wait, not yet", the episode's final `finish` still buys. That is old behaviour in `finish`, but the plan states it as fixed. **F1's stock check** does not catch two reply shapes of a stock-out, and D2 still skips the choose-stage step (both as in v4). |
| **What is still open by the principle** | The builder found two world-independent defects: the shopper's answers arrive inside tool results, and D3 searches by value words. Our line draws more confused replies than the field in the same race. Explanation values stay unprovable (section 4). |
| **Verdict** | **Not ready to submit as it stands** (section 7). Removing V1 restores v4's proof behaviour, and with the review fixes that is a clean build. F5's rule (a) and F4's pairing are small fixes. |

## 2. The v4 review's findings: all removed at their cause

Every reproduction of the v4 review was rerun on v5 ([out/v4_cases_on_v5.out](out/v4_cases_on_v5.out)):

| v4 finding | v4 | v5 |
|---|---|---|
| C1 a "no" at the approval step | ordered | holds; no purchase |
| C2 approval with two steps left | skipped | cart, approval message, checkout |
| C3 a held line above an "each" budget | ordered | not ordered (declined) |
| C4 a refused add | partial basket checked out | the basket is rebuilt with the other proven cardigan and ordered complete |
| C5 two items on one shelf | merged into one line | each keeps its own line |
| C6 a refused add reported as a swap | `moved: True`, line lost | `moved: False`, cart unchanged |
| C7 a `const` union | "remove" rewritten to "add" | unchanged, no fault; an `enum` union has no false fault |
| C8 `allOf` drops `enum` | enum lost | enum kept, an invalid value flagged |
| C9 a legitimate total below an item limit | dropped by code | kept (180) |
| C10 false conflicts | five false conflicts | none |
| C11 normalised values dropped | 5 of 7 dropped | all kept. "Black." for "color: black or navy" stays dropped, as reported. |
| Numeric units (`d5_numeric`) | 4 of 9 dropped | 9 of 9 kept |
| Value-only and negated answers (`d5_cases`) | kept | kept; the invented filler is still dropped |
| D2 against decline-correct tasks (`decline_other_aisle`) | declines | declines (6 of 6) |

**A correction to the v4 review.** C11's cause was stated as "HEAR tells the reader to write the store's spelling".
That is wrong. HEAR says "Copy the value word for word as the answer says it" (agent_v4.py line 97). Kevin's plan
corrects it (F5, "A correction to the review"). The defect was D5's plain word equality, as his plan says.

## 3. The new packages, judged by the principle

| Package | What it removes | Root cause or environment? | Evidence rerun here |
|---|---|---|---|
| **V1** store-vocabulary binding | The v4 review's principle-level finding: strict proof could not read a requirement named in the shopper's words ("frame", "dietary", "fastening") | **Root cause.** It binds by the store's own records: the unique key of the aisle whose values hold the required value. Ambiguity leaves the requirement unbound, so it fails closed. Its two word lists are store-schema conventions, not world tuning: the facet words (type, style, kind …) and the part-qualified keys that stop a binding ("strap color"). | `checks/vocab_binding.py` over whole aisles: 6 readings newly proven (dietary 3, frame 2, fastening 1), 12 stay unproven, and 0 `request_not_met` listings newly proven. Synthetic cases 5 of 5 (v4: 3 of 5). The v4 review's replay, run on correct listings only, falls from 81 to 31 unprovable requirements of 579. That replay overstates the binding, because whole aisles bind fewer requirements; the whole-aisle check above is the right measure. |
| **V2** order of authority | The two judges without a rule (v3 review, 3b) | **Root cause.** A line that strictly proves every requirement is not ruled out by the loose ruling. A model re-cart of a line the code swapped out is held while the replacement still proves everything. | `checks/no_wrong_decline.py` 5 of 5 (v4: 4 of 5): run35's `t-a9bf915ffc` at its decision point is held and the proven line ordered |
| **V3** general D1-D3 replay | The v4 review's process finding: case-only evidence | **The principle's judge.** | `checks/d123_replay.py` over 228 recorded replica checkouts: 5 turned into correct orders, 0 correct orders turned into anything else. v4 and v5 give the same counts, so V1 and V2 recover no further recorded checkout. |

## 4. What still loses tasks, by the principle

**Found by the builder, both world-independent; recorded for the next plan, not fixed in v5:**
- **The shopper's answers reach the loop model inside tool results.**
  - In run42 the loop model called a revealed "pack type: single" "from the store's tool output, not from you" and
    ignored it.
  - The code held the requirement, but the line choice is still the loop model's.
  - Wherever the code does not take the decision (D1-D3 act only at checkout holds), a careful model discounting
    tool text loses what the shopper said. That is a property of our message design, not of a world.
- **D3 searches by the value's words.**
  - In run42 "single sugar free" and "single" returned no rows, because the replica's search reads names, aisles and
    brands, not attribute values.
  - The v3 review's direction ("search the item with the required value") assumed a store indexes values. That is a
    store property, so the direction was too narrow.
  - The invariant way to find a proving record is to page through the item's own kind and read the records. That
    works whatever the search indexes.

**Our line draws more confused replies than the field in the same race (open).**
- **The measurement.** Kevin's D7 analysis: 18% against the field's 14% in race 50. Raw labels do not explain it
  (3 of 281 messages).
- **Why it is ours.** The field faces the same shoppers. A gap to the field in the same world is a property of our
  messages, not of the world. Every confused reply costs one of three messages, and with it a held-back property's
  chance.
- **What is known.** The cause is open.
- **Next step.** A within-race comparison of our messages against the field's on the same tasks, by form: length,
  statements instead of questions, two items in one message, an item name with "or". Leave the race-specific rates
  aside.

**The held-back property ranked below the first question (D6): Kevin's "no package" stands by the principle.**
- **The evidence.** In the practice world's tasks with known points, the point's hint sentence and the decoys' are
  equally oblique. The point's rank is 1st in 6 of 32 point-runs.
- **Why there is no package.** Asking more of the ranks per message is the width trade-off, which depends on a
  world's pacing replies. No code assumption is shown false.

**Explanation values stay unprovable.** "one can or one bottle, not a multipack" against "single" (`t-3254025544`,
19 readings). They are left to the next plan with a control (plan, section 6), which is right: a model binding would
put a model's judgment into strict proof.

## 5. Checks this review reran

- **Gate** (`build_fork.py --line fork_2`): `ok`, 795,366 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.808.
- **Team originality:** at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks on v5.** All pass:
  - the 26 earlier checks;
  - `review_v4_cases` 65 of 65 (v4: 26 of 55);
  - `vocab_binding` passed;
  - `d123_replay` passed;
  - `no_wrong_decline` 5 of 5.

## 6. Code review of the v4-to-v5 change

**How it was done.** An independent pass read the v4-to-v5 diff and wrote a reproduction for each claim. This session
reran every script on v4 and v5 ([`scripts/code/`](scripts/code/), [out/code_review.out](out/code_review.out); run as
`python3 -I SCRIPT AGENT_PATH [RUN_DIRS]`). "Regression" means v4 behaved correctly on the same input.

| # | Severity | Finding | Where (agent_v5.py) | Reproduction (v4 → v5) |
|---|---|---|---|---|
| B1 | **High, regression** | **V1 binds a requirement to an unrelated key, so strict proof proves the wrong listing.** The binding rule (a unique aisle key whose values hold the required value) has no property evidence. A yes/no value is held by any yes/no key. A part requirement is held by the whole item's key. | `bound_key` 11379-11411 | `v1_bind`, on real Jam & Marmalade records: "halal: yes", "vegan: yes", "sugar free: yes" and "no added sugar: yes" bind to `organic`. `p-021a15295754` (no halal in its `dietary_needs`) is proven, and D2's basket is `{p-021…}` (v4: none). "lid: stainless steel" binds to `material`, "lining: fleece" to `material`, "trim: black" to `color`, "lens color: brown" to `color`. `v1_d1`: D1 swaps the correct halal jam `p-19e2a107e709` (157) for `p-021…` (143); v4 keeps it. `v1_lens2`: the recorded reading "lens color" on `t-fc0b16b797` proves `p-471b7a6b143c` (frame colour "clear", labelled request not met). |
| B2 | **High, follows B1** | **V2 then overrules the loose ruling that was right.** `ruled_lines` drops a ruling for a line that is strictly proven. With B1's false proof, the correct "halal: yes, no attribute or text names it" ruling is removed (`ruling_overruled`). | `ruled_lines` 12662 | `v12_overrule`: v4 keeps the ruling; v5 overrules it |
| B3 | Medium, regression | **F5 rule (a) keeps an invented need when the answer names the property while declining it.** | `_need_grounded` (rule a) | `f5_cases`: "No preference on season.", "Colour isn't important to me.", "I'm not fussy about the material.", "Size does not matter", "Any size is fine." all keep the reader's invented value in v5; v4 drops all five. Not regressions but still lost: number words above twelve ("Forty-three", "Twenty-four", "Fifteen"), "half a litre", "a pair", grey/gray, "Yes." to "Should it be sugar free?". |
| B4 | Medium | **F4 pairs a re-reading's item budgets by position.** | `budget_fields`, `zip(mine, theirs)` | `f4_order` on run30's recorded 2800 basket: a correct re-reading listing cola before sneakers is adopted with sneakers 126 and cola 2800. The correct re-reading in the original order is adopted, and the one that loses the 2800 is rejected (`f4_reread`). |
| B5 | Medium, not a regression | **A "no" or "wait" at approval still ends in a purchase.** The episode's last `finish` buys when the gate said no and `again` is false. `gate_no` also blocks a new ask for the same cart, so after "wait, not yet" the final buy has no approval at all. | `finish` 12870-12878, `gate_no` | `f1_no_then_buy`: v4 and v5 both buy after one "no". `f1_gate_no`: v5 holds the model's checkouts with the stale reply, then `finish` buys with no new ask. F1's "On 'no', there is no checkout" holds on the D2 path (the v4 review's `s3_gate`) but not end to end. |
| B6 | Medium, not a regression | **Two stock-out reply shapes pass the post-cart check.** Cart replies are noted but not absorbed. | `cart_basket`, `swap_line`, `held` | `f1_stock`, `f1_stock2`: v4 and v5 order with the out-of-stock line, or a partial basket, when the stock-out comes as a market event or as `success: false` without a fail key. The build log's "a pick sold out after carting stops the checkout" holds only for the fail-key shape. |
| B7 | Low, not a regression | **D2 skips the choose-stage step** ("show the options and let them pick before anything goes in the cart"). | `cart_basket` | `f1_choose`: 0 messages on the D2 path; `finish`'s own fill sends one |
| B8 | Low | **F3 edge cases.** A `const: true` given as the string "true" with no type is now a fault, which blocks a code checkout whose fixed `buy_args` carry it. An `allOf` of number and integer keeps number. An empty enum intersection faults every value. | `_shape`, `_merged` | `f3_cases` |

**Why B1 matters beyond its cases.**
- **The wrong criterion.** V1's binding is decided by the value, but a value is evidence of a property only when it is
  specific. "yes", a colour or a material appears under many keys. A binding needs evidence that the key is about the
  requirement's property, or the requirement's part.
- **Why the control missed it.** It checked the recorded readings over the labelled listings. Those readings contain
  no yes/no requirement and only one kind of part requirement, so the control could not see the failure.
- **What a general rule needs.** A rule meant to hold in every store must be tested against the store's vocabulary
  as a whole (every key and value of the aisles), not only against the requirements a few runs happened to read.

**Checked by the pass and found sound.**
- `review_v4_cases` 65 of 65.
- C2-C4's room, budget and refusal rebuild.
- `line_items` on three-item shared shelves, failing closed on ties.
- F3's `_branch` choosing by a `const` or single-`enum` discriminator.
- F4's legitimate $180 total survives.
- V1's numeric, negated and comparative exclusions.
- No new exceptions on the paths exercised.

## 7. Verdict

**Not ready to submit as it stands.**
- **What v5 does right.** It removes every defect the v4 review found, at its cause, and adds the two pieces of method
  the principle asks for: the order of authority (V2) and the general replay (V3).
- **What stops it.**
  - **V1's binding gives strict proof a false basis.** D1, D2 and V2 act on strict proof with the most authority in
    the agent, so a false proof turns into a wrong swap, a wrong order, or a correct ruling overruled. That is worse
    than v4, which had no proof there and did nothing.
  - **F5's rule (a)** brings back invented needs that v4 dropped.
  - **F4** can swap two items' limits.

**The smallest sound build.**
- V1 is removed, or its binding requires property evidence: the key's words name the requirement's property or a
  facet of it. With that:
  - yes/no and generic values are never bound by value alone;
  - a part requirement never binds to a whole-item key.
- F5's rule (a) also requires the answer to state the value.
- F4 pairs item budgets by item name.
- The judge for each fix:
  - the scripts here as checks;
  - `d123_replay` unchanged;
  - V1, if kept, rerun over every key and value of the replica's aisles, not only the recorded readings.

**Also open, not blocking a decision between v3 and a fixed v5:**
- B5 to B7, which v3 and v4 share;
- the builder's two findings: shopper answers inside tool results, and D3's value-word search;
- the confused-reply gap to the field.
