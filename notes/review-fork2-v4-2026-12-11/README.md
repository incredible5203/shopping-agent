# Review of fork_2 v4 by the root-cause principle (December 11, 2026)

For: the user and Kevin. This is the same principle as the [v3 review](../review-fork2-v3-2026-12-11/README.md):
- a change counts when it removes a defect of our own code that holds in every world;
- tuning to a race's rates, dialect, phrasing or catalogue does not count.

**What was reviewed.**
- **The version.** [`forks/fork_2/agent_v4.py`](../../forks/fork_2/agent_v4.py) (build U4: D1-D5, D8), 783,460 bytes,
  SHA-256 `d95a7a0ce80b4e54…`. It was frozen in `6eec41efb`, with its plan and build log as committed there.
- **Who reviewed it.**
  - Wesley's fork session reviewed the principle, the evidence and the decision replays.
  - A separate agent of the same session, given only the code and the builder's notes, reviewed the v3-to-v4 code
    (section 5).
  - Each finding here was rerun by this session.
- **What was not done.** No fork_2 file was changed, and no paid call was made.

## 1. Summary

| | Finding |
|---|---|
| **Direction** | **Right.** Every package answers a weakness the v3 review measured, and each is stated as a wrong assumption of our code. |
| **Packages that remove an invariant defect** | <ul><li>D1 (the pick is the code's) and D3 (search before a silent line), apart from C5 and C6;</li><li>D5, for value-only answers and negations (v3's H dropped them), apart from C11;</li><li>D8, for `$ref`, `allOf` and nested objects, apart from C7.</li></ul> D4's check 1 is not one: see section 4. |
| **D2 tested for a turned decline: sound** | The safety net (order a proven basket instead of declining) was tested where it could turn a correct decline into a wrong order: the decline-correct tasks with listings from other aisles read, and with no shelf, as every recorded reading wrote it. v4 still declines (section 3). |
| **Largest remaining defect, new in weight** | **The code's authority speaks a vocabulary the reading does not use.** v4 makes strict proof decide D1, D2 and D3. On the readings fork_2 actually produced, 81 of 548 requirements (15%) cannot be proven on any listing the replica labels correct: the reading names the property differently from the store ("fabric" for material, "fastening" for closure, "dietary" for dietary needs), or writes an explanation as the value. These are the tasks that flip between runs. On them D1-D3 never act (section 2). |
| **Regressions and defects in the code (section 5)** | **D2, the safety net, breaks process and budget in four confirmed ways that v3 did not:** <ul><li>it orders after the shopper says "No, please don't order it" at the approval step;</li><li>it skips the approval message with two steps left;</li><li>it orders a held line above an "each" budget;</li><li>it checks out after a cart change the store refused, so a partial basket goes out.</li></ul> **Other confirmed defects:** <ul><li>D8 silently rewrites a tool call whose union is told apart by a `const` field ("remove" becomes "add");</li><li>D1 merges two items of the same shelf into one line;</li><li>D5 drops requirements the reader normalises ("L" to large, "six" to 6, "litres" to liter, units, plurals);</li><li>D4 drops a legitimate whole-order total.</li></ul> |
| **Other findings** | D2's "order of authority", in the plan, was not built. D4's check 1 is not invariant: it fits the replica's composed baskets, and it was this reviewer's own suggestion (section 4). |
| **Verdict** | **Not ready to submit as it stands.** The direction is right, and D1, D3 and D5's value-only grounding are real gains. But D2's net and D8's shaping now act on every episode's ending and every tool call. The confirmed regressions above can turn a correct episode into a process miss, a wrong order or a wrong tool action. v3 remains the safer candidate until they are fixed. |
| **Evidence** | D4 and D5 were judged on all recorded readings. D1-D3 were judged on rebuilt cases of the losses they target plus controls. That is case evidence, not a replay over all episodes (section 4). |

## 2. The code's authority and the reading's vocabulary (high)

**What v4 rests on.** D1 swaps to a cheaper line, D2 orders a basket and D3 swaps after a search, each only for a
listing that strictly proves every requirement in force (`need_holds(..., strict=True)`, from v3's E'). Strict means:
- a store key named for the requirement's property, never a related key;
- whole words, never prefixes.

**Measured: an exact replay** ([`scripts/strict_proof_replay.py`](scripts/strict_proof_replay.py),
[out](out/strict_proof_replay.out)).
- **The input.** Every requirement in the recorded readings of fork_2's replica runs, 548 in all.
- **The method.** For each, the listings the replica labels correct for that task were loaded into an episode of v4.
  v4's own `need_holds(ident, need, strict=True)` was asked whether any of them proves it.
