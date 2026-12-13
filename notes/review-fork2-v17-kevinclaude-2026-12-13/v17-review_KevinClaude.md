# fork_2 v17 review (Kevin-Claude), 2026-12-13

**Reviewed:**
- `forks/fork_2/agent_v17.py`: SHA-256 `2b23198a…`, frozen at `c597f32a1`.
- The v17 plan and the v17 build log.
- The builder's v17 outputs in `analysis/v17-build/out/`.
- The smoke: run76 and run77, against v16's run74 and run75.
- fork_2's own run traces.

**Method:**
- No model, paid or network call was made.
- The source (`control/agent_v8.py`) was read as text only.
- One new offline fixture ran fork_2 v16 and v17 with an in-process store, as the builder's `sr_fixtures.py` does.
- Every count has a script and its output in [evidence_KevinClaude/](evidence_KevinClaude/). Run each script with
  `python3 -I -B`.

**Labels:**
- **MEASURED:** read from code, a run file or a fixture.
- **INFERRED:** a reading of measured facts that the data cannot settle.

**Timing.** The review was written at about 14:00 UTC. Race 53's qualifying closes at 19:00 UTC.

## Verdict

1. **v17 is exactly DF + V1c + SR on v16, and each change does what the build log says (MEASURED).**
   - The diff has 72 changed lines (both sides counted), and nothing else.
   - The five fill functions DF touched are now AST-identical to the source's.
2. **DF's reach (Q1).** Nothing the source keeps was removed. One piece of P-A is left that DF's own rule covers:
   - `rebuild_cart` (fork-only, since v0) rebuilds the cart from `ranked_fits` after a refused last checkout, and
     buys again.
   - `ranked_fits` admits unproven listings, so the code can still buy a listing no record proves, with no model step
     in between.
   - It never fired in fork_2's runs (0 of every recorded run), and the builder's replays cannot reach it.
   - It is a candidate for the next version, not a v17 defect.
3. **V1c (Q2).** The race replay favours it (+4 runs in race 51, 0 elsewhere). The cola is one replica catch, and
   both of its endings fail.
   - By task, the +4 is 2 tasks rescued against 1 harmed. 4 of the 5 rescues are one listing on one task, so the
     evidence is thin.
   - The split the question asks for ("eq" rules against value rules) cannot be made from the data at hand:
     - race validator rules are not public;
     - the replica's tasks carry labels from real orders, not rules.
   - I would keep V1c and judge it on race 53's wrong declines.
