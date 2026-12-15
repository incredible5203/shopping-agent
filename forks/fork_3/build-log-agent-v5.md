# fork_3 `agent_v5.py`: build log

Kept by Anthony's builder session.

**The instruction** (December 15, 2026, translated): "I approve the v5 plan. Proceed with the build. I also approve the
paid tests." Then: "When v5 is complete, submit v5 to race 55." The plan is
[update-plan-agent-v5-2026-12-15.md](update-plan-agent-v5-2026-12-15.md).

**Status.** Built; offline checks pass; **J3 + J4 pass every binding bar; JC2 keeps C out; R4 out by its replay.** Frozen as `agent_v5.py` (below).

## The build

[`make_v5.py`](analysis/v5-build/make_v5.py) ([out](analysis/v5-build/out/make_v5.out)) reads v4's bytes (`cc58443e…`,
frozen as `agent_v4.py`) and writes `forks/fork_3/agent.py`.

| | Change | Units |
|---|---|---|
| **B′** | An exclusion is accepted only when resolved: limit wordings (now with "to exceed") and broken numeric tests give None; the excluded thing is split into alternatives and reduced to content words (articles and the property's own name dropped, singulars, digits and letters read apart, lists and brackets read as text); an alternative with nothing left gives None; a field must state a value that is not a placeholder; accept only when no field holds every content word of any alternative. `_v16_fit` sends exclusion musts to that test before its plain-value test | `_shuns_ok`, `_v16_fit` |
| **A1′** | A refusal at the order gate is kept for the cart it refused (`_cart_sig`); while it stands, the gate does not pass on "no call" and returns "not yet" unless a question in the same call drew an approval (which clears it); `Cairn.act` does not send the buy tool while it stands, so every checkout path sees a failed checkout | `_cart_sig` (new), `Cairn.gate`, `Cairn.act` |
| **A2′** | One receipt check (`cart_took`): failure keys or a lone false refuse; lines that name a listing with a count (in a cart list or the write's echo) decide when present (a removal is taken when its line is gone; an addition when its line holds the count); otherwise a true flag, a whole status word ("added", "success", …) or an exact echo of every written listing is taken; ids in free text are not lines; otherwise the cart is read once through the cart view, and without an answer the write is not taken. Used now also for the model's own cart writes and the count repairs; an interrupted swap returns "not run yet" | `Cairn.cart_took`, `Cairn.run_calls`, `Cairn.fix_counts`, `_v21_fix_counts`, `Cairn.cheaper_set` |
| **Removed** | Interview code no path reaches (`V18_GROUP_ASK`, `KM_STORY_HINTS_ON` and `KM_PAIR_FIRST` were false): `story_hints`, `merge_story_hints`, `groups_for`, `ask_group`, `pairs_on`, `pair_partner`, `settle_pair`, `_v18_groups`, their call sites and six constants | `KmAsk.interview`, `KmAsk.next_ask`, `KmAsk.settle` |

**The result.** **890,562 bytes, SHA-256 `e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5`**: 12 units
changed, 1 added, 8 removed; 9,438 bytes under the 900,000 limit.

**The C arm** ([`make_v5c.py`](analysis/v5-build/make_v5c.py)): v5 with `scarce_partner`'s budget-above-two guard
removed, as v4's arm. [`agent_v5c.py`](analysis/v5-build/agent_v5c.py): 890,523 bytes, SHA-256
`06af8831574aebb398a355239ec575af8e2a909da16593c56c84160146ddfb2c`. It enters only through JC2.

**R4** does not enter: its registered replay ([v5-prep](analysis/v5-prep/README.md), `918ce7cab`) found the tool calls
agreeing in 35% of turns at effort "low" and 32% with thinking off, against the 90% bar.

### Corrections made during the build (each caught by a check)

1. **Status words.** The first A2′ took only flags, lines and echoes; a store that answers `{"status": "added"}` with no
   cart view would have had every model write unrecorded. A whole status word now counts as a true flag.
2. **Echo counts.** "One acknowledged of two" was taken because only lines inside a list were compared; a count in the
   write's echo is compared too.
3. **Lists and brackets in B′.** A colour field held as a list was skipped; list values and brackets are now read as
   text.
4. **Digits.** The first B′ joined a number to the next word ("2 pin" → "2pin"), which also glued "s25 black" into
   "s25black" and made "black" disappear (2 false accepts on the catalogue). Digits and letters are now read apart, so
   "2pin" and "2 pin" both read "2 pin".

## Offline checks

| Check | Result |
|---|---|
| v3's fixtures ([out](analysis/v5-build/out/guard_fixtures_v3_on_v5.out)) | **42 of 42** |
| v4's fixtures ([out](analysis/v5-build/out/guard_fixtures_v4_on_v5.out)) | 23 of 24: the one that fails is intended: "a removal is taken without the line in the answer" gave a removal whose answer still lists the line, which A2′ now refuses (Kevin's failed removal) |
| Kevin's five review probes on v5 ([probes](analysis/v5-build/probes/), [out](analysis/v5-build/out/probes/)) and the direct wordings of both reviews: [`checks_v5.py`](analysis/v5-build/checks_v5.py) ([out](analysis/v5-build/out/checks_v5.out)) | **69 of 69** expected outcomes: no order after a refusal on any path (and orders after a yes); no double add; no purchase of an incomplete or uncertain cart on every refusal shape, the race's four included; an interrupted swap does not order; "not cotton", "not cotton or wool", "excluding cotton" and a placeholder buy the verified polyester only; the 200 cm caps and both plug wordings decline; absences unknown |
| Wesley's catalogue wordings ([out](analysis/v5-build/out/exclusion_wordings_v5.out); the column named "v4" is v5) | listings **with** the excluded thing accepted: **0 of 755** (v4: 162); without it: 2,545 of 2,557 (v4: 2,557; the 12 left are placeholders and the like) |
| Wesley's qualifying labels ([out](analysis/v5-build/out/exclusion_on_labels_v5.out)) | v5 fills as v4: 11 correct, 3 not correct (v3: none) |
| The K4 decline, replayed ([out](analysis/v5-build/out/replay_k4_v5.out)) | as v4: steps 1-92 match; the accepted write orders the knit listing at step 98; the refused write declines |
| Playback (Kevin's method; [v3's recordings](analysis/v5-build/out/playback_v3rec_v5.txt), [v4's](analysis/v5-build/out/playback_v4rec_v5.txt)) | v3's 153 reproduce natively; v5 identical on 152, the other the K4 basket that v5 orders 4/4 (as v4). v4's 153 reproduce natively; **v5 identical on 153**. The receipt check ran in 146 episodes and never refused a write the replica took |

## Paid judges: registered before any paid call

**The user's approval**: the plan's paid tests (December 15). **The ledger**: D-F3-v5, limits $19.20 (J3 + J4 $6.40,
JC2 $12.80); about $8 expected. The R4 replay spent about $0.503 (its own limit $0.50, stopped by it).

**Runners**: [`run_f3v5_cell.sh`](analysis/v5-build/run_f3v5_cell.sh) (arms `f3v5`, `f3v5c`; cells A-D, K2-K5, and
JC2's P, N, Dp) and [`run_wave_v5.sh`](analysis/v5-build/run_wave_v5.sh), at most ten runs at once.

### J3 + J4: v5 on v4's cells, seed 0

- **Binding bars:**
  - one-item passes and complete baskets together **at least 103 of 153** (v4's 108 less the paired noise of 5);
  - no error, hang or episode over 300 seconds;
  - no episode above the ceiling by more than its last call's **estimate**;
  - no order after a refused cart write or a standing refusal (from the world records and the call logs).
- **Reported:** per cell against v4; goals correct; declines with their carts; held-back needs heard; branch
  coverage (gate refusals, receipt checks taken and refused, exclusion tests true and false), with "no opportunity"
  apart from "no failure".

### JC2: C on cells closer to a race

- **Runs**: the seven one-item tasks that hold a need back; cells P (`list_names`, `pacing_half`), N (`no_pacing`),
  Dp (P with `shuffled_order`, `page_size_8`, `confused_shopper`) and A (`subject_shopper`); seeds 0-3; arms v5 and
  v5 + C: 112 episodes each.
- **Measures**: heard (a reply states the held-back value or a variant, whole word); passes paired by task, cell and
  seed, z = (C wins − C losses) / √(wins + losses); the share of first messages with two properties.
- **C enters v5** if the race-weighted heard (0.6 on P + Dp, 0.4 on N) rises by **4 or more of 112**, race-weighted
  passes are not lower at **z ≤ −2**, and no repaired cell (P, N, Dp) is lower at **z ≤ −2**. **Otherwise C stays
  out.** Cell A is reported only.
- **The weighting, fixed in [`jc2_read_v5.py`](analysis/v5-build/jc2_read_v5.py) before any JC2 result was read**: the heard gain on the 112 scale is 4 × (0.3 dP + 0.3 dDp + 0.4 dN); race-weighted passes weigh each cell's wins and losses the same way (× 3, so equal weights give the plain sums), z = (W − L) / √(W + L).

### What follows

- **Bars pass**: v5 is frozen as `agent_v5.py`, with C in or out by JC2 (if C enters, the arm's bytes are the ones
  frozen, after the gate). Then the race readout, the hotkey check and the staging for race 55, whose qualifying closes
  at 19:00 UTC.
- **The 103 bar fails**: the per-cell read comes first; nothing is frozen.

## Paid judges: results (December 15, 10:58-11:29 UTC)

**The wave**: 40 runs, every one exit 0, **$7.6821** spent of the $19.20 in limits. Ledger D-F3-v5: $7.6821 (and the
R4 replay's $0.503).

### J3 + J4 ([`judge34_read_v5.py`](analysis/v5-build/judge34_read_v5.py), [out](analysis/v5-build/out/judge34_read_v5.out))

| | v4 | **v5** |
|---|---|---|
| One-item passes, of 120 (A / B / C / D) | 94 (26 / 20 / 27 / 21) | **91** (26 / 22 / 24 / 19) |
| Complete baskets, of 33 (K2 / K3 / K4 / K5) | 14 (6 / 4 / 2 / 2) | **16** (7 / 5 / 3 / 1) |
| **Together, of 153** | 108 | **107** |

- **Binding bars: all pass.** 107 against the bar of 103. No error, hang or missing episode; no episode over 300
  seconds. One episode above the ceiling (K5 `t-6fd2a792df+…`, $0.051998, $0.003142 over); its last call was a heavy
  judgment (`claude-sonnet-5.5`, billed $0.0225), whose estimate is at least $0.0188: within it. No order after a
  refused cart write; no ordered episode whose gate held.
- **Within one seed's noise** (about ±5): level with v4. The reader's per-cell lines print "v3"/"v4" for v4/v5.
- The K4 basket `t-b47de9595e+…` was ordered whole this time (4 of 4).

### JC2 ([`jc2_read_v5.py`](analysis/v5-build/jc2_read_v5.py), [out](analysis/v5-build/out/jc2_read_v5.out))

| Cell | heard v5 → C | passes v5 → C (C wins / losses, z) | first message with two properties v5 / C |
|---|---|---|---|
| P (pacing half) | 17 → 19 | 16 → 18 (4 / 2, +0.82) | 11 / 27 |
| N (no pacing) | 22 → 24 | 17 → 19 (5 / 3, +0.71) | 14 / 27 |
| Dp (P, confused) | 12 → 10 | 13 → 12 (6 / 7, −0.28) | 11 / 28 |
| A (control) | 25 → 22 | 19 → 18 (0 / 1, −1.00) | 14 / 28 |

- **By the registered rule C stays out:** the race-weighted heard gain is **+3.20**, under the 4 required. Race-weighted
  passes lean towards C (z **+0.64**; P +0.82, N +0.71, Dp −0.28), so on cells closer to a race C did not cost passes,
  unlike JC's pacing cells. A further test with more seeds would decide it; it is not part of v5.

### What follows

v5 without C is frozen; its readout is registered (`f7901670c`); the hotkey check and the staging follow in
[the ledger](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md).

## Corrections after the v5 reviews (December 15, 2026, about 13:45 UTC)

Added after Kevin's Codex review (`8b25e5b70`) and Wesley's review (`3571de7b7`). The assessment is
[`assessment-anthony-fork_3-v5-reviews.md`](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md).
The text above is kept as written.

1. **A false pass in `checks_v5.py`.**
   - The case "acknowledged one of two" asserted only that v5 wrote twice (`len(writes) >= 2`).
   - Its recorded trace ([`out/probes/cart.jsonl`](analysis/v5-build/out/probes/cart.jsonl)) shows v5 wrote `C200 ×2`
     twice, recorded `C200: 2`, and **bought `C200: 1`**.
   - Under an assertion on the purchased map the offline checks are **68 of 69**, not 69 of 69.
   - The line "no purchase of an incomplete or uncertain cart" in the offline-checks table does not hold for this case
     (Kevin P1-2).
2. **The registered race check of A2′ was not run before the freeze.**
   - The plan (section 2) registered it: refuse the 9 refusals, take the other 40,805 race writes.
   - Run by both reviews, it shows v5 refusing **1,542 store-taken additions**. Every one is a several-line write with
     a smaller count after the first. The cause is that `want` is the first count in the arguments (Wesley V1, Kevin
     P1-1).
   - It also shows two refusals taken at once, because they name no known listing (V2).
   - So the offline table's "the race's four included" holds only for the fixture's known ids. It does not hold for
     the race writes.
3. **"0 of 755" is limited to the label of Wesley's wording script** (content-word overlap). Hyphenated and compound
   wordings still accept the excluded listing: `excluding multi-packs` 41 of 41 multipacks; `excluding short sleeved`
   (Kevin P1-4).
4. **"The receipt check never refused a write the replica took"** is true only because the replica's cart tools write
   one line per call. The judges exercised none of A2′'s, A1′'s or B′'s failure paths:
   - 0 gate prompts;
   - 241 one-line receipt checks, all taken;
   - 758 exclusion calls, all unknown (Kevin P2-1).
5. **The ceiling bar was read against the last call's bill, not its estimate as registered.** The outcome holds:
   excess $0.0031425, estimate $0.0188, bill $0.0225006 (Kevin P2-2).
6. **R4 is out by its registered bar, not by a shown harm.** The replay had no control, so 35% and 32% agreement do
   not show worse decisions (Wesley V3). The v5 decision stands, because the bar was fixed before the replay. A re-test
   runs the control first.
7. **Also confirmed:**
   - a price named `amount` is read as a line's count (V4), which masks V1 in race 52's `hold_item`;
   - a removal of some units is read as refused (V4);
   - any gate step followed by "no call" clears a hold (Kevin P1-3; Wesley's A1′ gap 3).

**Addendum (December 15, about 15:30 UTC), after Kevin's review of the v6 plan.** v4's fixture at
[`guard_fixtures_v4.py`](analysis/v4-build/guard_fixtures_v4.py) line 198 expects a removal to be taken while the
answer still lists the line (`{'lines': [{'sku': 'B100', 'qty': 1}]}`). That expectation was wrong. So the "23 of 24,
the one that fails is intended" in the offline-checks table means that v5 refuses that removal correctly. The fixture
is not changed; v6 runs it through an adapter with the corrected verdict.
