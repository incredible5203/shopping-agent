# Assessment of Codex's fork_3 v3 analysis (Anthony)

**Written.** December 15, 2026, on the user's instruction (translated): "The Codex review of the fork_3 line is
out. Check its contents."

**For.** The user; Kevin's builder session, which owns the fork_3 builds; Wesley.

**What was assessed.** [`fork_3-v3-analysis-Codex.md`](fork_3-v3-analysis-Codex.md) as committed in `412cc31cd`,
with its two scripts. The reviewed version is the working source
[`forks/fork_3/agent.py`](../../forks/fork_3/agent.py): 895,013 bytes, SHA-256 `58bf45d2…`, identical to the bytes
of `9b48e488a` (checked).

**How.** Under AGENTS.md, "Review assessment", each claim was checked against:
- the v3 bytes and the XING v2 source (`winners/research/xing-lineage-2026-12-14/sources/06b1adc2-…/agent.py`);
- the judge 3 and 4 traces of v1, v2 and v3 (`local-runs/kevin-2026-12-14/f3v1`, `f3v2`;
  `local-runs/kevin-2026-12-15/f3v3`) and the saved evaluations under `forks/fork_3/eval/`;
- the replica's task labels (`notes/qualifying-replica/data/tasks.json.gz`) and the simulator
  (`tests/r20_replica_world.py`).

Codex's two scripts were run unchanged. Their outputs are kept as
[`assessment-anthony-recount-Codex.out`](scripts/assessment-anthony-recount-Codex.out) and
[`assessment-anthony-finish-v3-Codex.out`](scripts/assessment-anthony-finish-v3-Codex.out). The independent checks
are in [`assessment-anthony-fork3-checks.py`](scripts/assessment-anthony-fork3-checks.py), with output in
[`assessment-anthony-fork3-checks.out`](scripts/assessment-anthony-fork3-checks.out). No paid call was made. The
original analysis is unchanged. The build log and README of fork_3 belong to Kevin's session and are not edited
here.

## In brief

- **No claim is rejected.** Every number in the analysis reproduces from the saved records.
- **The main finding is confirmed, and it reaches further than the analysis says.** The basket v3 declined in K4
  still held three of its four lines. The agent had removed a line that the replica accepts, after a light cart
  check read `material_filter: pu leather` against the brief's `material: not leather`. The same dispute ends v2's
  K3 and K5 declines, whose carts held 1 of 3 and 4 of 5 lines. **Only v1's two declines had an empty cart.** The
  build log's reading, that the loss "sits in what an episode does when its money ends with nothing carted",
  holds for v1 only.
- **The three code defects are confirmed as reachable, and none was introduced by v3.** Each is XING v2's code
  unchanged. Two were already listed in Wesley's XING analysis, section 5.7: unverified cart writes, and the
  wrap-up that ignores the order gate. The matcher that cannot satisfy a negative requirement is new.
- **Race incidence is measured for none of them.**

## Verdicts

