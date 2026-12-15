# fork_3 v6 plan: review (Wesley, December 15, 2026)

**Reviewed:** [`forks/fork_3/update-plan-agent-v6-2026-12-15.md`](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md)
(`c9a4c000e`, a draft for the user's approval) and its
[cause analysis](../../forks/fork_3/analysis/v6-prep/root-causes-v5-defects.md). They are read against the
[assessment of the v5 reviews](../fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md) (`460dddef1`),
both v5 reviews, and the race bodies of races 50-54.

**The question** (the user, translated): "Review the v6 plan and check whether anything is missing."

**Labels:**
- **verified**: measured here; the output is linked.
- **supported**: by reading or in direction, not measured.

**How it was checked.** Nothing was paid, and no model was called. The scripts are in `scripts/` and run offline.

## In brief

1. **On the defect side the plan is complete.** Every confirmed finding of both v5 reviews has a change and a binding
   acceptance test (section 1). The process causes become gates:
   - a freeze checklist;
   - outcome assertions;
   - a shape inventory;
   - opportunity counts.
2. **C1's foundation holds on race data (section 2).** C1 makes `note_cart`'s write model the model of every receipt.
   In particular, a write that lists line objects replaces the whole cart.
   - Seven of the nine several-line cart tools of races 50-54 have a cart view, and all seven replace the cart: no
     write kept an earlier line. Verified.
   - The other two show the cart only in the write's answer. Their totals say the same: supported.
3. **Six things are missing or under-specified**, in order of race effect:
   - **M1. Refused checkouts are not tested.**
     - They occur in 8.5-15.6% of runs that check out (races 51-54).
     - v6 changes the checkout path (C1's records, C2's block on the buy tool).
     - The replica's `checkout_events` variant was checked for fork_3's use today, and the v5 plan promised a cell
       with it.
     - fork_2's runs on that variant found an end-path failure in sibling code.
     - In race 54, fork_3 v0 passed 8 of its 16 refused runs, against XING v2's 11 of 16 (section 3).
   - **M2. Only R13 of race 55's readout is scheduled before v6's upload.** Yet v5's registration says an R4 reading
     above 0 "stops further submissions until traced", and race 55's bodies will most likely be public about two hours
     before the earliest upload.
   - **M3. C1's race check is under-specified.**
     - Race bodies carry no tool schemas, so the harness must infer add, set and removal semantics.
     - The bar counts only "refused", while "other" also stops a code path.
   - **M4. C2's opposite error is not measured or registered:** a decline after a real approval that the gate model
     does not prove.
   - **M5. Long baskets' spend and decline levers have no line except R4**, which is a small lever. The larger levers
     are not named, and race 55's R11 is not wired to them.
   - **M6. The several-line replica variant should be requested now**, not "if wanted". Without it, J5 again has no
     several-line receipt to exercise.
4. **Smaller points:**
   - O1 is the plan's only lever on the interview, the largest lever by the race data, and should be the default;
   - the headroom check should be named;
   - R13's script needs v6's four verdicts.

## 1. What the plan covers (supported, by reading)

| Finding (source) | Plan item | Acceptance in the plan |
|---|---|---|
| V1, one count for every line (Wesley; Kevin P1-1) | C1: an expected count per written line, from `note_cart`'s own logic | race check: 0 store-taken additions refused; permutation invariance; the probes |
| V4, price as count (Wesley) | C1: lines read by value; price words and the listing's known price left out | the race check, `hold_item` with the count read |
| V4, removals of some units (Wesley) | C1: the expected remainder | "the 32 partial removals taken" |
| V2, nothing known named → taken (Wesley) | C1, item 6: unknown | none of the 9 refusals taken at once |
| An uncertain write repeated; a flag after a short receipt (Kevin P1-2) | C1, item 5: pending, never re-added | the probes, with the purchased map asserted |
| Approval from control flow (Kevin P1-3; Wesley A1′ gap 3) | C2 | Kevin's `approval` probe and added cases |
| The hold lapses on a cart change (A1′ gap 1) | C2: survives a change when a messaging step was due | added cases |
| A stale signature (A1′ gap 2) | C1's true records | (through C1) |
| Hyphens and stems (Kevin P1-4) | C3 | Kevin's probe; the catalogue; the labels; an independent label set committed first |
| Opportunity counts; the ceiling bar against the estimate (Kevin P2-1, P2-2) | gates; J5 | as stated |
| The registered check not run (assessment) | the freeze checklist | the freeze script refuses without each output |
| R4 not decided (Wesley V3) | not in v6; re-tested with the control first | — |
| The interview's reach; JC2 (both reviews) | O1, optional; a K4-K5 analysis for v7 | JC3 bars fixed |
| R13 (Wesley V5) | v6's readout keeps R1-R14 with the addendum | — |

Nothing confirmed by the assessment is left out.

## 2. C1's foundation on race data (verified)

C1 computes the expected cart with `note_cart`'s own logic. That logic treats a write that lists line objects as
replacing the whole cart (`whole`). If a race tool merged or added instead, C1 would expect the wrong cart in that
world.

**Tested on every several-line cart tool of races 50-54** ([`scripts/several_line_semantics.py`](scripts/several_line_semantics.py),
[`out/several_line_semantics.out`](out/several_line_semantics.out); for the two worlds without a cart view,
[`scripts/write_answer_semantics.py`](scripts/write_answer_semantics.py),
[`out/write_answer_semantics.out`](out/write_answer_semantics.out)).
- **Worlds with a cart view (verified).** Each several-line write is compared with the views just before and just
  after it.
  - Search tools are left out by name. A first version took `SeekItems` and `queryItems` for cart views.
  - A write of no lines (an emptied cart) ends the view before it. A first version missed that, for 11 writes.
- **Worlds without one (supported).** A write's answer lists only the lines written, so comparing lines would say
  "replace" by construction. The evidence is the answer's total instead:
  - when the earlier answer held a listing the later write does not name, the later answer's total equals the sum of
    its listed lines (price × count);
  - so the earlier line is no longer held. That relies on the total being the whole cart's.

| Race | Tool | Writes where an earlier line was dropped (replace) | Where it was kept (merge or add) |
|---|---|---|---|
| 50 | `stashToCart` | 123 | 0 |
| 50 | `set_selection` | 42 | 0 |
| 51 | `selectionAdd` | 89 | 0 |
| 51 | `HoldSelection` | 9 | 0 |
| 51 | `setToCart` | 87 | 0 |
| 52 | `HoldToBasket` | 25 | 0 |
| 54 | `HoldToBasket` | 75 | 0 |
| 52 | `hold_item` (no cart view; by its total) | 697 (54 totals unreadable) | 0 |
| 53 | `SetToCart` (no cart view; by its total) | 466 (9 totals unreadable) | 0 |

Every tool replaces, the one named "Add" included: seven measured, two supported by their totals. `note_cart`'s
whole-cart model holds in every world seen. The other six worlds' cart tools take single values only, so the
whole-cart branch never applies there.

## 3. What is missing

### M1. Refused checkouts are not tested (verified incidence; supported risk)

**How often.** fork_2 v21's R3 ([output](../../forks/fork_2/analysis/v21-instruments/out/r3_checkout_events.out))
measured refused checkouts in races 51-54 at **10.5%, 15.6%, 8.5% and 14.0%** of the runs that check out.
- Each refusal comes once, at the first checkout.
- The grounds vary by race: stock 15-67%, budget 3-54%, price 8-22%, drop 0-31%.
- Most runs check out again, and many pass.

**How fork_3 fared.** These are race 54's runs ([`scripts/checkout_refusals.py`](scripts/checkout_refusals.py),
[`out/checkout_refusals_race54.out`](out/checkout_refusals_race54.out)).
- A refused checkout is a call of the world's checkout tool whose answer holds a `refusal` list. Decline tools carry
  such lists too, so the checkout tool is taken from the runs that placed an order.
