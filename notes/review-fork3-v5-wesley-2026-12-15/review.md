# fork_3 v5: review (Wesley, December 15, 2026)

**Reviewed:** [`forks/fork_3/agent_v5.py`](../../forks/fork_3/agent_v5.py), 890,562 bytes, sha256
`e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5`, frozen in `9af80b18f`. `agent.py` and
`dist/agent.py` are byte-identical to it. It is compared with v4: `agent_v4.py`, `cc58443e…`.

**Status when reviewed.** v5 was submitted by the user at 11:46:32 UTC as `me` version 2 (`06b21289-…`) on
ridge/hot1. It is `ELIGIBLE` (0.85) and among race 55's qualifiers. The hotkey's next submission is allowed from about
05:46 UTC on December 16, after race 55's qualifying closes (19:00 UTC today). **Nothing in this review can change
race 55's entry.** Its findings are for race 55's readout and the next version.

**Read with:**
- the [v5 plan](../../forks/fork_3/update-plan-agent-v5-2026-12-15.md);
- the [build log](../../forks/fork_3/build-log-agent-v5.md);
- the [assessment of the v4 reviews](../fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v4-reviews.md);
- the [R4 replay](../../forks/fork_3/analysis/v5-prep/README.md);
- the [race-55 registration for v5](../../forks/fork_3/analysis/race55/preregistration-race55-v5.md);
- the [ledger](../submissions/fork3-v5-ridge-hot1-2026-12-15/README.md).

**Labels:**
- **verified**: measured here; the output is linked.
- **supported**: by reading or in direction, not measured.
- **not verified**: open.

**How it was checked.** Nothing was paid and no model was called. The fork's code ran offline in one of three ways:
- through its own fixtures (`guard_fixtures_v3.py` `load`, `guard_fixtures_v4.py` `basket` and `Router`: a scripted
  proxy);
- copied from the frozen bytes by syntax tree, on race-body stand-ins;
- read.

A context-free cold read checked every claim before hand-over; what it changed is listed at the end. Findings carry
ids (V1-V6) for the assessment under AGENTS.md, "Review assessment".

## In brief

1. **v5 is what its build log says.**
   - Against v4: 12 units changed, 1 added (`_cart_sig`), 8 removed; 6 module-level constants removed.
   - The removed interview code was unreachable:
     - `V18_GROUP_ASK` was a literal `False`;
     - `KM_PAIR_FIRST` and `KM_STORY_HINTS_ON` were `not KM_KEY_LISTS`, with `KM_KEY_LISTS = True`;
     - nothing reassigns them, and no removed name is left.
   - Verified (section 1).
2. **The judges reproduce:** 107 of 153, against v4's 108. Level. Verified (section 2).
3. **B′ fixes W1 and W2 on my checks.** Verified (section 3).
   - False accepts: 162 → 0.
   - Accepts of listings without the excluded thing: 2,557 → 2,545. The 12 lost are 9 "Not specified" placeholders
     (intended) and one listing's "bag closure: none" under each of three closure wordings (a right accept lost, as
     in v3).
   - Qualifying fills unchanged: 11 correct, 3 not.
4. **V1, a new defect of A2′: v5 refuses a cart write the store took when one call writes several lines and a later
   line's count is below the first's.** Verified (section 4.1).
   - **Mechanism.** The receipt check takes the first count it finds in the arguments as the count every written line
     must reach.
   - **In races 50-54:** 1,542 of 40,814 recorded additions are refused this way, all several-line writes. The shape
     itself (several lines, larger count first) was in 28, 37, 20, 15 and 9 of 90 tasks. Whether v5 refuses depends on
     the store's answer. Of the nine world tools with the shape:
     - five answer with the lines' counts, and v5 refuses;
     - three answer with a flag, and v5 takes;
     - one lists the price before the count, and v5 takes, by V4's misreading.
   - **On v5's own code:** the same correct cart is taken in one line order and refused in the other.
     - After a refused model write, v5 keeps the cart as it was before the write.
     - It turns the model's first checkout away ("by Cairn's record the cart is empty").
     - When the task's larger-count item comes first, its wrap-up refuses its own rewrite and **declines a cart the
       store holds correctly**.
     - v4 orders in every case.
   - **Why the build did not see it.**
     - The plan registered a race check of A2′, and it was not run.
     - The replica has no such cart tool.
     - The one-count rule is new in v5: v4's check compared no counts.
