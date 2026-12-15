# fork_3 v5: the causes of the defects the v5 reviews found

Anthony's builder session, December 15, 2026, on the user's instruction (translated): "Analyse the causes of the
defects concretely and make the v6 update plan." The plan is
[`update-plan-agent-v6-2026-12-15.md`](../../update-plan-agent-v6-2026-12-15.md).

**Inputs.**
- [The assessment of both v5 reviews](../../../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)
  (`460dddef1`).
- The frozen [`agent_v5.py`](../../agent_v5.py) (`e0358796…`). Line numbers below are v5's.
- The race bodies of races 50-54.

**Scripts** (`scripts/`; outputs in `out/`, offline, no model):
- [`direct_calls_v5.py`](scripts/direct_calls_v5.py) calls v5's `_shuns_ok` and `Cairn.cart_took` directly;
- [`answer_forms_sample.py`](scripts/answer_forms_sample.py) samples one recorded several-line write, and its answer,
  per world cart tool.

## In brief

The five purchase defects come from **three design causes**. They went unseen because of **four process causes**.

| | Design cause | Defects it produces |
|---|---|---|
| **D1** | **A2′ built a second, cruder model of a cart write**, beside the one the agent already had. The receipt check (`cart_took`) re-reads the request with one scalar `want`, a lower bound and its own key list. `note_cart` already pairs each id with its own count and knows set, add, remove and whole-cart writes. The check's verdict is binary, and the agent records the **request**, never the **receipt** | V1 (one count for every line), V4 (price as count; a partial removal read as refused), V2 (nothing known named → taken), Kevin P1-2 (an unclear write forgotten, then repeated; an excess accepted; a flag trusted after a short receipt) |
| **D2** | **A1′ reads approval from the gate's control flow, not from the shopper.** After a hold, "the gate model gave no call after some step" is taken as approval. The gate model's own per-step verdict (`done: false`) is ignored | Kevin P1-3 (an undecided reply or a stock check clears a refusal); Wesley's A1′ gap 3; gap 1 (the hold ends when the cart changes) |
| **D3** | **B′ decides by the absence of a match, on surface word sets.** Any difference in spelling becomes "the listing does not have the excluded thing", so an accept. Since v5, an accept also skips the plain-value check | Kevin P1-4 (`multi-packs`, `short sleeved`; a 6-pack against "excluding multipacks") |

