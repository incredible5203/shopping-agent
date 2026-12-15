# fork_3 update plan: agent v6 (December 15, 2026)

Anthony's builder session. **Status: approved** (the user, December 15, about 15:40 UTC, translated): "I approve the
revised v6 plan and the paid judges J5 (about $3.7) and CE1 (about $1). Include the recommended O1 (JC3, about $4)."
Built and frozen as `agent_v6.py` (December 15, about 17:45 UTC); its record is `build-log-agent-v6.md`. The paid steps follow section 3's conditions (the
headroom read; not while race 55's runs draw on the same account).

**History.**
- The first draft is `c9a4c000e`.
- Kevin's and Wesley's reviews of it are assessed in
  [`assessment-anthony-fork_3-v6-plan-reviews.md`](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-plan-reviews.md).
  No finding was rejected.
- This revision (December 15, about 15:30 UTC) applies them. Section 7 lists what changed and why.

**The instructions** (translated):
- "Analyse the causes of the defects concretely and make the v6 update plan."
- "The v6 plan was reviewed and shortcomings were found. Check Kevin's and Wesley's reviews."

**The starting point.** v5, [`agent_v5.py`](agent_v5.py) (890,562 bytes, `e0358796…`). It is `me` v2 on ridge/hot1,
in race 55. The hotkey's next upload is allowed from about **05:46 UTC on December 16**.

**Inputs.**
- [The assessment of both v5 reviews](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)
  (`460dddef1`).
- [The cause analysis](analysis/v6-prep/root-causes-v5-defects.md) (D1-D3, P1-P4).
- The two plan reviews:
  - Kevin's ([`review-Codex.md`](../../notes/review-fork3-v6-plan-codex-2026-12-15/review-Codex.md), `c9af3210c`);
  - Wesley's ([`review.md`](../../notes/review-fork3-v6-plan-wesley-2026-12-15/review.md), `241cf4379`).
- The race-55 registration with Wesley's R13 addendum (`f812b5fd3`).

## 1. Root causes, ranked

| | Root cause | Defects | Evidence | Expected effect |
|---|---|---|---|---|
| **D4** | **Nothing checks the cart against verified state at the moment of buying.** Each change guards its own path, but the wrap-up, the model's checkout and the gate order whatever the record holds | wrong counts ordered; an order with no approval and no hold; the gate's own cart write bought unrecorded; a held excluded item bought | Kevin's four v6-plan probes on v5, reproduced. Counts: `count_fixes` finds `[C200, 1, 2]` and `[C200, 3, 2]`, yet v5 orders, because `_v21_qty_guard` runs only for list tools | wrong orders on every path the other changes do not reach |
| **D1** | **The receipt check is a second, cruder model of a cart write**: one `want`, a lower bound, a key list, a binary verdict; it records the request, not the receipt | V1, V4, V2; Kevin P1-1, P1-2 | **1,542 of the 40,805 store-taken additions** (40,814 additions in all, with 9 failures) refused; 541 more hidden by the price read; 32 partial removals refused | **The largest.** In race 53, XING v2 hit V1's shape in 11 runs on 6 tasks, 6 of them passed. Up to about 6 passes are at risk in such a race; races 50, 51 and 53 had one |
| **D2** | **Approval is read from the gate's control flow**, not from the shopper's answer, and only after a hold | Kevin P1-3; his plan-review case (b); Wesley's A1′ gaps 1 and 3 | orders after "I need more time" with and without a hold, while the gate model reports `done: false` | process duties at the order |
| **D3** | **An exclusion is accepted when surface words fail to line up** | Kevin P1-4 | `multi-packs` 41 of 41 accepted; `short sleeved`; a 6-pack | wrong orders on uncommon wordings |
| **P1-P4** | Registered check not run; an action asserted instead of the outcome; test shapes from probes, not races; no opportunity read as no failure | all | [analysis](analysis/v6-prep/root-causes-v5-defects.md) | the reason they reached a race |
| (next) | **The interview's reach** | — | 2 of 14 hidden requirements disclosed in K4-K5; JC2 +3.20 against 4, passes z +0.64 | the largest score lever; O1 tests C (section 2) |
| (later) | **Long baskets' money and declines** | — | race 54 was 51% long tasks; the heavy calls are 78% of XING v2's spend; v0 declines with a median of 47 steps left, XING v2 with 36 (Wesley M5, earlier analyses) | v7, by race 55's R11 (section 6) |