5. **V2: two of W3's four refusals are still taken at once**, because the write names no known listing. A third would
   be taken after the cart read, but harmlessly. Verified (section 4.2).
6. **V4, A2′ reads counts wrongly.** Verified (section 4.3).
   - **Price as count.** It takes the first count-like key of a line, and in race 52's several-line world that is the
     unit price. That masks V1 there: with the count read, 541 more store-taken writes would be refused. It also
     reduces the addition check to "the line is present".
   - **Removals of some units.** Removing units without emptying the line is read as refused: 32 removals in a race-53
     world, all taken by the store. v5 keeps the old count.
7. **A1′ is sound in its main path, with three gaps.** Supported (section 5).
   - The hold lapses as soon as the cart's signature changes.
   - The signature can be stale under V1.
   - **Any step in the gate followed by "no call" clears the hold**, a store action included, not only an affirmative
     answer.
   - No judge exercised it (0 gate prompts).
8. **V3, my W4 corrected twice: R4 is not decided, and it is smaller than W4 said.** Verified (section 6).
   - In the recorded runs, thinking is a median 32-38% of a long-task loop turn's cost.
   - Turning it off would save a median $0.0018-0.0020 per long episode, a mean of $0.0031-0.0041 and up to $0.017.
     Against the $0.0489 ceiling that is a median of about 4%.
   - The replay compared thinking off with effort low, without the prompt cache (8%). Its 90% agreement bar had no
     control.
   - Whether R4 recovers declines is not measured.
9. **JC2 keeps C out by its rule** (+3.20 heard against 4). Passes lean to C (z +0.64), so a test with more seeds is
   reasonable for the next version (section 7).
10. **For race 55's readout** (V5) and **the next version** (V6): sections 8 and 9.

## 1. Identity (verified)