| | Process cause | What it let through |
|---|---|---|
| **P1** | The registered race check of A2′ was **not run before the freeze**, and nothing at the freeze asked for its output | V1, V2, V4 on race writes |
| **P2** | A fixture asserted an **intermediate action** (two writes), not the **outcome** (the purchased map) | the "acknowledged one of two" false pass (Kevin P1-2) |
| **P3** | **The test shapes came from the probes, not from the races.** Every fixture, the replica and Kevin's probes write one line per call. In races 50-54, 9 of the 15 worlds have a several-line cart tool | V1, V4 |
| **P4** | **"No opportunity" was again read as "no failure"** (the v4 review's P2, repeated). The judges' bars passed with 0 gate prompts, 241 one-line receipts and 758 exclusion calls all unknown | every defect above |

**What V1 can cost in a race.** In race 53, XING v2 made several-line writes with the larger count first in **11 of its
180 runs, on 6 tasks, and 6 of those runs passed** (Wesley's R13 dry run). fork_3 descends from XING v2. In a race with
such a world, v5's receipt check refuses those writes, so up to about **6 passes** are at risk there (an upper bound).
That is about 0.033 of the score, three times the incumbent's challenge margin of 0.011. Races 50, 51 and 53 had such a
world; races 52 and 54 did not.

## D1. A2′: a second, cruder model of a cart write

### What the agent already had

**`note_cart` (lines 11000-11046)** records a write after it is taken. It already reads the write correctly:
- **per line**: in a list of line objects, each id is paired with the count in **its own** object;
- **the operation**:
  - a list of line objects **replaces** the cart (`whole`);
  - an enum value past the first is a **removal**, of the stated units when the schema has an integer;
  - a count with `minimum: 0` is a **set** (`cart_sets`, line 10987);
  - otherwise the count is **added**.

**`count_fixes` and `_v21_qty_guard` (lines 8908, 593)** compare each line's held units with the item's quantity, in
both directions, and correct the count before the checkout. They work only when the agent's record is true.

**`held_units` (line 8414)** reads a count from a cart view. It accepts a single count key, and never a money key
(`MONEY_KEY`, line 40).

### What A2′ added instead

**`cart_took` (lines 8788-8829)** flattens the arguments and takes **one** number, `want`: the first positive integer
anywhere in them (line 8795). It then reads the answer with its own key pattern
(`qty|quant|count|unit|piece|number|amount`, minus `price|cost|stock|left|avail`; line 8804), keeping the **first**
such key of each object. Its verdicts:
- **Lines present** (line 8820). Every written listing must hold **at least `want`**; for a removal, the line must be
  gone.
- **No lines.** A true flag, a whole status word or an echo of every id means taken. Otherwise the cart view is read
  once; otherwise the write is not taken.
- **No known listing named** (line 8817): taken.

**The callers act only on the binary verdict.** `fill_short_cart` (8783), `place_lines` (10675), `cheaper_set` (8644),
`fix_counts` (8951) and `_v21_fix_counts` (585) stop on "not taken". `run_calls` (11462) does not note the write. On
"taken", every caller calls `note_cart`, which records **the counts the request asked for**.

### How each defect follows

**V1: one count for every line.** A several-line write has one count per line, and `want` is the first line's.
- **The direct calls** ([out](out/direct_calls_v5.out)):
  - write (bowl ×2, cup ×1), answer listing exactly that → **refused**;
  - the same write in the order (cup ×1, bowl ×2) → taken;
  - write (bowl ×1, cup ×2), answer holding cup ×1 → **taken**, a short cart.
- **v5 makes this order itself.**
  - `fill_short_cart` writes `{**existing lines, pick: qty}` (line 8776).
  - `complete_cart` writes `{**keep, **plan}` (line 10653).
  - For a whole-cart tool, `cart_calls` turns that map into one call with the lines in that order (lines 10593-10600).
  - So whenever an existing line holds more units than a later one, v5 refuses its own correct write.
- **After a refusal:**
  - a code path stops;
  - a model write is not noted, so `cart_lines` keeps the old cart;
  - the "[cart now]" nudge, the ledger and the checkout guard then read a stale cart;
  - Wesley's probe shows a checkout turned away ("by Cairn's record the cart is empty") and a wrap-up that declines
    the right cart.
- **The race forms** ([out](out/answer_forms_sample.out)). Every such answer lists each line with its own count:
  - race 50 `stashToCart` → `basket_lines[].amount_total`;
  - race 51 `setToCart` → `basket_lines[].qty_total`;
  - race 53 `SetToCart` → `selection_items[].count` beside `price`;
  - race 52 `hold_item` → `contents_lines[].line_count` beside `item_amount`.
  - v4 took them all, because it compared no counts.

**V4: counts read from the wrong key.**
- **The key names do not tell count from price.** Race 50's request writes its count as `item_amount`. Race 52's
  answer uses `item_amount` for the **price** (97,999) and `line_count` for the count. Race 50's answer counts in
  `amount_total`, which `MONEY_KEY` would class as money. Race 51 counts in `number` beside `list_price`.
- **So any key list is wrong in some world.** v5's list reads race 52's price as the count, and "at least `want`" is
  then always true. That hides V1 on 541 writes.
- **A removal of some units** is a write whose expected result is the old count less the units. `cart_took` only knows
  "gone". With an enum schema, a removal of 1 from 3 that leaves 2 is **refused**
  ([out](out/direct_calls_v5.out)). In race 53, 32 such removals were all taken by the store. `note_cart` would have
  computed the remainder correctly.

**V2: nothing known named → taken.**
- Line 8817 returns taken before reading anything.
- Most callers write only known ids (`cart_calls`), so they never reach this line.
- `run_calls` does reach it: for a model write with a mistyped id, `note_cart` notes nothing but sets `cart_at`. The
  last cart view then no longer counts (`held_units` and `cart_ids` require `cart_seen_at >= cart_at`).
- The harm is small, but a refusal is called a success.

**Kevin P1-2: an unclear write forgotten, then repeated.** Here is the trace, an additive tool and a request for one
cup:
1. `fill_short_cart` adds the cup. The answer is `{"status": "Cart updated."}`: no flag, no line, not a whole status
   word, and there is no cart view. → not taken. The store holds 1 cup, but `cart_lines` holds none.
2. **Nothing remembers that a write of unknown result is outstanding.** "Not taken" means the same as "refused".
3. The strict rescue (`_v16_rescue`, line 1218) plans the cup again. `cart_calls` sees no cup line (`have = 0`) and
   adds 1. The store now holds **2**.
4. The answer lists the cup at 2. Since 2 ≥ `want` (1), it is **taken**. `note_cart` adds the request's 1. The record
   holds **1** while the store holds 2.
5. `count_fixes` compares the record (1) with the item (1) and sees nothing to fix. v5 buys 2.

The same root, in the build's own case "acknowledged one of two":
1. A set write of 2 is answered `{"id": "C200", "qty": 1}`. Refused, correctly: 1 < 2.
2. The retry is answered `{"went_through": true}`, a bare flag. **Taken**, because the earlier short receipt is
   forgotten.
3. `note_cart` records 2. The store holds 1, and v5 buys 1.

**What the fix must be** (all follow from D1):
- **Work out the expected cart after the write with `note_cart`'s own logic**, factored into one pure helper that both
  use. Each line then has its own expectation: the target for a set or a whole-cart write, old plus units for an
  addition, old less units for a removal.
- **Read each answer line by value, not by key name.** A written line is confirmed when its answer object holds the
  expected count. Values under price words, and values equal to the listing's known price (as written, or ×100), are
  excluded. A different count is read only when exactly one value remains under a count word. Otherwise the result is
  unknown and the cart is read.
- **Record the receipt, not the request.** When the store reports other counts, they are recorded (a short line, an
  excess, a residual line of a whole-cart write), and the caller stops. The existing `count_fixes` and
  `_v21_qty_guard` then correct the cart from a true record.
- **Three outcomes, not two:**
  - *taken*;
  - *refused*: a failure key, a lone false, or a line missing or unchanged when it should have changed;
  - *unknown*. An unknown write is remembered as **pending** for its listings. No further additive write of a pending
    listing is sent until a cart view resolves it. A bare flag after a short receipt for the same listing counts as
    unknown.
- **A write that names no known listing is unknown**, not taken.

## D2. A1′: approval read from the gate's control flow

**The code** (`gate`, lines 8124-8199):
- **The hold is set** when the gate model reports a `hold` or new `needs` at the order (line 8151). It stores the
  cart's signature.
- **While the signature matches**, `act` will not send the buy tool (line 5399). The gate runs even when not due.
- **"Approval":** when the gate model returns no call, `approved = bool(said[1 if stated else 0:])` (line 8168). It is
  true whenever **anything** happened in this gate call. `said` holds shopper Q&A **and** store results alike (line
  8193). Approval then clears the hold (line 8197).

**What the gate model says, and what v5 ignores** (Kevin's native traces,
[`approval.jsonl`](../../../../notes/review-fork3-v5-codex-2026-12-15/out/approval.jsonl)):

| Case | The last gate call: model's approval step | call | hold | v5 |
|---|---|---|---|---|
| No, then "Yes, proceed." | `done: true` | none | no | orders (right) |
| No, then "I need more time to decide." | **`done: false`** | none | no | **orders** |
| No, then a stock check | **`done: false`** | none | no | **orders** |
| No, then No | `done: false` | none | **yes** | declines (right) |

In both failures, the gate model said the approval was **not done**. It gave no call because it had nothing to add,
and reported no new hold because no new request had come. v5 read that silence as approval.

**The cause.** Approval is a fact about the shopper's answer. v5 infers it from "the gate stopped after doing
something". The gate already computes, in the same loop, which steps are shown done with proof lines after the cart
last changed (`unproven`, line 8159), but approval does not use it.

**Gap 1** (the hold ends when the signature changes) follows from the same design. The hold is keyed to the cart, not
to the process step it is waiting for. After a change, the order is guarded only by the gate model asking again.

**What the fix must be.**
- **While a hold stands, approval needs two things:**
  - the gate model reports **every due step done**, with proof lines (`unproven` empty);
  - at least one of those proof lines is a **shopper's reply** given after the hold.
- **Store results never clear a hold**, and neither do an undecided reply, exhausted messages or exhausted steps. With
  the hold standing and nothing left to do, the episode ends without a purchase.
- **When the refused gate had a messaging step due**, the hold survives a cart change, and the new cart needs its own
  approval.
- The path without a hold is unchanged.

## D3. B′: a difference in spelling becomes an accept

**The code** (`_shuns_ok`, lines 1102-1113):
- The excluded phrase is split into alternatives.
- Each becomes a word set (`_spelled`): split on spaces, `_`, `.` and `-` by `_words` (line 4138), with a final `s`
  dropped. The property's own words are then removed.
- The listing is **accepted** when no field value's word set contains every word of any alternative.
- Since v5, `_v16_fit` (line 1092) asks `_shuns_ok` first and skips the plain-value check whenever it decides.

**How each case fails** ([out](out/direct_calls_v5.out)):
- **`pack type: excluding multi-packs` against `multipack`.**
  - The phrase becomes {multi, pack}. The property's own word `pack` is removed, leaving {**multi**}.
  - The value is {multipack}. `multi` is not a word of it, so the listing is **accepted**.
  - The reverse spelling (`multi-pack` in the listing, `multipacks` in the request) fails the same way.
- **`sleeve: excluding short sleeved` against `short sleeve`.**
  - The phrase becomes {short, sleeved}, and `sleeve` (the property) is removed, but `sleeved` is not `sleeve`.
  - {short, sleeved} is not within {short, sleeve}, so the listing is **accepted**.
- **`excluding multipacks` against `6-pack` (pack size "6 pieces").** {6, pack} does not contain {multipack}, so the
  listing is accepted. Only meaning can say a 6-pack is a multipack. The field that says "6 pieces" (`pack size`) is not
  read: `_names` does not match `pack size` to `pack type`.

**The cause.** An accept is the default whenever the words do not line up. That is the same asymmetry the v4 review
found (W1, W2), moved to a finer level. The safe default for an unresolved comparison is unknown (v3's behaviour),
which leaves the decision to the plain-value check and the cart judge.

**What the fix must be.**
- **Compare in three forms, on both sides alike:**
  - words, with a light stem (`-s`, `-es`, `-ed`, `-ing`);
  - the joined form, without spaces or hyphens (`multipack`);
  - the property's own words kept, when removing them would leave a fragment of a compound in the value.
- **Reject** on a full match in any form.
- **Accept only when nothing is shared**: no content word, no word that begins another (three letters or more), and
  neither joined form contains the other.
- **Otherwise unknown.**
- **Count words** (`multi`, `multipack`, `bundle`, `pair`, `set`, `pack of`) against a number above 1 in a field named
  for the property's head noun (`pack size: 6 pieces`, `6-pack`) **reject**.
- **Measure with labels not taken from the rule itself.** Kevin's point: the catalogue test's labels come from
  content-word overlap, the same idea as the rule.

## The process causes, concretely

**P1: the race check was registered and not run.**
- The v5 plan (section 2, A2′, its fixtures) named Wesley's race check with an expected result: the 9 refusals
  refused, the other 40,805 taken.
- The build ran Kevin's probes, the fixtures, playback and the judges, but not this check.
- No step at the freeze compared the registered checks with the outputs on disk.

**P2: the false pass.**
- `checks_v5.py` line 45 asserts `len(v5['writes']) >= 2` for "acknowledged one of two".
- The same record holds `bought: {'B100': 1, 'C200': 1}` for a request of 2 cups.
- The check was written to "the retry happens", not to "the purchase is right".

**P3: test shapes from the probes, not the races.**
- Every A2′ case wrote one line per call.
- The replica's cart tools also write one line per call: 241 receipt checks, all one-line.
- In races 50-54, several-line writes with the larger count first occurred on 28, 37, 20, 15 and 9 tasks of 90.

**P4: no opportunity read as no failure.**
- The v4 review's P2 asked for the counts of opportunities. The v5 reader reports only orders after refusals and
  holds.
- Kevin's playback gives the real coverage: 0 gate prompts in 1,998 requests; 241 receipt checks, all one-line and
  taken; 758 exclusion calls, all unknown.
- So the J3 + J4 bars on A1′, A2′ and B′ passed with no opportunity, as in v4.

## What carries into the plan

Each design cause becomes one change of v6 (C1-C3). Each process cause becomes a binding gate:
- **P1 → a freeze checklist.** The freeze refuses unless every registered check has an output on disk with its pass
  line.
- **P2 → outcome assertions.** Every purchase fixture asserts the purchased map against the request.
- **P3 → a shape inventory from races 50-54.** Each write shape and answer form gets at least one fixture. The race
  check runs on every recorded write.
- **P4 → opportunity counts** in the reader, reported apart from outcomes.

## Corrections (December 15, about 15:30 UTC)

After the reviews of the v6 plan ([assessment](../../../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-plan-reviews.md)).
The text above is kept as written.
1. **`count_fixes` and `_v21_qty_guard` do not correct every wrong count before the checkout.**
   - `_v21_qty_guard` (line 593) returns early unless the cart tool takes a list of lines (`_v21_list_cart`, line 535).
   - With a single-line set tool, v5 finds `[C200, 1, 2]` or `[C200, 3, 2]` and still orders 1 or 3 cups (Kevin's
     v6-plan probes).
   - So "they then correct the cart from a true record" (D1, "What the fix must be") needs a final check at the buy
     tool. It is C0 of the revised plan; a fourth design cause, D4, is named there.
2. **The denominator.** V1's 1,542 is of the **40,805 store-taken additions**; 40,814 is all additions, the 9 failures
   included.
3. **Repeated ids.** 1,292 race writes repeat an id with conflicting counts, and the last row wins. "The same verdict
   for every order" holds only for requests with unique ids.
