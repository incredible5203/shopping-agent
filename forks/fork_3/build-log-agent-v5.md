# fork_3 `agent_v5.py`: build log

Kept by Anthony's builder session.

**The instruction** (December 15, 2026, translated): "I approve the v5 plan. Proceed with the build. I also approve the
paid tests." Then: "When v5 is complete, submit v5 to race 55." The plan is
[update-plan-agent-v5-2026-12-15.md](update-plan-agent-v5-2026-12-15.md).

**Status.** Built; offline checks pass (below). Paid judges registered here before any paid call.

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