([`out/unit_diff_v4_v5.out`](out/unit_diff_v4_v5.out), the v4 review's `unit_diff.py`)

| Change | Units |
|---|---|
| B′ | `_shuns_ok`, `_v16_fit` |
| A1′ | `_cart_sig` (new), `Cairn.gate`, `Cairn.act` |
| A2′ | `Cairn.cart_took`, `Cairn.run_calls`, `Cairn.fix_counts`, `_v21_fix_counts`, `Cairn.cheaper_set` |
| Removed | `KmAsk.ask_group`, `groups_for`, `merge_story_hints`, `pair_partner`, `pairs_on`, `settle_pair`, `story_hints`, `_v18_groups`; call sites in `KmAsk.interview`, `next_ask`, `settle`; constants `V18_GROUP_ASK`, `V18_GROUP_MOST`, `KM_PAIR_FIRST`, `KM_STORY_HINTS_ON`, `KM_STORY_TOKENS`, `KM_STORY_HINTS` |

**The removed code was unreachable** (v4 lines 316, 11834-11843):
- `V18_GROUP_ASK = False`;
- `KM_PAIR_FIRST = not KM_KEY_LISTS` and `KM_STORY_HINTS_ON = not KM_KEY_LISTS`, with `KM_KEY_LISTS = True`.

No statement reassigns them, and no environment variable is read. None of the eight removed names appears in v5.
This matches the build log's replay: v5 is identical to v4 on v4's 153 recorded episodes.

## 2. The judges, reproduced (verified)

([`out/replica_arms_s0_v5.out`](out/replica_arms_s0_v5.out), the v3 analysis's `replica_arms.py`)

| Arm | One-item passed of 120 (judged) | Baskets complete (K2 / K3 / K4 / K5) | Goals correct of 129 | Total of 153 |
|---|---|---|---|---|
| XING v2 | 95 (117) | 15 (7 / 5 / 1 / 2) | 78 | 110 |
| v0 | 97 (117) | 13 (7 / 5 / 1 / 0) | 74 | 110 |
| v3 | 92 (114) | 15 (8 / 6 / 0 / 1) | 74 | 107 |
| v4 | 94 (111) | 14 (6 / 4 / 2 / 2) | 76 | 108 |
| **v5** | **91 (111)** | **16 (7 / 5 / 3 / 1)** | **80** | **107** |

- The builder's result stands: 107 against the bar of 103.
- v5 declined no basket. Only v3 declined one (K4, holding 3 lines).

## 3. B′ on the v4 review's checks (verified)

The v4 review's scripts were re-run with v5 in v4's place and v4 in v3's: in these outputs the column "v3" is v4 and
"v4" is v5.

**On the catalogue** ([`out/exclusion_wordings_v5.out`](out/exclusion_wordings_v5.out)):

| The readings' 11 exclusion wordings | v4 accepts | v5 accepts |
|---|---|---|
| listings with the excluded thing (755) | 162 | **0** |
| listings without it (2,557) | 2,557 | 2,545 |

**On the qualifying labels** ([`out/exclusion_on_labels_v5.out`](out/exclusion_on_labels_v5.out)): v5 fills as v4.
That is 11 of the 16 correct listings and 3 of the 20 not correct.

**What B′ no longer accepts** ([`scripts/exclusion_lost.py`](scripts/exclusion_lost.py),
[`out/exclusion_lost.out`](out/exclusion_lost.out)): 174 listing-wording pairs.
- 162 are v4's false accepts ("multipack", "2 pin", "buckle", "lace-up", "adjustable strap").
- 9 are "Not specified" placeholders (7 for "not leather", 2 for "not black"). Refusing unknown values is B′'s
  intent.
- 3 are one listing, "bag closure: none", under "no buckles", "no laces" and "no straps". "None" meets those, so
  these are right accepts lost. B′ reads "none" as a placeholder. v3 did not accept them either.

## 4. A2′, the receipt check

**What it does** (`Cairn.cart_took`, lines 8788-8829; now also on the model's own writes in `run_calls`, line 11462,
where a write is noted only if the check takes it):
- **the count it wants**, `want`, is the first positive whole number among the arguments' values, a list's line
  objects included (lines 8790-8795);
- **it reads the answer's lines**: a known id together with the first count-like key of the same object (line 8804:
  `qty|quant|count|unit|piece|number|amount`, minus `price|cost|stock|left|avail`);
- **when lines exist**, every written listing must hold at least `want`. For a removal, the line must be gone (line
  8820);
- **with no lines**, a true flag or an echo of every written listing counts as taken; otherwise it reads the cart once;
- **a write that names no known listing is taken at once** (line 8817).

### 4.1 V1: several-line writes with a smaller count after the first are refused (verified)

**On race writes.** These are the writes of races 50-54, the same 40,814 additions as the v4 review's W3
([`scripts/receipt_on_races.py`](scripts/receipt_on_races.py), [`out/receipt_on_races.out`](out/receipt_on_races.out);
the breakdown in [`scripts/receipt_breakdown.py`](scripts/receipt_breakdown.py),
[`out/receipt_breakdown.out`](out/receipt_breakdown.out)).
- The check runs on a stand-in that holds the ids seen before the write, and a cart view that returns the episode's
  next recorded cart answer.
- Removals told by a word are given an enum schema, so that the missing schemas do not count against v5.

| Additions | Store took them (positive evidence) | No evidence (refusals) |
|---|---|---|
| v5 takes | 39,263 | 4 |
| v5 refuses | **1,542** | 5 |

- **All 1,542 are calls that write several lines, the larger count first**, in five world tools:
  - `stashToCart` (349);
  - `HoldSelection` (338);
  - `set_selection` (307);
  - `setToCart` (293);
  - `SetToCart` (255).
- In each, the store's answer lists exactly the lines written. Example: `fullRows` lines 3 and 1, answered by
  `basket_lines` with `amount_total` 3 and 1. `want` is 3, so the second line "fails".
- The breakdown's cause labels read the key of `want`. "lineNumber", "NumberNeeded", "volume" and "LineNumber" are
  those stores' quantity fields, so each label is this one defect.

**How often races offered the shape, and how often v5 refuses it:**

| Race | Tasks with several-line writes, larger count first ([incidence](out/whole_cart_incidence.out)) | Tasks where v5 refuses such a store-taken write ([breakdown](out/receipt_breakdown.out)) | Runs (any version) with one |
|---|---|---|---|
| 50 | 28 | 28 | 387 |
| 51 | 37 | 22 | 482 |
| 52 | 20 | 0 | 0 |
| 53 | 15 | 15 | 191 |
| 54 | 9 | 0 | 0 |

**The answer's form decides.** These are the nine world tools that wrote several lines with the larger count first
([`scripts/answer_forms.py`](scripts/answer_forms.py), [`out/answer_forms.out`](out/answer_forms.out)).

| Race | World tool | Answer form | Writes | v5 takes | v5 takes, with the count read |
|---|---|---|---|---|---|
| 50 | `stashToCart` | lines, count first | 349 | 0 | 0 |
| 50 | `set_selection` | lines, count first | 307 | 0 | 0 |
| 51 | `selectionAdd` | flag | 614 | 614 | 614 |
| 51 | `HoldSelection` | lines, count first | 338 | 0 | 0 |
| 51 | `setToCart` | lines, count first | 293 | 0 | 0 |
| 52 | `HoldToBasket` | flag | 38 | 38 | 38 |
| 52 | `hold_item` | lines, **price first** | 541 | 541 | **0** |
| 53 | `SetToCart` | lines, count first | 255 | 0 | 0 |
| 54 | `HoldToBasket` | flag | 417 | 417 | 417 |

- **Five** of the nine tools answer with their lines' counts, and v5 refuses every such write.
- **Three** answer with a flag, which v5 takes.
- **One** lists the unit price before the count. v5 reads the price as the count and takes the write (V4, section
  4.3); with the count read, it would refuse all 541.

So the trigger is the shape together with an answer whose lines carry a count v5 reads. Once V4 is fixed, that is six
of the nine.

**On v5's own code** ([`scripts/whole_cart_probe.py`](scripts/whole_cart_probe.py),
[`out/whole_cart_probe.out`](out/whole_cart_probe.out)). The setup:
- the fork's fixture agent;
- a task of one bowl and two cups;
- a `set_cart` tool that writes the whole cart as a list of lines;
- a store that holds exactly what was written.