- The grounds are R3's own classifier.

| Race 54, refused checkouts | Refused runs | Checked out again | Passed after | Stock grounds: passed of 10 |
|---|---|---|---|---|
| fork_3 v0 (`me`) | 16 | 15 | **8** | **4** |
| XING v2 | 16 | 16 | 11 | 7 |
| fork_2 v18 (`train`) | 15 | 14 | 10 | 6 |
| Hero | 16 | 16 | 13 | 9 |
| `sasu_v8` | 16 | 16 | 12 | 8 |

- One race, small numbers: this is the direction only, not attributed. The one failed v0 run I traced swapped the
  sold-out line and failed on a process requirement.
- In race 53 ([`out/checkout_refusals_race53.out`](out/checkout_refusals_race53.out)) the refusals were mostly on
  budget, and few runs passed after them: XING v2 3 of 14, `train` 0 of 11, `sasu_v8` 1 of 13.

**Why it belongs in v6.**
- v6 changes the paths a refused checkout goes through:
  - C1 changes what the wrap-up believes the cart holds;
  - C2 changes when `act` sends the buy tool;
  - "with the hold standing and nothing left to do, the episode ends without a purchase".
- Anthony's fork_3 builder session checked the replica's `checkout_events` today for fork_3's use (`c17a329f7`: "may
  use `checkout_events` in a later judge of its checkout paths"). The v5 plan said a cell with it would follow.