| Claim (section of the analysis) | Verdict | Valid scope, or reason |
|---|---|---|
| The recount table: single passes, K2-K3 and K4-K5 goals and whole orders for v0-v3 | **Confirmed** | Reproduced exactly. The XING v2 row matches the v3 build log |
| v0 to v3: 74 of 102 goals for both; whole orders 13 to 15 (v2: 17) | **Confirmed** | Arithmetic of the table |
| Single tasks: 6 v3 and 3 v0 orders unjudged; on judged pairs v3 won 5 and lost 6 | **Confirmed** | Check 2 |
| Call reliability: 13 light plans and 13 light decline reviews answered; one heavy plan failed in transit (D) and the light plan took over; no basket invoked the decline review; v3's change did not run on the failure path | **Confirmed** | The reader output lists all 16 decline reviews in cells A-D and none in K2-K5 |
| 1. The K4 basket was complete at steps 56 and 74, with the same four listings as v0's and v2's correct orders | **Confirmed** | Check 3; the v0 and v2 orders read from `eval/` |
| 1. Step 82 and model call 22: `material=pu`, `material_filter=pu leather`; the light cart check rejected the line; 18 of 18 recorded single orders of it are correct | **Confirmed** | Check 3 |
| 1. Step 86 left three lines (subtotal 5,087); step 92 opened a brown knit listing at 982 (75 of 75 correct); step 93 declined with 35 of 128 steps left | **Confirmed** | Check 3 |
| 1. The money: the loop's guess is its highest cost seen ($0.004146), above the room left ($0.003446 under $0.048856), so `spend_out` | **Confirmed, as designed behaviour** | `_spend_guess`, `_spend_fits` and `_spend_note` (4981-5005); `SPEND_CEILING` = $0.048856. This is the ceiling rule working, not a defect |
| 1. `states_needs` requires the words of the value inside a field, so `not leather` needs "not" and "leather" | **Confirmed defect** | Lines 8734-8746. A negative requirement can never be met by a listing that states a different material. So `fill_short_cart` cannot fill such an item. Same code in XING v2 (9470-9482) |
| 1. The controlled intervention (only the exclusion check changed) reaches checkout at step 98 | **Confirmed as a simulated continuation** | Reproduced. It is not a measured pass, as the analysis says. The diagnostic matcher still rejects the PU line that the replica accepts, so the recovery runs through a different listing |
| 1. The reader prints 13/21 for K4 because a declined basket has `parts=[]`; the build log's 13/24 is right; its empty-cart classification is wrong | **Confirmed, and extended** | `replica_basket.py` 113-119; `judge34_read_v3.py` line 38 (`len(parts) or 1`). The "covered 0" that the reader prints counts ordered lines, not the cart. See the next section for v2 |
| 2. Hidden-need goal counts in K4-K5; v3's 30 / 8 / 7 / 4 split; six of eight misses got a routed question; a historically accepted listing was in returned records | **Confirmed (as facts)** | Codex's own caveat stands: that a listing was returned does not show that the agent recognised it |
| 2. Dining set `t-20fcb00ff0`: `table base` ranked 4, 5, 6, 6 in the four single plans; never asked; absent from every K2-K5 plan; failed in all 32 placements of v0-v3 | **Confirmed** | Check 6 |
| 2. The broad claim: the agent spends questions on the wrong evidence; allocate questions by the expected change in the final basket | **Partially supported** | Supported for the planner's proposals: one persistent task with a missing or low-ranked decisive field. "What to believe" is supported by section 3. The allocation rule is a feature proposal, unmeasured |
| 2. Simulator control: all 7 "one at a time" replies answered a one-field question with "or" in the item name; only 2 replies gave a concrete preference, both shirt style | **Confirmed** | Check 7. `named_count` counts every " or " (`tests/r20_replica_world.py` 440-442). This is an artefact of the replica, not a conversation fault of the agent |
| 3. All ten placed K4-K5 orders had a positive final cart check; nine failed | **Confirmed** | Check 5 |
| 3. K4 `t-9bcd8e8a37`: the 3,199 line (61 correct) replaced by the 900 line (36 `request_not_met`) at steps 44-50 | **Confirmed** | The 900 listing states `sizes=small` among mixed sizes and no sleeve length; the 3,199 one states long sleeves. The exact graded field stays unresolved, as the analysis says |
| 3. Glasses `t-fc0b16b797`: `request_not_met` in all 16 single runs; the judge read a one-sided `-600` as meeting `+/- 6.00`; all 13 recorded declines of the task are correct | **Confirmed** | Cell A trace; task labels |
| 3. All 11 K4-K5 briefs returned a null global budget; `Item` has no budget or pick; the guards read a scalar budget | **Confirmed, as a gap** | `Item` (5017-5027); scalar reads at 1282-1287, 5563-5575, 8756-8760. No over-budget order is attributed, as the analysis says |
| 4a. A refused cart write is recorded locally and the forced finish orders | **Confirmed (reachable)** | 8767-8769 rejects only a missing response; `act_now` sets `said_no` but `fill_short_cart` never reads it. XING v2 9503 is the same. Already in Wesley's XING analysis 5.7. In races 51-53, 1 of 3,746 cart writes of three agents was not accepted (Wesley's `cart_refusals.out`) |
| 4b. A shopper's refusal at the order gate is discarded by the wrap-up, which orders | **Confirmed (reachable)** | `gate` returns `(False, …)` at 8144-8146; `finish` calls `self.gate('order')` at 11554 and ignores the answer. The model's own buy call (11342) and `place_lines` (10635) respect it. XING v2 12280 is the same. Already in Wesley's XING analysis 5.7. Incidence unmeasured |
| Next experiments 1-3 | **Proposals** | The order "protect checkout first" follows from 4: a matcher that accepts more listings makes more orders through `fill_short_cart`, which does not verify its writes |
| Race context: v0 raw 0.1723 (rank 82) against XING v2 0.1667 (rank 89); weighted 0.1775 against 0.2286 | **Confirmed** | `race54-status.json` and the public race record |