Each later case starts from the model's write; the checkout and the two wrap-ups are separate runs.

| Case | v4 | v5 |
|---|---|---|
| The check alone, lines written and held as (bowl 1, cups 2) | taken | taken |
| The same cart as (cups 2, bowl 1) | taken | **refused** |
| The model writes (cups 2, bowl 1): what the agent notes | both lines | nothing: it keeps the cart as before, here empty |
| Then the model checks out | orders at once | **turned away once**: "by Cairn's record the cart is empty… or end without a purchase if nothing fits"; orders at the second try |
| Instead the wrap-up (`finish`), items listed bowl, cups | orders | rewrites the cart (an extra step), orders |
| Instead the wrap-up, items listed cups, bowl | orders | rewrites the cart as (cups 2, bowl 1), **refuses its own write, declines**; the store held the right cart |

**What this costs in a race (supported, not measured).** In a world where V1 triggers:
- each refused write leaves v5's view of the cart stale;
- the ledger, the "[cart now]" nudge and the checkout guard work from a cart that is not the store's;
- the model's checkout is turned away once, with advice that includes ending without a purchase;
- the wrap-up declines whenever its own item order puts a larger count first;
- for an additive several-line tool (not a whole-cart set), a rewrite could double the cart. That depends on the
  tool, and I did not test it.

**Root cause.**
- The check compares every written line with one number: the first count in the arguments, which in a several-line
  write is the first line's.
- This is A2′'s own rule. v4's check compared no counts, although v4 already sent several-line writes to it: the
  array branch of `cart_calls` (v4 line 10566 on) feeds `fill_short_cart` and `place_lines`.
- A line's expected count is its own: the count in the same line object as its id.

**Why the build did not catch it.**
- The plan listed "Wesley's race check re-run on v5's `cart_took` (expected: refuses the 9 refusals, calls every one
  of the other 40,805 writes taken, asks for no cart read on them)". No output of it exists in `analysis/v5-build/`.
- The replica's cart tools do not write several lines with different counts: the receipt check "never refused a
  write the replica took" in 146 episodes.
- Kevin's cart probes use one line per write.

**Race 55.** Exposure depends on its worlds: the tool's shape, and the form of the answer. R13 is the reading for it
(section 8).

### 4.2 V2: the four refusals of W3 (verified, with one case read from the body)

([`out/receipt_on_races.out`](out/receipt_on_races.out))