- fork_2 v21's cells on it (`ac986b9ed`) found two things in sibling code:
  - **an end-path failure (its bar B2):** a cart refused on a newly stated budget was ordered again;
  - **a sold-out line bought again in every arm.** fork_2's record ties that to a replica limit (the refusal names no
    line), and no arm does better.

  Whether fork_3 shares the first, or has other failures here, is not known, because nothing has run it there.

**What to add.**
- **A checkout-refusal cell in J5** (`checkout_events`, one seed; the user decides the cost), with fork_2's bars as its
  `event_bars.py` defines them:
  - B1, no order of a cart the code's repair broke;
  - B2, no order over a limit the shopper newly stated;
  - B3, no order after a standing refusal.

  As there, a sold-out line bought again, and a raised line over the budget, are reported but not barred.
- **Or, at least offline,** purchase-map fixtures on the fork_2 fixture store with `refusal_shape='race'`, imported
  unedited.
- **One line in v6's readout:** refused checkouts per ground, and what followed, against XING v2.

### M2. Only R13 is scheduled before v6's upload (supported)

**What the plan says.**
- Section 4: "If race 55's bodies are public before the upload, v5's R13 readout is run first and reported with the
  staging."
- Section 6 links race 55 to R4 the money lever: "or earlier if race 55's readout shows declines at the spend ceiling".
- Race 54 completed at 01:54 UTC, and its bodies were public at 03:39 UTC. Race 55 will most likely be the same, about
  two hours before the earliest upload at 05:46 UTC.

**What v5's registration already rules.** Its stop rules bear on the next submission:
- **R4**, runs the validator stopped: "0 (any one stops further submissions until traced)";
- **R12**, orders after a standing refusal: any one is "traced before anything else";
- **R3** at −6 or lower: the losing runs are traced first.

**The gap.** v6's order of work does not run those readings before its upload, so a v6 upload could go out before an
R4 stop that the registration says must hold it.

**What to add.** Run race 55's R3, R4, R9, R12 and R13 before staging v6. Hold the upload if a stop rule fires, or if
R13a shows V1 in a shape C1's acceptance does not cover. Report R11 and the refused checkouts (M1) beside the staging.

### M3. C1's race check is under-specified (supported)

**The schemas.** C1's expected count comes from `note_cart`, which reads each tool's schema:
- an enum value past the first is a removal;
- `minimum: 0` makes a set;
- otherwise the count is added.

Race bodies carry no schemas (their keys are the episode's record, not the tools). So the harness must infer each
tool's semantics from the bodies, as section 2 does for several-line tools. Otherwise "0 store-taken additions refused"
measures the harness, not C1. Section 2's result is the first such inference; single-line set against add still needs
one.

**The "other" verdict.**
- The bar counts "refused". But "other" also stops the calling code path (`fill_short_cart`, `place_lines`,
  `cheaper_set`, `fix_counts`).
- A tool the agent's model misreads (a set taken as an add) would give "other" on correct writes, and so stop the
  wrap-up in that world.
- **Add a bar:** on store-taken writes whose answer shows exactly what the request meant, 0 "other". Report "other"
  and "unknown" per world tool beside "refused".

### M4. C2's opposite error (supported)

**What C2 requires.** It approves only when two things hold:
- the gate model marks every due step done, with proof lines;
- one proof line is a shopper's reply after the hold.

**The error it can make.** That is safer against Kevin's cases. But a real "yes" that the gate model does not mark
done, or marks without a proof line it can cite, now ends the episode without a purchase. In v5 that error was not
possible.

**What is planned against it.**
- The judges send no gate prompt: 0 in v5's J3 + J4 and JC2.
- The planned readout reads only "holds, and orders after a hold".

**What to add.**
- **A reading:** declines with a standing hold, with the shopper's last reply, against XING v2's orders on the same
  tasks.
- **Optionally, a small paid replay of the gate prompt** on real approval replies taken from race bodies: other
  agents' "shall I place the order?" questions and the shoppers' answers. It measures how often a plain "yes"
  passes C2's proof.

### M5. Long baskets (supported)

**What the plan has.** Long baskets' money and declines appear only as R4 ("small; deferred"). K4-K5 appear
elsewhere, but for the interview. My v5 review (V3) shows R4 is a small lever: thinking is about a third of the long
loop, a median of about $0.002 an episode.

**What it lacks.** Race 54 was 51% long tasks, and the share rose in each of the last four races (17, 19, 24, 51%).
The larger levers are not named:
- the heavy calls' spend at many goals (78% of XING v2's spend; the plan grows with the goals);
- the early decline (XING v2 declines with a median of 36 steps left; v0 with 47).