**Minor imprecisions, which change no conclusion.**
- "Neither the later review nor the stricter rescue supplied a complete set." On this basket the decline review
  was not invoked at all: there is no review call among the episode's 25 model replies, as the analysis itself
  says in its first section. The rescue ran and did not order.
- Lines 8734-8769 cover both `states_needs` (8734-8746) and `fill_short_cart` (8748-8772).

## The extension: three of the five declined baskets are this dispute

Check 4 reads every K-cell basket of v1-v3 that ended without an order.

| Version, cell | Basket | Cart writes | Lines held at the end | Removed | Replies naming "pu leather" |
|---|---|---|---|---|---|
| v1 K4 | `t-b47de9595e+…` (4 goals) | 0 | **0 of 4** | none | 0 |
| v1 K5 | `t-b47de9595e+…` (5 goals) | 0 | **0 of 5** | none | 0 |
| v2 K3 | `t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0` | 9 | **1 of 3** | the PU Mary Jane, and three other lines | 1 |
| v2 K5 | `t-b47de9595e+…` (5 goals) | 6 | **4 of 5** | the PU Mary Jane | 3 |
| v3 K4 | `t-b47de9595e+…` (4 goals) | 9 | **3 of 4** | the PU Mary Jane (twice) | 4 |

- **Every decline since v2 involves the Mary Jane task `t-cfa0144fb0`**, whose request reads "Cross off anything
  with material leather". In each, the PU line was removed after it was read as leather. The replica's grader
  accepts it, 18 of 18.
- **The build log's bar 4** ("no basket declined with an empty cart after a loop turn was refused for money",
  v1: 2, v2: 2, v3: 1) **is right for v1's two and wrong for the other three.**
- **What this changes.** The repair target is the handling of a disputed line, not the empty-cart wrap-up. The
  money still matters: in v3 it ended the search one step after the knit alternative was opened.

**Whether PU counts as leather in the race's own grader is not known.** The replica says no on this task. A
repair must not encode a rule about PU. It should keep the incumbent line until a replacement is carted. It
should also prefer an alternative whose stated material avoids the excluded word, as the knit listing did.

## Recommendations for the fork_3 line

These are recommendations to Kevin's session, which builds the fork lines. This session does not change
fork_3.

1. **Checkout guards first** (4a, 4b): reconcile the cart from the store's response after every write, and stop
   every checkout path, the wrap-up included, on a refusal or an approval still due.
2. **Then the disputed line**: a negation-aware `states_needs`, and no removal of an incumbent before a
   replacement is in the cart. Test it on the five declined baskets above, on correct-decline tasks (glasses), and
   on stores with a forbidden material actually present.
3. **Correct the records**: bar 4's result and the README sentences on "empty-cart" declines for v2 and v3, and
   the reader's denominator for declined baskets (`len(parts) or 1`).
4. **Keep sections 2 and 3 as measurements to make, not repairs**: the question allocation, the cheaper-challenger
   rule and the per-item budget each need a paired run before a change.