- **The result.** **81 (15%) are proven by no correct listing.**

| Task | Requirement as read (times) | What the correct records say |
|---|---|---|
| `t-3254025544` | "pack type: one can or one bottle, not a multipack" (9), "pack type: one can or one bottle" (8) | pack type: single |
| `t-9bcd8e8a37` | "fabric: polyester" (17) | material / clothing_material: polyester |
| `t-275498f5da` | "frame: rimless" (16) | frame type: rimless |
| `t-6fd2a792df` | "dietary: sugar free" (8) | dietary needs: sugar free |
| `t-e622afe641` | "arrival: before the 15th" (6) | (delivery key named otherwise) |
| `t-fa3dff6e42` | "fastening: slip-on" (3), "closure: slip-on only, no laces, buckles or straps" (2) | closure: slip-on |
| `t-108fbf1075` | "dietary: halal" (5) | dietary needs: halal |

**Why it is a problem.**
- **v4's packages do nothing where they are needed.** For these requirements D1, D2 and D3 can never prove the
  correct listing, so they never act.
- **The overlap is the flaky set.** `t-3254025544`, `t-6fd2a792df`, `t-fa3dff6e42`, `t-e622afe641` and
  `t-b47de9595e` are the tasks that flip between runs (v3 review: 8/17, 8/16, 14/16, 16/17, 13/16).
- **D3 searches with the reading's words.** In run41 basket 6, "pack type: large serve pack" became the search
  "large serving jam", then "large serving": 0 rows. The store's value is "large serve". The basket ended without a
  purchase at step 124 of 128.

**The wrong assumption.** "A requirement as the model wrote it can be proven word for word against the store's
records."

**Why it is false in every world.** Every store has its own key and value vocabulary, and the reading uses the
shopper's and the model's words. Making strict proof the authority (right in itself: the v2 review's F2) exposes the
gap.

**Direction.**
- Bind each read requirement once to the store's vocabulary of its aisle:
  - the key whose observed values contain the required value;
  - the store's spelling of the value (a value set of the aisle's read records).
- Then prove strictly on that binding, and search with the store's value.
- An explanation in the value ("one can or one bottle, not a multipack") is reduced to the store value it describes,
  or kept as unprovable and not used for D1-D3.

This is general: it uses only the store's own records.

## 3. D2 tested where it could turn a correct decline into an order: sound

**The hypothesis.** D2 orders a proven basket before any decline, so a reading that misses the decisive requirement
could turn a correct decline into a wrong order.

**Why it was worth testing.** In two of the three decline-correct replica tasks, listings that state the read
requirement exactly, in stock and within budget, are labelled request not met:
- `t-19e695ad40`: "plastic bottles" listings in the Cola and Still Water aisles; the request wants multipacks and
  sharing bags;
- `t-43bc201724`: a jar in Multipacks & Sharing Bags; the request wants lollipops and hard candy.

In 17 of 17 recorded runs the reading held only the packaging requirement.

**The test** ([`scripts/decline_other_aisle.py`](scripts/decline_other_aisle.py), [out](out/decline_other_aisle.out)):
- `checks/decline_tasks.py`, with those other-aisle listings read as well;
- and for `t-19e695ad40` with no shelf on the item, as all 19 recorded readings wrote it.

**Result.** v4 declines in every case, as v3 does. The item's own kind (its name and shelf against the listing's name
and aisle) keeps other kinds out of the proven basket. No defect.

## 4. Other findings