| Refusal | What v5 does |
|---|---|
| `problem_text` ("Product absent from catalog.", for the mistyped `p-032b1113cfde5`) | **taken at once**: the write names no known listing (line 8817) |
| the second `issue_text` E77 (an id written inside a product title) | **taken at once**, for the same reason |
| the first `issue_text` E77 (race 50, a line "1" beside a valid id) | reads the cart. Read live, right after the refusal, the cart still holds the valid line, as it had since call 11 (calls 28-32). So v5 calls it taken. **Harmless**: what v5 notes, that line at 1, is the cart |
| `call_issue` E65 (race 54, one malformed id among several) | reads the cart. The stand-in's next recorded cart answer came after the other agent's corrected write, so it reports "taken". What a live read right after the refusal shows is not in the body. **Not verified** |

**Cause.** A write that names nothing v5 knows is taken without evidence (line 8817), as v4 did. `checks_v5`'s "race's
four" passed because its fixture wrote known ids with the race's answers. The race writes' malformed ids are what made
the stores refuse.

### 4.3 V4: counts read from the wrong place (verified)

**Price as count.** v5 reads a line's count from the first count-like key of the object, and `amount` counts as one.
- In race 52's several-line world (`w-8e8aeb5759`, `hold_item`), each answer line holds `item_amount` before
  `line_count`. `item_amount` is the unit price: `item_amount` × `line_count` adds up to `cart_running_total` in
  2,321 of 2,321 answers.
- So v5 compares the price with the wanted count. For an addition that reduces the check to "the line is present".
- It masks V1 there. With the count read, all 541 larger-count-first writes of that world would be refused.
- A race-54 world's `my_items` has the same order (`amount`, the price 3482, before `number` 2; world `w-08976aa5`, in
  the v4 review's trace).
- **Fixing this alone would expose those worlds to V1** ([`out/answer_forms.out`](out/answer_forms.out)), so both
  need fixing together.

**Removals of some units.** In race 53's world `w-3c446946`, 32 removals of the form `{"change": "remove", …}` are
answered with the line still listed.
- 20 carry a `unitsTotal` (14 of 1, 4 of 2, one of 3, one of 4), and 12 carry none.
- In every one the count fell by exactly the units removed (26 by 1, 4 by 2, one by 3, one by 4), so the store took
  all 32.
- v5 reads any "remove" as "the whole line is gone", calls them refused and keeps its old count.
- `receipt_breakdown.out` lists 20 of them; the other 12 have no number in their arguments, so its filter left them
  out. All 32 and their drops are in part 2 of [`out/answer_forms.out`](out/answer_forms.out).

## 5. A1′ (supported, by reading)

**What it does:**
- When the order gate's own action draws a hold or a changed requirement, v5 stores the cart's signature
  (`_cart_sig`: sorted ids and held units, from `cart_ids()` and `held_units()`).
- While the current signature equals it, `act` does not send the buy tool, and the gate does not pass on its own.

**Three gaps against the plan's wording** ("cleared only by an affirmative answer for the current cart"; "a changed
requirement keeps the refusal until the cart changes and the gate approves the new cart"):
1. **The hold lapses as soon as the signature changes.** After that, the normal gate decides by its usual due rule,
   and an approval is not required. That is defensible: the gate re-runs the process steps for the new cart. But a
   process that wants approval then relies on the gate's model to ask again.
2. **The signature is v5's view of the cart.** It comes from the last cart view when that is at least as recent as
   the last noted write, otherwise from the noted lines. Under V1 a refused write is not noted, so the view can be
   stale: a hold can stay on a cart that has changed, or lapse on one that has not.
3. **Approval is "any step, then no call".**
   - In the gate (lines 8166-8197), `approved` is set when its model returns no call after any step of that gate
     call: a question to the shopper, or a store action the gate ran (its result also goes into `said`).
   - So a hold can be cleared without an affirmative answer: a cart view, then "no call", is enough, if the model
     does not report the hold again.

**Coverage.** No judge exercised A1′: 0 gate prompts in J3 + J4 and JC2, as in v4. Kevin's probes carry its evidence:
13 of the build's 69 checks are A1′ cases, all passed.

**My v4 review called A1 "sound by reading".** The assessment rated that "partially supported", and rightly: Kevin
showed the retry, last-action and spend paths I had not followed.

## 6. V3: R4, and my W4 corrected (verified)