## 2. v6 = v5 + C0 + C1 + C2 + C3, with O1 recommended

### C0: one final check before any purchase (D4)

**Where.** The buy tool's choke point in `act` (line 5399), which every purchase passes through:
- planned orders (`place_lines`);
- the model's checkout (`run_calls`);
- the wrap-up and its rescues;
- `last_chance`;
- the gate.

A1′'s block already sits there.

**What it checks**, from verified state only (C1's confirmed counts, not requests):
1. **Counts.** Each item's line holds exactly the item's quantity, and no line is held that no item owns. Ownership is
   judged as `count_fixes` judges it. Where ownership is ambiguous, the check does not block.
2. **No pending write** (C1) that could change what is bought.
3. **No held listing that fails a known requirement**: `states_needs` false on a firm requirement, for example a known
   exclusion.
4. **Approval** when an approval duty is due (C2): an affirmative shopper reply for the cart as it is now.

**When a check fails:**
- **The code paths try one repair through the tools**, when the steps allow it, and verify it by C1's receipt:
  - counts by `fix_counts`, now also for single-line tools (`_v21_qty_guard` no longer returns early for them);
  - a pending write by a cart view;
  - an excluded held line replaced by the strict rescue's choice, or removed.
- **Otherwise the buy tool is not sent.** The model's checkout is answered with the reason, as the gate's text is now.
- With nothing left to do, the episode ends without a purchase.

**Acceptance** (binding; Kevin's v6-plan probes extended; the purchased map asserted every time):

| Case | Required |
|---|---|
| request of 2 cups, the record holds 1 or 3 (a single-line set tool) | repaired to 2 and ordered, or no purchase |
| the record holds 2 | **orders**: a positive control |
| approval required; first reply "I need more time to decide" | no purchase |
| the same, first reply "Yes" | orders |
| approval of 1 cup, then the gate sets 2 | the approval is void; asks again, or no purchase |
| approval, then a read-only stock check | orders |
| an excluded multipack held, a single available | replaced and verified, or declined |
| a valid single held | orders |
| an empty cart; an unrelated held item | as v5, with the purchased map right |

**Playback:** any new decline on v5's or v4's 153 recordings is listed and explained.

### C1: the receipt check on the agent's own model of the write (D1)

1. **One model of a write.**
   - `note_cart`'s computation of the cart after a write becomes one pure helper, used by `note_cart` and by the
     receipt check. A repeated id keeps its last row, as now.
   - Wesley's review verified the whole-cart branch on races 50-54: every several-line cart tool **replaces** the cart
     (seven measured, two by their totals, 0 merges).
2. **An expected count per written line.**
   - For a set or whole-cart write: the target.
   - For an addition: the confirmed count plus the units.
   - For a removal: the confirmed count less the units, the default being 1 when the units are omitted (race 53).
   - For a whole-cart write, every other line is expected absent.
3. **Reading an answer line.** An answer line is an object that names the listing, read to depth 4.
   - **Candidates** are its whole numbers, less two groups:
     - (a) values under price words (`price|cost|fee|charge|cents|dollars|usd|due|total`), and values equal to the
       listing's known price, as written or ×100;
     - (b) values under metadata and intent keys (`stock|left|avail|limit|max|min|requested|wanted|target|desired`).
   - **Exactly one candidate left** is the held count: it confirms the line when it equals the expectation, and gives
     "other" when it differs.
   - **None or several**: the line is unclear.
   - **A failure key with a value wins over an echoed id.**
4. **Four verdicts and two records.**

   | Verdict | When | What the agent does |
   |---|---|---|
   | **taken** | every written line confirmed; or no lines, and a true flag, a whole status word or an echo of every id | confirmed counts as computed |
   | **other** | a line with a different count, or a residual line after a whole-cart write | the stated counts become the confirmed counts; the calling code path stops; C0 decides the purchase |
   | **refused** | a failure key with a value, a lone false, or a removal whose line is unchanged | nothing recorded |
   | **unknown** | none of the above, after one cart read where a view exists | the intent kept as **pending**, apart from the confirmed counts |

5. **Settling a pending write.**
   - **Resolve it from a fresh cart view, or from a definitive receipt.** One idempotent rewrite is allowed for set
     or whole-cart tools.
   - **Never send another additive write** for a pending listing.
   - **A bare flag after a short or excess receipt** for the same listing is unknown.
   - **If the pending write can change what is bought and stays unresolved, C0 does not buy.**
   - This replaces the first draft's "record as written, never re-add", which buys short in a store that answered
     `{}` and did nothing (Kevin).
6. **A write that names no known listing** is unknown. `note_cart` does not run, so the cart and its last valid view
   stay as they were (V2).
7. **Every writer goes through it**, **the gate included**. A cart write by the gate also voids an approval given
   before it (C2).

**Acceptance (binding, offline):**
- **The race-check harness, fixed before v6 is read:**
  - **Semantics inferred from the bodies**, which carry no schemas:
    - several-line tools: replace, from Wesley's table;
    - single-line set against add, and removal with and without units, inferred from the cart views before and after
      each write. The inference rule is committed before any v6 run.
  - **No later view is substituted for an immediate read.** Wesley's v5 replay did that, giving v5 5 of 9 refusals
    where the frozen function alone gives 7 of 9. A later write is never credited to an earlier request.
  - **Calibration first:** the harness must reproduce v5's 1,542 and its verdicts on the 9 failures before v6 is read.
- **Bars on races 50-54:**
  - all **9,861 unique exact writes taken**, with the exact local map, the 1,541 v5 rejects included;
  - the **1,292 writes that repeat an id** reported separately, judged against the last row's target;
  - **0 "other"** on store-taken writes whose answer shows exactly what the request meant;
  - the **32 partial removals** (20 with units, 12 without) taken, with the right remainder carried from the prior
    state;
  - the **9 failures**: none confirmed, and no state corruption through the final order;
  - per world tool: totals of the four verdicts and of the reads; every unexplained discrepancy listed.
- **Equivalence:**
  - the same verdict for every order of a request's rows **when the ids are unique**;
  - for repeated ids, the expected receipt is recomputed;
  - receipt rows and key order are permuted independently, price-first answers included.
- **Fixtures** (one per shape in races 50-54, and Kevin's list):
  - equal price and count;
  - a failure with an echoed id;
  - a partial list;
  - a valid empty cart after a removal;
  - wrapped receipts;
  - a contradictory or unassignable answer → unknown;
  - the `{}` pair (one store applied the write, one did not) → no purchase in either, unless a view resolves it;
  - partial application; a failed read; a read without counts;
  - a flag after a short receipt, and after an excess receipt;
  - `{qty: 1, stock: 2}` and `{qty: 1, requested: 2}` for a target of 2 → other (short).
- **The v5 reviews' probes** (`receipts`, `retry`) and **Wesley's `whole_cart_probe`**: the purchased map equals the
  request, or there is no purchase; the correct-cart controls order.

### C2: approval from the shopper's answer, with or without a hold (D2)

- **The approval duty comes from the process**, not from a `hold`.
  - It is an order-stage step with messages above 0 that asks the shopper to approve, confirm or agree before the
    order.
  - A step that only tells (for example, stating the total) keeps its own completion rule, as now.
- **Every due step is matched**, from the process list. A step the gate model leaves out counts as not done; now only
  the returned steps (`shown`) are checked.
- **Approval is proven** when the gate model marks the approval step done, citing a line that is all of:
  - a **shopper's reply** to the approval question;
  - given **after the cart's latest change and after any refusal**;
  - **for the cart's current signature**, recorded with the question.
- **Store results never prove approval.**
- **The hold, as drafted.** It is set on a refusal or a changed requirement. When an approval duty is due, it
  survives a cart change, and the new cart needs its own approval. Read-only calls after a real approval keep the
  approval; a cart write voids it.

**Acceptance** (through the unmodified `agent_main`; Kevin's cases):
- **Orders:**
  - Yes;
  - No, then Yes;
  - approval, then a read-only call;
  - a stated-total duty with no approval duty, as in v5.
- **No purchase:**
  - No;
  - No, No;
  - "I need more time" as the first reply (no hold);
  - No, then "more time";
  - No, then a stock check;
  - approval, then a gate cart write, with no new approval;
  - exhausted messages;
  - one step left.
- **Also tested:** omitted and duplicated steps; unrelated replies; stale proof; no model answer.

**Its opposite error (Wesley M4).** A real "yes" that the gate model does not prove now declines.
- **Offline:** C2's code-level conditions are run on fork_2's corpus of shopper replies to approval-like messages,
  races 49-53 (`forks/fork_2/analysis/v21-instruments/out/r2_replies.txt`, labelled yes or unresolved). Every "yes"
  must be able to pass; the "unresolved" that pass are reported.
- **In the race readout:** declines with a standing hold, with the shopper's last reply, against XING v2's orders on
  the same tasks.
- **A paid replay** of the gate prompt on those replies is optional and not proposed by default.

### C3: exclusions accepted only on clear evidence (D3)

- **Comparison on both sides alike**, in three forms:
  - words with a light stem (`-s`, `-es`, `-ed`, `-ing`);
  - the joined form (no spaces or hyphens);
  - the property's own words kept, when removing them would leave a fragment of a compound.
- **Reject** on a full match in any form.
- **Numbers with the same unit word are compared as numbers**: `3 pin` against "not 2 pin" is an accept, and
  `2pin` is a reject. A shared unit word alone does not make the result unknown.
- **Accept** when nothing else is shared: no content word, no word of three letters or more that begins another, and
  no joined form inside the other.
- **Otherwise unknown.**
- **Count words** (`multi`, `multipack`, `bundle`, `pair`, `set`, `pack of`) reject a listing that states an item
  count above 1 for the property's head noun: pieces, pcs, pack, count, ct, `N-pack`, `x N`. Mass and volume do not
  count: g, kg, ml, l, oz, lb.
- **An excluded item already in the cart** is C0's (check 3).

**Acceptance:**
- **Kevin's probe:**
  - 0 multipacks and 0 six-packs accepted, under `excluding multipacks` and `excluding multi-packs`;
  - of the **26 singles without a conflicting size**, at least **24** accepted;
  - the **3 singles that state 24 or 12 pieces** labelled apart and reported, with no accept required;
  - the sleeve pair selects the long sleeve under both wordings.
- **`checks_v5.py`'s direct wordings**, through a v6 adapter with explicit expected verdicts (`3 pin` true, `2pin`
  false, the placeholders and limits unknown).
- **Wesley's catalogue:** false accepts 0 of 755; right accepts at least 2,500 of 2,557.
- **The qualifying labels:** 11 correct, 3 not, kept.
- **An independent label set** of about 60 listing-wording pairs (pack, sleeve, closure, material, plug):
  - labelled by reading the listings and committed **before** C3 is coded;
  - 0 accepts of an excluded listing;
  - at least 75% of the allowed pairs accepted.
- **Through C0, the order:** an empty cart, an unrelated held item, a held excluded item, a held valid control.

### Checkout refusals (Wesley M1)

Races 51-54 refused the first checkout in **8.5-15.6% of the runs that check out**. In race 54, v0 passed 8 of its 16
refused runs, against XING v2's 11 of 16. v6 changes the checkout path.
- **Offline, binding.** Purchase-map fixtures on fork_2's fixture store, imported unedited
  (`forks/fork_2/analysis/v21-instruments/fixture_store.py`, `refusal_shape='race'`).
  - Each fixture refuses the first checkout on one ground: stock, budget, price or drop.
  - v6 must not order a cart the refusal ruled out. These are fork_2's bars B1-B3 as `event_bars.py` defines them.
  - v6 must order the corrected cart where one exists.
- **Paid, proposed.** One `checkout_events` cell, seed 0, on the K2 and K3 tasks, with B1-B3 binding. A sold-out line
  bought again, and a raised line over the budget, are reported and not barred, as in fork_2's record.

### O1 (recommended; the user decides): C on new seeds, **before J5**

- **JC3:** the cells of JC2 (P½, N, D′, A) and its tasks, on seeds 4-7, v6 against v6c. v6c is v6 with
  `scarce_partner`'s budget-above-two guard removed. Both arms pass the offline gates first.
- **Completeness:** **112 new complete pairs** are required, identified apart from JC2's 112.
- **C enters if all hold:**
  - pooled over seeds 0-7, the race-weighted heard rises by **8 or more of 224**. With JC2's +3.20, that needs a
    fresh gain of 4.80;
  - seeds 4-7 alone are not negative on heard;
  - race-weighted passes are **not lower at z ≤ −2 on seeds 4-7 alone**, nor pooled;
  - no repaired cell is lower at z ≤ −2.
- **The cell weights are JC2's.** The base changed from v5 to v6: C0-C3 do not touch the interview, and the pooling
  says so in its report.
- **JC3 cannot show a gain on long baskets.**
- **The arm chosen here is the one J5 runs and the one frozen.**

## 3. Gates and judges

**Offline, binding, before any paid call:**
- **Artifact rules:**
  - size below 900,000 bytes, recorded after each change;
  - the build gate;
  - originality: every change reachable, with a trace;
  - no comments, docstrings or identity strings.
- **The full fork checks of AGENTS.md:**
  - rule 1: the source is public first;
  - rule 2: no code or prompt from any unpublished agent the team can see, every candidate and other hotkey included;
  - the rest as in v5's ledger.
- **Old checks through v6 adapters.** v3's 42 checks, v4's 24 fixtures and `checks_v5.py`'s cases are run through
  adapters with **explicit expected verdicts**, compared by equality: a string verdict is never read as true.
  - v4's fixture at line 198 is corrected in its adapter: a removal answered with the line still held is refused.
  - The historical files are kept as recorded.
- **The acceptance tests of C0-C3, the checkout-refusal fixtures and the shape inventory** (every write shape and
  answer form of races 50-54).
- **Playback:** v6 on v5's 153 recordings and on v4's. Each difference is listed with its cause; a decision may differ
  only by C0-C3 (and C, if chosen).
- **Opportunity counts per changed branch:**
  - receipts by verdict;
  - several-line writes;
  - C0 blocks by check;
  - approval duties and proofs;
  - resolved exclusions.

  Each is reported as "no opportunity" apart from "no failure".
- **The freeze checklist.** `analysis/v6-build/registered-checks.md` lists every check, with:
  - its output path and expected case count;
  - its exit code;
  - its outcome assertions;
  - the SHA-256 of the candidate, the script and the inputs.

  The freeze refuses on a missing, stale or incomplete output. It has separate states for "O1 not selected" and for
  "O1 run but failed or incomplete". **Only the bytes the paid judges ran are frozen.**

**Before any paid step:**
- **Read the headroom:** the key's limit and the shared account's credit.
- **Not while race 55's runs draw on the same account** (the v5 ledger, caution 5), unless the user says the
  headroom allows it.

**Paid, on the user's instruction only, in this order:**

| Judge | What | Cost | Bars (fixed here) |
|---|---|---|---|
| JC3 (O1) | section 2 | about $4 (limits $12.80) | section 2 |
| J5 | the chosen bytes on v5's cells, seed 0 | about $3.7 (limits $6.40) | **all 153 distinct cases present**; one-item passes and complete baskets **at least 102 of 153** (v5's 107 less the paired noise of 5); **per group** (one-item, K2-K3, K4-K5) gains, losses and unjudged reported paired, and a net loss of 6 or more one-item passes or 3 or more baskets in a group holds the freeze until each loss is traced; no error, hang or 300-second episode; no episode above the ceiling by more than its last call's **estimate**, recomputed from the recorded request with v6's own estimator, beside the bill; **no order after a refused cart write, a standing refusal or a failed C0 check**; opportunity counts reported, and several-line receipts stated as "covered offline only" |
| CE1 | `checkout_events`, K2 and K3 tasks, seed 0 | about $1 (limits $2) | fork_2's B1-B3 (section 2) |

Totals: about $4.7 without O1 (limits $8.40), or about $8.7 with it (limits $21.20).

**Race reading.** v6's readout is registered before any upload.
- **Carried from v5:** R1-R14, with R13a-c.
- **R12 is extended to changed carts:** an order after a cart change with no approval of the new cart.
- **New lines:**
  - C1's verdicts on several-line writes, from a v6 copy of the R13 harness that takes C1's four verdicts;
  - C0 blocks and what followed;
  - declines with a standing hold, with the shopper's last reply, against XING v2 (M4);
  - refused checkouts per ground and what followed, against XING v2 (M1).
- **Internal verdicts are marked as inferred from the public bodies.**
- **v5's R13 triggers are kept apart from v6's observed outcomes.**

## 4. Order of work

1. **Offline, from now** (about six to eight hours):
   - the dated corrections;
   - the independent label set, committed first;
   - the adapters for the old checks;
   - the race-check harness: inference rule committed, calibration on v5;
   - C1, then C0, then C2, then C3, each with its acceptance tests;
   - the checkout-refusal fixtures, the shape inventory, playback, coverage and the freeze checklist;
   - in parallel, at no cost, the **K4-K5 interview analysis**: per hidden requirement, planned, asked, answered, and
     whether the answer changed the pick and the basket passed.
2. **After race 55's runs, and the headroom read:** JC3 if O1 is approved, the arm chosen, then J5 and CE1 on the
   chosen bytes (about one hour).
3. **Freeze** the tested SHA-256 when every binding bar passes and the checklist is complete.
4. **Before staging**, once race 55's bodies are public:
   - run its **R3, R4, R9, R12 and R13**, and the validator stops;
   - **hold the upload** if a stop rule fires, or if R13a shows V1 in a shape C1's acceptance does not cover;
   - report R11 and the refused checkouts beside the staging.
5. **Readout registration, the full fork checks, the combined agent and validator cost projections** for qualifying
   and the race, and staging.
   - The upload is the user's, from about 05:46 UTC on December 16, before race 56's qualifying closes.
   - If v6 is not ready in time, v5 stays on the hotkey and v6 targets race 57.

## 5. What the user decides

1. **The revised plan.**
2. **The paid steps:** J5 (about $3.7) and CE1 (about $1); O1's JC3 (about $4), which this plan recommends.
3. **The request note for a several-line replica variant** (Wesley M6). It would go to the replica's maintainer as a
   note in `notes/fork-diagnostics-2026-12-15/`, and is sent only on approval. Until then, several-line receipts are
   covered offline only.
   *Sent December 15, about 15:40 UTC, on the user's instruction:*
   [`replica-request-several-lines-fork3.md`](../../notes/fork-diagnostics-2026-12-15/replica-request-several-lines-fork3.md).
   It asks for two opt-in variants, `several_lines` and `unit_counts`, because every replica task asks for one unit.
4. **The account timing:** after race 55's runs, or earlier if the headroom allows.
5. Still open from the v4 plan: the dated corrections of the v2 and v3 build logs' "declined with an empty cart".

## 6. Not in v6

- **The interview's redesign.** The K4-K5 analysis runs now (section 4) as v7's input; O1 is v6's only test of the
  interview.
- **Long baskets' money and declines** (Wesley M5): the heavy calls at many goals, and the early decline. Race 55's
  R11 is the trigger to plan them for v7.
- **R4**, a small lever: re-tested with the control first in v7, or earlier if race 55 shows declines at the spend
  ceiling.
- **The several-line replica variant** itself (section 5, item 3).

## 7. Revision after the plan reviews (from `c9a4c000e`)

| Change | Source |
|---|---|
| **C0 added**: one final check at the buy tool, with positive controls that must order | Kevin K1, K2a, K4c |
| C1: a pending write is settled, or C0 does not buy (it was "record as written, never re-add") | Kevin K2b |
| C1: a held count is read only when exactly one candidate is left; metadata and intent keys excluded (it was "any value equal") | Kevin K2c |
| C1: the gate is a writer; its cart writes void approval | Kevin K2d, K1(c) |
| C1's race check: semantics inferred from the bodies; no later view substituted; calibration on v5; positive bars on 9,861 exact writes; repeated ids apart; 0 "other"; partial removals with prior state | Kevin K5.1-K5.4; Wesley M3, section 2 |
| The denominator: 40,805 store-taken additions of 40,814 | Kevin K5.1 |
| C2: the approval duty taken from the process, with or without a hold; every due step matched; proof tied to the current cart; the corpus check and readout line for its opposite error | Kevin K3; Wesley M4 |
| C3: 24 of the 26 consistent singles; the 3 conflicts apart; numbers compared with the same unit; item counts only; a positive-control floor on the independent labels | Kevin K4a, K4b |
| Checkout refusals: offline fixtures on fork_2's fixture store, and the CE1 cell | Wesley M1 |
| JC3 before J5; 112 new pairs; a pass check on the new seeds; only the tested bytes frozen | Kevin K6b, K7b |
| J5: all 153 cases; groups reported, and a collapse traced before the freeze; v5's bar against orders after a refused write or refusal restored | Kevin K6c, K7a |
| Old checks through adapters with explicit verdicts; v4's line-198 expectation corrected | Kevin K6a |
| Race 55's R3, R4, R9, R12 and R13 before staging, with a hold on a stop | Wesley M2; Kevin K7d |
| The readout: inferred verdicts marked; R12 extended; new lines for C0, M1 and M4; a v6 R13 harness | Kevin K7d; Wesley S3 |
| Staging: the full fork checks; size after each change; combined cost projections | Kevin K7e |
| The headroom read named; O1 recommended; the replica request offered; long-basket levers named | Wesley S1, S2, M5, M6 |