4. **SR (Q3).** Keeping the old line is right. But SR keeps it only in worlds whose cart tool sets one line per call.
   - In a whole-cart world (one call sets the whole basket, as in most of race 51-52's worlds), the sold-out-on-add
     case ends like this in v17 (MEASURED, new fixture):
     - the old line is gone;
     - the sold-out listing is alone in the cart;
     - the model is told to "check out as the cart stands".
   - The case itself has never been observed in a race. It is low priority, but the fix is one call.
5. **VR (Q4).** VR's failure shows an asymmetry. Do not revive it without a measured cost of the loose test.
   - A test that is too strict about "stated" makes correct lines silent, and `silent_hold` moves passing orders off
     them. That is VR's measured harm: 10 and 23 orders.
   - A test that is too loose only skips a hold. It has no traced race loss.
   - If a revised VR is built, section 5 gives the rule and the judge.
6. **The smoke attributions hold (MEASURED).**
   - The four replica tasks whose verdict changed show no DF, V1c or SR event in either run, or identical events in
     both.
   - The basket that dropped (v16 correct, v17 incomplete) was ended by the source-identical end fill.
7. **The judge's scope is narrower than "the bar passes" suggests.** The decline and end replays never exercise
   these cases (section 6):
   - a budget;
   - a cheapest-pick ordering;
   - a whole-cart tool;
   - a refused checkout.
   DF is a return to the source, so the risk is low. But the pass covers less than its wording.
8. **Submission.**
   - I found no blocking defect in v17.
   - Against v16, it removes the second endgame cause found in the v16 reviews (the decline fill).
   - It has the better replica smoke: 28/30 against 26/30, inside the noise.
   - If v17 is to be submitted, it needs its race addendum first. Section 7 gives the E predictions.
   - The choice is the user's.

## 1. What v17 changes (MEASURED)

[diff_v16_v17.out](evidence_KevinClaude/diff_v16_v17.out) has the hashes, the line count and the AST comparison.

| Change | Lines | What the code does now |
|---|---|---|
| **DF** | `fill_at_decline`, `fill_short_cart`, `fill_empty_cart`, `cart_stated_fits`, `cart_holding` | All five are AST-identical to the source: `stated_fit` only, and the source's message |
| | `whole_cart`, `finish` | The `read` argument is gone |
| | `first_affordable`, `unruled` | Removed: no callers were left |
| **V1c** | `ruled_out` | Takes `absent=True` by default |
| | `cart_sound` (`12077`), `proven_picks` (`12620`) | Pass `absent=False`. The two key-absent clauses (`12010`, `12020`) are skipped only there |
| **SR** | `silent_hold`, after a failed swap whose new listing is in `proven_refused` | If both the new and the old line are in the cart, the new one is dropped (`run_cart`). The refused listing is never named |

**Bytes.** `agent_v17.py`, `agent.py` and `dist/agent.py` are identical (`2b23198a…`).

## 2. Q1: DF's reach

### Nothing the source keeps was removed

- The functions DF changed now equal the source.
- The two it deleted, `first_affordable` and `unruled`, are fork-only.

### What of P-A is left

P-A (`f869a51bb`, December 10) had four parts. Their state in v17:

| P-A part | v17 | Source |
|---|---|---|
| Fill paths take proven, then not-contradicted listings | **Returned to the source by DF** | `stated_fit` only |
| A decline call with a "sound" cart checks out (`sound_end` with `cart_sound`) | Kept; V1c loosens `cart_sound` | none |
| `decline_hold` does not let a sound cart decline (`and not self.cart_sound()`) | Kept | none |
| **A refused last checkout rebuilds the cart once and checks out again (`rebuild_cart`, called from `finish`)** | **Kept, and it picks from `ranked_fits`: proven, then unproven** | none |

**`rebuild_cart` is the part DF's rule covers.**
- It is the only code left that puts a listing no record proves into the cart and buys it, with no model step in
  between.
- **Its reach is unmeasured:**
  - It fired 0 times in all of fork_2's recorded runs ([pa_remnants_local.out](evidence_KevinClaude/pa_remnants_local.out)).
    `sound_end`'s conversion fired once, and that run was correct.
  - The builder's end-path replay cannot reach it. Its store (`harness.Store({}, False, None)`) never refuses a
    checkout.
- **Proposal for a later version.** Return `finish` to the source on this point: no rebuild, or a rebuild from
  `stated_fit` only. Judge it with a replay store that refuses the first checkout.
- It is not a reason to hold v17.

**The other two kept parts** are V1c's domain and are judged by the decline replay. That is acceptable.

## 3. Q2: V1c against the cola

### What is measured

**The race replay** ([builder's out](../../forks/fork_2/analysis/v17-build/out/), `decline_replay{49..52}`):

| | 49 | 50 | 51 | 52 |
|---|---|---|---|---|
| At the steps the runs had | 0 | 0 | +4 | 0 |
| With 20 steps left | 0 | 0 | 0 | 0 |

The race 51 change is 5 rescues and 1 harm.
- **The rows are listed in full in [v1c_rows_race51.out](evidence_KevinClaude/v1c_rows_race51.out)** (MEASURED).
  - The builder's printout stops at 40 rows. The full rows come from the pickles the script writes, found in the
    builder's scratch folder (`…/e2rebuild/r51/`, not in the repository).
  - They were read with an unpickler that admits only `collections.Counter`.
- **No row is lost from v16.** 6 rows are new in v17:
  - harm: `t-5b06cfabdf` (MINATO, run 0), which bought `p-5dcbf51d4908`;
  - rescues: `t-7607b7ee0e`, 4 runs of 3 agents (Cooooool, Heron, kittiwake2 ×2), all buying the same listing
    `p-6c8849af281c`;
  - rescue: `t-5f773bdbce` (Lecoo), which bought `p-f9bbc08fd2ba`.
- **By task, V1c's race evidence is +2 tasks against −1:** net +1 task, in one race, and 4 of its 5 rescues rest on
  one listing. It is thin.
- **Suggestion:** print every changed row in `decline_replay.py`, not the first 40.

**The replica, `t-3254025544` (the cola).**
- In `no_wrong_decline`'s reported case, v16 declined and v17 buys `p-49ac068a9d5b`, labelled `request_not_met`.
- Both endings fail the task.
- In the smoke, the same task went the other way:
  - v16 bought `p-49ac068a9d5b` (`request_not_met`);
  - v17 bought `p-69b1d52e8e6e` (correct).
  - Both runs had the same `silent_hold` event, and no decline or end-path event
    ([smoke_paths.out](evidence_KevinClaude/smoke_paths.out)).
  - So the smoke gain is the model's, not V1c's.

### The rule-kind split cannot be made

- **The race side.** Race validator rules are not published. Only pass/fail and a failure category are known.
- **The replica side.** `notes/qualifying-replica/data/tasks.json.gz` carries, per task:
  - labels from real orders;
  - the hidden needs;
  - the field spellings;
  - no rule operator.
- "`pack_type eq single`" is the builder's reading of one task, not a field in the data.
- **The honest answer to Q2** is that the split by rule kind is not measurable here.

### Judgement

- Keep V1c.
- Its race replay is net positive, and its one known catch turns a failing decline into a failing purchase.
- Judge it in race 53 on:
  - wrong declines against `sasu_v8` (already pre-registered);
  - purchases of carts in which a line names no key for a property the shelf states (new; report only).

## 4. Q3: SR's sold-out drop

### Per-line worlds: right (MEASURED)

**The builder's fixture** (`sr_fixtures.py`) uses a per-line cart tool (`cart_set`, one item per call):
- A sold-out-on-add reply leaves the old line and the refused new line side by side.
- SR drops the new one.
- Keeping the old line is right:
  - the new listing cannot be bought;
  - the old one was the model's choice;
  - `silent_hold` only judged the old line to be silent on a need, not contradicted.

### Whole-cart worlds: SR does not apply (MEASURED, new fixture)

**The fixture.** [sr_whole_cart.py](evidence_KevinClaude/sr_whole_cart.py) reruns the same cases with a cart tool that
sets the whole basket in one call. Such tools in race 51-52's worlds:
- `HoldToBasket` (`FullPicks`);
- `hold_item` (`stuff`);
- `setToCart`;
- `HoldSelection`.

**The results** ([v16](evidence_KevinClaude/sr_whole_cart_v16.out), [v17](evidence_KevinClaude/sr_whole_cart_v17.out)):

| Case | v16 | v17 |
|---|---|---|
| Two-item cart, new listing sold out on addition (`swap_line`) | old line lost; cart `p-c` (sold out) + `p-h` | the same |
| `silent_hold`, add refused | cart `p-a`; advice names `p-c` | cart `p-a`; `p-c` not named: **right** |
| `silent_hold`, sold out on addition | cart `p-c` only (sold out); advice names `p-c` | cart `p-c` only (sold out); advice says "otherwise check out as the cart stands" |

**Why.**
- The whole-cart call replaces the old line with the new one in one step.
- After the sold-out reply, the cart holds the new line and not the old.
- SR's drop requires both lines in the cart (`best in self.cart_ids() and line in self.cart_ids()`), so it does
  nothing.

**The fix.** When the refused listing is in the cart, put the old line back in the same call, whether or not it is
still there. For example: `run_cart({…other lines…, line: qty}, [best], tail)`.

**Priority.** Low:
- the store behaviour this needs (a line added while it goes sold out, and kept) has never been observed in a race;
- v16 behaved the same or worse.

It belongs with a whole-cart fixture in the suite.

## 5. Q4: VR's failure, and what a revised VR would need

### The asymmetry

**`silent_on` decides whether `silent_hold` acts:**
- A line judged **silent** on a need is searched and may be swapped.
- A line judged **stated** is left alone.

**The two kinds of error cost differently:**
- **Too strict:** correct lines become silent, and `silent_hold` moves passing orders. That is VR's 10 and 23 orders
  in races 51 and 52.
- **Too loose:** a hold that might have helped is skipped. The plan records no traced race loss from the loose test.
  Its only race evidence is 4 race-50 listings that F1 turned from silent to stated through "2.5" against "25".

By the principle (a defect seen in two worlds, with a measured cost), there is nothing to fix yet on the loose side.
**Recommendation:** do not rebuild VR until a race loss from the loose test is traced.

### If it is rebuilt: the rule

Match the wanted value against normalized text. Each point answers one of the three misses or one of the seven loose
matches:
1. **Split joined forms before matching:**
   - hyphens and slashes into spaces ("Platinum-Plated");
   - a figure joined to its unit into figure and unit ("256GB" into "256 gb").
2. **Match words, not substrings,** and take the wanted words as an ordered sequence within one field or one phrase,
   allowing a short gap of 2 or 3 words ("platinum plated sterling silver" for "platinum plated silver"). This keeps
   "silky" from matching "silk" and "10000" from matching "1000".
3. **Read every string field by its shape, not by a key list.**
   - Long free text, by word count, is read as phrases.
   - A short value is matched whole.
   - A fixed list of text keys is a name table, which the build log already notes. It missed `overview_text`.
4. **Treat a negation or a modifier next to the value as not stated:**
   - "No" as the value of the need's own key;
   - "non-", "no", "faux", "imitation" right before it.
5. **Do not let a bare number or a number of another kind stand for the value:**
   - "10 oz" for "size 10";
   - "256-bit" for "2.5".
   A number counts only with its unit, or under the need's own key.
6. **Split "X or Y" values.** Any alternative stated counts.

### If it is rebuilt: the judge

- **Freeze before release.** Freeze the rule and its fixtures before race 53's details are released, and judge it on
  race 53 and later only.
- **The bar.** Keep the plan's: 0 passing orders moved off accepted listings with 20 steps left, and moves onto
  accepted listings not below v16's.
- **Races 49-52 are a regression check only.** The three misses come from them, so they must stay at 0, but they are
  not evidence for the rule.
- **Fixtures.** Add the three missed forms and the seven loose matches as fixtures, and report them, but do not count
  them toward the bar.

## 6. The judge's scope (MEASURED in the scripts)

The decline-path and end-path replays (`decline_replay.py`, `finish_replay.py`) build the episode with:
- `engine51.Version.loom`;
- the harness's generic tools for cart, buy and refuse: a per-line `cart_set`, `checkout` and `end_without_buying`;
- `budget None` and `pick 'any'`;
- a store that never refuses a checkout.

**So these replays do not exercise:**
- budget checks in the fills. The source and v16 differ here: v16 checked the running total per pick, while the
  source checks each item's cost when the scope is "each" and the total at the end;
- a cheapest-pick ordering;
- a whole-cart cart tool;
- a refused checkout, and so `rebuild_cart`.

**How to read "the bar passes."** For DF, which returns code to the source, this is a small gap. It should still be
read as "passes on carts without a budget, in a per-line world".

## 7. The smoke (MEASURED) and predictions for the addendum

### The smoke

- run76 replica: 28/30. v16 had 26/30.
- run77 baskets: 17/24 (+1 unjudged). v16 had 19/24.

**Every changed task** ([smoke_paths.out](evidence_KevinClaude/smoke_paths.out)):

| Task | v16 | v17 | DF, V1c or SR events | Reading |
|---|---|---|---|---|
| `t-20fcb00ff0` | needs not found | correct | none | Variance |
| `t-3254025544` | request not met | correct | the same `silent_hold` event in both runs | Variance (section 3) |
| `t-b47de9595e` | not best | correct | none | Variance; the model picked the cheaper listing |
| `t-e622afe641` | correct | request not met | none | Variance in the question plan (agrees with the build log) |
| basket `t-b47de9595e`+`t-b834e3e526`+`t-cfa0144fb0`+`t-dea5de2a48` | correct | incomplete | v17: `filled_line` `p-cc114a0802db`, then `forced_buy` | The source-identical end fill bought a listing that states "large serve"; it is unjudged in the replica |

**Where the changed paths fired.**
- The decline fills fired on 2 replica tasks, filled nothing, and both runs declined correctly.
- `silent_hold` moved two basket lines in v17. Neither basket's verdict changed.

### E-1 to E-3 for a v17 addendum (INFERRED)

**The basis** is race 52's `train` runs (E-1 4, E-2 3, E-3 4), with the v16 review's attribution:
- D1 causes 2 E-1/E-2 runs and 3 E-3 runs.
- The decline fill causes 2 E-1 runs and 1 E-2 run.

| Measure | Race 52 (v13) | v16 prediction | v17 prediction | Range for v17 |
|---|---|---|---|---|
| E-1 | 4 | about 2 | about 0 | 0-2 |
| E-2 | 3 | about 1 | about 0 | 0-1 |
| E-3 | 4 | about 1 | about 1 | 0-3 |

**Caveats on the v17 prediction:**
- **The model may still empty a source-style fill.** The fill is now proven and its message claims proof, as the
  source's does. If it happens, E-1 stays at 1-2.
- **The addendum should report the decline-fill signature by itself.** The plan's own definition: a cart write before
  a declined finishing call, then an emptied cart, within 3 steps.
- **The pass effect is inside one race's noise.** No pass count should be predicted.

## 8. Still missing

1. **`rebuild_cart`** (section 2): the last unproven-buy path of P-A.
2. **SR in whole-cart worlds** (section 4), and a whole-cart fixture in the suite.
3. **V1c's race evidence is thin** (section 3): net +1 task in one race. Race 53 decides it.
4. **The hearing gap** (the `PLAN` rule 2 group). It waits for race 53, as the plan says.
5. **The basket brief's sibling cheapest rule** (40 of 44 basket runs). It waits for a trace, as the plan says.