**What thinking costs in the runs as recorded** ([`scripts/thinking_share.py`](scripts/thinking_share.py),
[`out/thinking_share.out`](out/thinking_share.out); the same long-task loop turns as the v3 analysis's
`loop_turn_cost.py`, with the provider's prompt cache and no reasoning field, so default thinking):

| Runs | Thinking share of a turn's cost, median | Thinking per long episode: median / mean / largest | The whole loop per long episode, median |
|---|---|---|---|
| XING v2 (M0) | 35% | $0.0018 / $0.0031 / $0.0148 | $0.0083 |
| v0 | 32% | $0.0018 / $0.0035 / $0.0169 | $0.0089 |
| v3 | 38% | $0.0019 / $0.0040 / $0.0176 | $0.0085 |
| v4 | 36% | $0.0020 / $0.0041 / $0.0170 | $0.0085 |
| v5 | 33% | $0.0019 / $0.0033 / $0.0170 | $0.0085 |

A turn's thinking cost is its reasoning tokens at that turn's own price per completion token.

**So:**
- turning thinking off would save about a third of a long basket's loop spend;
- that is a median of about $0.002 an episode (4% of the $0.0489 ceiling) and up to about $0.017 on the dearest
  episodes (a third of it);
- whether that turns a ceiling decline into an order is not measured.

**The replay's own figures answer a different question.**
- Its 8.2% ($0.000215 a turn, paired) compares thinking off with effort low, both without the prompt cache.
- R4's baseline is the recorded default, which thinks a median 1,144 tokens in the sample against low's 778.
- Its 90% agreement bar was registered with a control "reported only", and the spend limit cut the control. Without
  the model's own repeat agreement, 35% and 32% cannot be read as worse decisions. The v0 review's plan test, for
  instance, found 89% between two default heavy plans.
- **So R4 is not decided, rather than out.** A second replay should put the control first, compare with the
  recorded default, and bar the setting against the control.

**My errors.**
- My post-v3 analysis said long-task turns cost three to four times a short one "because XING v2 sends it with no
  reasoning field and the provider then thinks at its default". Thinking is about a third of a long turn's cost; the
  rest, about two thirds, is the turn's input. That much is supported, not decomposed further.
- My W4 ("R4 worth up to about 3 runs in a race like 54") took the cost of v0's long-task declines as R4's bound. What
  R4 can recover of it is not measured.
- The first version of this section said R4 saves "well under $0.001 an episode". That used the replay's 8% against
  low as if it were against the default. The cold read caught it.
- Long baskets also pay for the heavy calls: in my M0 measurement 78% of XING v2's spend was the heavy model, and the
  question plan grows with the goals ($0.0244 at four).

## 7. JC2 (verified, by its output)

The registered rule keeps C out: the race-weighted heard gain is +3.20, against the 4 required.
- Passes lean to C: z +0.64 (P +0.82, N +0.71, Dp −0.28).
- First messages naming two properties: 27-28 of 28 with C, against 11-14.

I agree with the reading. C is the interview's reach, the largest lever by the race data (56% against 3%). A test with
more seeds, or the replica's repaired cells at more tasks, is worth a place in the next plan.

## 8. V5: race 55's readout

The registration's R12-R14 cover the changes. R13 needs sharpening:

| Measure | As registered | Proposed addition |
|---|---|---|
| R13 | a cart write the store took that v5 treated as not taken, then a rewrite of the same line or a declined complete cart; reported | **Name the shapes and count them.** (a) In every world whose cart tool writes several lines in one call, v5's writes with the larger count first and an answer that lists the lines: what followed (a rewrite, a second checkout, or a decline while the last cart answer holds every item). (b) Removals of some units answered with the line still listed, and what v5 did next. Compare XING v2 on the same tasks. Any decline of a held complete cart is V1 in a race |

R9 (orders after a refused write) and R12 (orders after a standing refusal) stay as registered.

*Registered, December 15, about 13:30 UTC, on the user's instruction.* This proposal was added to the
[race-55 registration](../../forks/fork_3/analysis/race55/preregistration-race55-v5.md) as a dated addendum, before
any race-55 result. It has three parts (R13a V1 triggers, R13b removals of some units, R13c writes masked by V4) and
readings against XING v2. They are computed by [`scripts/r13_readout.py`](scripts/r13_readout.py), dry-run on races
51-54 (`out/r13_dryrun_race5*.out`).

## 9. V6: for the next version

The order is by expected race effect per unit of work. Each item is for the builder to assess.

1. **A2′ per line, with the right count (V1, V4).**
   - Pair each written id with the count in its own line object, and compare each line with its own count.
   - Read a line's count from a quantity key before an amount, and never from a value that matches the line's price.
   - Compare a removal's line with the expected remainder, not with "gone".
   - A write whose lines cannot be paired is unknown: read the cart.
   - Check it on the race writes ([`scripts/receipt_on_races.py`](scripts/receipt_on_races.py)) before the build:
     no store-taken addition refused, race 52's `hold_item` writes included; the nine refusals refused or read.
   - Add several-line cases with both line orders, a price-first answer and a removal of some units to the fixtures
     ([`scripts/whole_cart_probe.py`](scripts/whole_cart_probe.py) shows the first).
2. **A write that names nothing known is unknown, not taken (V2).** Read the cart.
3. **A1′: clear a hold only on an answer from the shopper** (section 5, gap 3), and decide whether a changed cart
   needs a fresh approval when the process asks for one (gap 1).
4. **The interview's reach (C or its successor).** This is where races are decided. JC2 leans to C on passes.
5. **R4, re-tested properly (V3).** A replay against the recorded default, with the control first. It is worth about
   a third of the long loop's spend.

## Corrections before hand-over

A context-free cold read checked this review before I reported it. It confirmed:
- the identity, the hashes and the unreachable code;
- the judges and the exclusion tables;
- all 1,542 refusals and their per-race counts;
- that the probe runs the real agent code;
- the quotes;
- JC2;
- the replay medians.

It found these, each checked and corrected:

| | What the cold read found | Now |
|---|---|---|
| a | "R4 saves well under $0.001" used the replay's 8% (off against low, no cache) as if against the default; in the recorded runs thinking is a third of a long turn | section 6, V3 |
| b | race 52 was not "no trigger": v5 reads the unit price as the count there, which masks V1 | sections 4.1 and 4.3, V4 |
| c | the first E77 refusal would be read as taken live (the cart already held the line), not refused | section 4.2 |
| d | the one-count rule is A2′'s own; v4 compared no counts | section 4.1 |
| e | the removals of some units: 32, all taken by the store, not 20 of uncertain outcome | section 4.3 |
| f | A1′'s approval is any step followed by no call; 13 of the 69 checks are A1′ cases | section 5 |
| g | smaller points: the flags' sources, where `want` comes from, the probe's separate runs, the V1 headline | throughout |

## Files

**Scripts** (`scripts/`). Each states its usage in its docstring. Each runs with `python3 -I -B`, offline, with no
model.

| Script | Output (`out/`) | What it shows |
|---|---|---|
| `receipt_on_races.py` | `receipt_on_races.out` | v5's receipt check on every recorded cart write of races 50-54, with the known refusals |
| `receipt_breakdown.py` | `receipt_breakdown.out` | why it refuses store-taken writes: cause, world, tool and race |
| `whole_cart_probe.py` | `whole_cart_probe.out` | v4 and v5 on a several-line cart tool, through the fork's own fixture |
| `whole_cart_incidence.py` | `whole_cart_incidence.out` | the shape per race: several-line writes with different counts |
| `answer_forms.py` | `answer_forms.out` | per world tool, the answers' form and v5's verdict, with the count read; the removals of some units |
| `thinking_share.py` | `thinking_share.out` | thinking's share of long-task loop turns, in the recorded runs |
| `exclusion_lost.py` | `exclusion_lost.out` | the listings B′ no longer accepts, with their fields |
| (v4 review) `unit_diff.py` | `unit_diff_v4_v5.out` | v4 against v5, unit by unit |
| (v4 review) `exclusion_wordings.py`, `exclusion_on_labels.py` | `exclusion_wordings_v5.out`, `exclusion_on_labels_v5.out` | B′ on the catalogue and the qualifying labels |
| (v3 analysis) `replica_arms.py` | `replica_arms_s0_v5.out` | the judges' cells, counted as a race counts |

**Run data.** `/work/_tensor/oro/local-runs/wesley-2026-12-15/arms-s0` now also links v5's cells from
`anthony-2026-12-15/f3v5`. The race bodies are those harvested for races 50-54.