**What to add.** A line in section 6 ("Not in v6") that names them, and race 55's R11 as the trigger to plan them for
v7.

### M6. The several-line replica variant (supported)

**What the plan says.** It leaves the variant to "if wanted".

**Why that is not enough.** P3 ("test shapes from the probes, not the races") is one of the plan's own process causes.
- The offline race check and the shape inventory test C1's code.
- But J5, the paid judge for C1, will again report 0 several-line receipts: no opportunity, the P4 pattern. JC3
  (optional) runs one-item cells.
- fork_2's session built `checkout_events` and had it checked within the day.

**What to add.** Request the several-line variant now, so that v6 or v7 can run a cell with the model writing whole
carts. Until then, J5's reading should say that several-line receipts are covered offline only.

### Smaller points

- **O1 is the plan's only lever on the interview.**
  - C1-C3 remove losses in particular worlds; C1's D1 row puts up to about 6 passes at risk in a V1 world.
  - Without O1, v6 adds nothing to the interview, the largest lever by both reviews and the race data.
  - At about $4, I would make JC3 the default and leave the user the choice to drop it.
- **The headroom check.** The paid steps start "once race 55 has finished, or earlier with the user's word". Before
  J5, both bounds should be read: the key's limit and the shared account's credit.
- **R13 for v6.** [`r13_readout.py`](../review-fork3-v5-wesley-2026-12-15/scripts/r13_readout.py) reads v5's check
  as true or false. v6's readout of C1 needs its four verdicts: the script, or a v6 copy, should take them.

## Corrections before hand-over

A context-free cold read re-ran every output and checked every claim. It confirmed:
- R3's rates and the ground ranges;
- section 1's mapping;
- section 2's table against its outputs;
- the nine several-line tools (9 of 15 worlds);
- the times, M5's figures and the race-53 total for XING v2.

It found the following, each checked and corrected above:

| | What it found | Now |
|---|---|---|
| a | `checkout_refusals.py` counted decline tools' `refusal` lists as refused checkouts (race 54: `stand_down` 24, `RefuseRequest` 1; race 53: `refuse_order` 37, `standDown` 3) | the checkout tool is taken from the runs that ordered; XING v2 11 of 16, not 17 |
| b | its ground classifier tested stock before price and missed "bare" and "taken the final" | R3's own classifier; stock-ground passes v0 4 of 10, not 5 of 8 |
| c | the view-less tools' "replace" followed by construction (their answers list only the write) | the answers' totals as the evidence; labelled supported |
| d | an emptied cart was not treated as a write (11 verdicts) | fixed; still 0 merges |
| e | fork_2's B1-B3 were misquoted; the sold-out re-buy is a replica limit, reported and not barred | quoted from `event_bars.py` |
| f | M2 overlooked the registration's own stop rules | M2 narrowed: the gap is the order of work |
| g | "O1 is the only score lever"; "long baskets only as R4"; "J5, the only paid run" | reworded |

## Files

| Script (`scripts/`) | Output (`out/`) | What it shows |
|---|---|---|
| `several_line_semantics.py` | `several_line_semantics.out` | several-line cart tools with a cart view: replace, merge or add |
| `write_answer_semantics.py` | `write_answer_semantics.out` | the same, for the two tools whose worlds have no cart view |
| `checkout_refusals.py` | `checkout_refusals_race54.out`, `checkout_refusals_race53.out` | refused checkouts per agent: grounds, and what followed |

Each runs with `python3 -I -B`, offline, on the harvested race folders, and states its usage in its docstring.