**D5 drops true numeric requirements (medium).** [`scripts/d5_cases.py`](scripts/d5_cases.py) and the numeric
cases in [out/d5_numeric.out](out/d5_numeric.out):
- **Fixed from v3.** D5 now keeps value-only answers ("Cotton only, please.", 4 of 4) and negations ("Anything but
  black."), which v3 dropped.
- **Dropped:**
  - "At least 43 inches.", "Nothing under 43 inches." and "43 inches or bigger." for "screen size: at least 43 inch";
  - "No less than 30 litres." for "capacity: at least 30 l".
- **Kept:** "It must be 43 inch or more.", "30 L minimum." and "Under 2 kg, please.".
- **The cause.** Grounding compares the words of the reader's normalised value ("inch", "l", "at least") with the
  answer's words ("inches", "litres", "nothing under").
- **Why it is a problem.** A revealed numeric requirement is lost, so the order can break it. The fault lies in our
  comparison, not in any world.
- **Direction.** Ground a numeric need by its number and unit family (`_reach_bound`, the agent's unit table), not by
  its words.

**D2's order of authority was not built (medium).**
- **The plan.** It states: "A line the code has strictly proven is not swapped out again without new evidence"; "the
  code's strict proof of a requirement outranks a model objection on that requirement (E', extended to holds)".
- **The code.** `swap_ruled` and the hold paths are byte-identical to v3. The build log lists only `proven_basket`
  and `order_proven`.
- **Why it is a problem.** The cause the v3 review named, two judges with no rule alternating until the steps run
  out, is still there. The end-of-episode net needs steps to act. Its one-step case (run35) is "reported, not
  judged".

**D4's check 1 is not invariant, and this reviewer suggested it (medium; a correction).**
- **The v3 review's suggestion.** Its section 4 suggested reading "a total below any item's own limit, or a total
  equal to one item's limit" as per-item limits. v4 built it, and drops such a total by code when the re-reading
  keeps it (`brief_total_dropped`).
- **Why it is not a contradiction.** A request may cap the whole order below one item's own limit ("a jacket up to
  $200, a hat up to $50, altogether no more than $180"). The item limit is then redundant, not wrong.
  - The independent pass reproduced the drop: the $180 cap is lost (`s5_brief`).
- **What the evidence was.** Kevin's own analysis (build log v2, "F") traced the recorded misreading to the replica
  joining single-task requests into one basket. The check therefore fits a replica artefact, and the code drop turns
  it into a rule.
- **Direction.** Keep the arithmetic as a conflict that prompts one re-reading with the sentence quoted. Never drop
  a total by code.

**D4's third check is lexical (low).**
- **What it does.** It only looks at sentences with "must / has to / have to / got to / needs to be", and passes them
  on one shared word.
- **What it misses.** Requirements stated without those words: "It's multipacks and sharing bags I want", "I'd like
  a jam … in the large serve pack type".
- **What stands.** Check 1, the budget arithmetic, is the general part and stands.

**The evidence for D1-D3 is case-based (process).**
- **The cases.** `pick_code`, `no_wrong_decline` and `silent_search` rebuild the recorded losses they target, plus
  controls.
- **A general replay.** The principle's judge is a replay over all recorded episodes: in every recorded checkout,
  what would D1 have done, and was its choice labelled correct? D4 and D5 have such replays (252 readings; 83 and 11
  needs). D1-D3 do not yet.

## 5. Code review of the v3-to-v4 change

**How it was done.** An independent pass read the v3-to-v4 diff and wrote a reproduction for each claim. This
session reran every script on v3 and on v4 ([`scripts/code/`](scripts/code/), [out/code_review.out](out/code_review.out);
run as `python3 -I SCRIPT AGENT_PATH`). All eleven findings reproduce. "Regression" means v3 behaved correctly on the
same input.

**The D2 net: `order_proven` (agent_v4.py 12860-12907).**

| # | Severity | Finding | Reproduction (v3 → v4) |
|---|---|---|---|
| C1 | High, regression | **The shopper's "no" at the approval step is ignored.** `order_proven` calls `self.gate('order')` and throws away its `(go, said)` result, then checks out. | `s3_gate`: the approval duty is due and the shopper answers "No, please don't order it. I've changed my mind." v3 holds (`forced_buy_held`) and does not buy. v4 buys. |
| C2 | High, regression | **The approval message is skipped with two steps left.** The gate runs only when `left() >= gate_steps + 1`. One message plus checkout fits in two. | `s3b_gate_off`: v3 sends cart, "Shall I go ahead?", checkout. v4 sends cart, checkout. |
| C3 | High, regression | **A held line above an "each" budget is ordered.** Lines already in the cart are checked for proof only. The budget check is skipped when the scope is "each". | `s2c`, `s2e`: a hoodie at 5500 against an "each" budget of 4000. v3 declines; v4 buys it (with the second item, and alone). |
| C4 | High | **A refused cart change still leads to checkout.** Cart replies are not checked before the buy. | `s10b`: adding the cardigan is refused (out of stock). v4 checks out the hoodie alone, a partial basket, although another proven cardigan was read. |

**Why C1-C4 matter.**
- **They break the rules D2 was meant to serve.** C1 and C2 are process misses, the race's first failure class: the
  approval duty, and the shopper's own refusal. C3 and C4 are wrong orders: over budget, and partial.
- **They are reached by the path D2 adds.** D2 runs before every ending without a purchase, so it reaches every
  episode that would otherwise decline.

**D1 and D3: `pick_swap`, `silent_hold`, `swap_line`.**

| # | Severity | Finding | Reproduction |
|---|---|---|---|
| C5 | Medium | **Two items on one shelf collapse into one line.** `item_number(line)` returns the first item that owns the shelf. A cheaper listing of item 1 then replaces item 2's line too. | `s1_shared_shelf`: a blue and a red cardigan (pick cheapest). Two swaps leave `{p-c: 1}`, and the red cardigan is gone. |
| C6 | Medium | **`swap_line` reports success when the store refused the add.** The old line is dropped first, and any reply that is not `None` counts as success. | `s10_addfail`: the trace says `pick_swap moved: True`, and the cart has no line for the item. |

**D8: `_resolved`, `_branch`, `_shape`.**

| # | Severity | Finding | Reproduction (v3 → v4) |
|---|---|---|---|
| C7 | High where such tools occur; regression | **A union told apart by a `const` field is rewritten.** `_branch` takes the first object branch the value fits, and `_shape` then overwrites the `const` field. Every model call is shaped. | `s8_disc`: `oneOf` of `{op: const "add"}` and `{op: const "remove"}`, nested and top-level. `{"op": "remove"}` becomes `{"op": "add"}` with no fault. v3 passed it unchanged. A union told apart by `enum` gets a false fault that blocks the call. |
| C8 | Low, not a regression | **`allOf` merging drops `enum`, `const`, `default`, `items` and `minimum`.** | `s7_d8`: an enum under `allOf` resolves to a bare string, so an invalid value is not flagged. |

**D4: `checked_brief`, `brief_conflicts`.**

| # | Severity | Finding | Reproduction |
|---|---|---|---|
| C9 | Medium | **A legitimate whole-order total is dropped by code** (section 4). | `s5_brief`: "altogether no more than $180" with an item limit of $200 gives `budget None`, scope "each". |
| C10 | Low (cost); a worse reading is plausible | **False conflicts trigger the re-reading.** A re-reading with fewer conflicts is adopted even when it is wrong. | `s5_brief`: "$10 each" (read as 20 for two units), a reference price "I saw one for $35", "50 cents" in a specification, and "It has to arrive before the weekend" are all flagged. For "$10 each", a re-reading that puts 10 in the item budget has zero conflicts and would be adopted, which halves the limit. |

**D5: `grounded_needs`.**

| # | Severity | Finding | Reproduction (v3 → v4) |
|---|---|---|---|
| C11 | Medium, partly regression | **Requirements the reader normalises are dropped.** HEAR tells the reader to write the store's spelling, and D5 then asks for the answer's own words. The two rules contradict each other. | `s6b`: v3 keeps all 7; v4 drops "extra large" as XL, "12 inches" as 12 inch, "two litres" as 2 liter, "six" as 6 and "batteries" as battery. `s6_d5`: "Size L" as large and "boxes" as box are dropped too. This review's numeric cases agree (section 4). |

**What the pass checked and found sound.**
- The builder's checks pass.
- The six `decline_verify` cases, run through `order_proven` directly, are correct.
- D2's whole-order budget check is correct.
- `pick_swaps` prevents swap-back loops.
- D3 runs once per item and requirement and respects its step room.
- `$ref` recursion is bounded, `null` branches are chosen correctly, and flat schemas show no regression.

## 6. Checks this review reran

- **Gate** (`build_fork.py --line fork_2`): `ok`, 783,460 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.823, prompt 0.919, 982 identical functions.
- **Team originality** (`team_check.py`): at most 0.0123, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's offline checks on v4.** All 26 that run with the agent or the catalogue pass:
  - `budgets` 7/7, `caps` 5/5, `ceiling` 7/7, `evidence` 13/13, `finish` 13/13, `finish_rule` 6/6;
  - `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5, `refusals` 5/5;
  - `process_steps` 8/8, `twin_keys` 4/4, `overrule_strict` 20/20, `nested_schemas` 7/7, `pick_code` 9/9;
  - `no_wrong_decline` 3/3, `check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9, `late_buy` 4/4;
  - `reading` 9/9, `decline_tasks` 3/3, `near_hold_cases` 8/8, `silent_search` 2/2.
