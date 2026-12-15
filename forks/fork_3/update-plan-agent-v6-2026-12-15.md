# fork_3 update plan: agent v6 (December 15, 2026)

Anthony's builder session. **Status: draft, for the user's approval.** Nothing is built and no paid call is made
before the user approves.

**The instruction** (translated): "Analyse the causes of the defects concretely and make the v6 update plan."

**The starting point.** v5, [`agent_v5.py`](agent_v5.py) (890,562 bytes, `e0358796…`). It is `me` v2 on ridge/hot1,
in race 55. The hotkey's next upload is allowed from about **05:46 UTC on December 16**.

**Inputs.**
- [The assessment of both v5 reviews](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)
  (`460dddef1`): Kevin's Codex review (`8b25e5b70`) and Wesley's review (`3571de7b7`). No finding was rejected.
- [The cause analysis](analysis/v6-prep/root-causes-v5-defects.md): three design causes (D1-D3) and four process
  causes (P1-P4), with code lines and race data.
- v5's [build log](build-log-agent-v5.md), with its "Corrections after the v5 reviews".
- The race-55 registration with Wesley's R13 addendum (`f812b5fd3`).

## 1. Root causes, ranked

Defects that can turn a right outcome into a wrong order or a wrong decline come first. They are cheap to remove and
measurable offline.

| | Root cause ([analysis](analysis/v6-prep/root-causes-v5-defects.md)) | Defects | Evidence | Expected effect |
|---|---|---|---|---|
| **D1** | **The receipt check is a second, cruder model of a cart write.** It uses one `want` for every line, a lower bound, a key list, and a binary verdict. It records the request, not the receipt | V1, V4, V2; Kevin P1-1, P1-2 | 1,542 of 40,814 store-taken race additions refused; 541 more hidden by the price read; 32 partial removals refused; a double add and a short order in controlled stores | **Largest.** In race 53, XING v2 hit V1's shape in 11 runs on 6 tasks, 6 of them passed; up to about 6 passes are at risk in such a race. Races 50, 51 and 53 had such a world |
| **D2** | **Approval is read from the gate's control flow**, not from the shopper's answer | Kevin P1-3; Wesley's A1′ gaps 1 and 3 | after "No", both "I need more time" and a stock check order, while the gate model reports the approval `done: false` | process duties at the order. 0 gate prompts on the replica; race incidence unknown. v4 failed the same way |
| **D3** | **An exclusion is accepted when the surface words fail to line up** | Kevin P1-4 | `multi-packs` accepts 41 of 41 multipacks; `short sleeved` buys a short sleeve; a 6-pack passes "excluding multipacks" | wrong orders on uncommon wordings. All 758 replica calls were unknown; none in fork_3's 1,145 readings |
| **P1-P4** | Registered check not run; an action asserted instead of the outcome; test shapes from probes, not races; no opportunity read as no failure | all of the above | [analysis](analysis/v6-prep/root-causes-v5-defects.md), "The process causes" | the reason they reached a race |
| (next) | **The interview's reach** | — | Kevin: 2 of 14 hidden requirements disclosed in K4-K5; hidden-need goals pass 8 of 26, against 72 of 76. JC2: C +3.20 heard against the 4 required, passes z +0.64 | the largest lever for score, but with no tested change ready (section 2, O1; section 6) |
| (later) | R4: thinking off on long turns | — | a median of about $0.002 an episode (4% of the ceiling); the replay had no control | small; deferred (section 6) |

## 2. v6 = v5 + C1 + C2 + C3, with O1 optional

### C1: a receipt check that uses the agent's own model of the write (D1)

1. **One model of a write.** `note_cart`'s computation of the cart after a write becomes one pure helper, used by both
   `note_cart` and the receipt check. It covers per-line pairing, whole-cart replacement, sets, additions and removals
   of some or all units. `note_cart`'s behaviour is unchanged; the v3 and v4 fixtures and the playback test that.
2. **An expected count per written line**: the target for a set or whole-cart write, the old count plus the units for
   an addition, the old count less the units for a removal (0 = gone). For a whole-cart write, every other known line
   is expected absent.
3. **Each answer line is read by value, not by key name.**
   - An answer object that names a written listing **confirms** it when one of its whole numbers equals the expected
     count.
   - Two kinds of number are left out: values under price words (`price|cost|fee|charge|cents|dollars|usd|due`), and
     values equal to the listing's known price, as written or ×100.
   - A **different** count is read only when exactly one remaining number sits under a count word.
   - Otherwise the line is **unclear**.
4. **The verdict** (instead of `True`/`False`):

   | Verdict | When | What the agent does |
   |---|---|---|
   | **taken** | every written line confirmed; or no lines, and a true flag, a whole status word or an echo of every id | record as computed (as now) |
   | **other** | some line has a different count, or a whole-cart write leaves a residual line | **record the counts the store stated**, and stop the calling code path; `count_fixes` and `_v21_qty_guard` then correct from a true record |
   | **refused** | a failure key with a value, a lone false, or a removal whose line is unchanged | do not record (as now) |
   | **unknown** | none of these, after one cart read where a view exists | see 5 |

5. **Unknown is remembered, never repeated.**
   - The written listings are recorded as written and marked **pending**.
   - No code path sends another additive write for a pending listing. A later cart view resolves the pending mark.
   - **After a stated short count for a listing**, a bare flag on a later write of it is unknown, and the record keeps
     the stated count.
   - **This departs from Kevin's "or decline", deliberately.** In races 50-54, only 2 of 40,814 additions needed a
     cart read at all. A decline loses the task for certain, while "taken, never re-added" removes the double add.
6. **A write that names no known listing is unknown, not taken** (V2).
7. **Callers.**
   - `fill_short_cart`, `place_lines`, `cheaper_set`, `fix_counts` and `_v21_fix_counts` proceed only on **taken**.
   - `run_calls` records on taken, on other (the stated counts) and on unknown (pending). It does not record on
     refused.

**Acceptance (binding, offline; section 3):**
- **The race check.** Run on all 40,814 store-taken additions and the 9 refusals of races 50-54, with a harness that
  first reproduces v5's 1,542 and its 9 verdicts:
  - **0 store-taken additions refused**, including race 52's `hold_item` with the count read;
  - the 32 partial removals taken;
  - none of the 9 refusals taken at once;
  - the number of cart reads reported.
- **Permutation invariance.** The same verdict for every order of the lines of a request against the same receipt,
  on the race writes and on the fixtures.
- **Kevin's `receipts` and `retry` probes, and Wesley's `whole_cart_probe`, on v6:**
  - the purchased map equals the request, or there is no purchase, in every case;
  - no double add;
  - the wrap-up orders in both line orders.

### C2: approval from the shopper's answer (D2)

- **While a hold stands, the gate approves only when both hold:**
  - the gate model reports every due step `done: true`, with proof lines after the cart last changed (the existing
    `unproven` list is empty);
  - at least one proof line is a **shopper's reply given after the hold**.
- **Nothing else clears a hold**: store results, an undecided reply, "no call", exhausted messages or exhausted steps.
  With the hold standing and nothing left to do, the episode ends without a purchase.
- **A hold set where a messaging step was due survives a cart change.** The new cart needs its own approval.
- **The path without a hold is unchanged.**

**Acceptance:**
- Kevin's `approval` probe through the unmodified `agent_main`:
  - **orders**: Yes; No, then Yes;
  - **declines**: No; No, No; No, then "I need more time to decide."; No, then a stock check.
- Added cases:
  - No, a cart change, no new approval → no order;
  - No, a cart change, then Yes → orders;
  - No, with the messages exhausted → declines.
- Kevin's `gate-native` and `gate` cases (v5's 13 A1′ checks) unchanged.

### C3: an exclusion is accepted only when nothing is shared (D3)

- **Compare on both sides alike, in three forms:**
  - words, with a light stem (`-s`, `-es`, `-ed`, `-ing`);
  - the joined form (no spaces or hyphens);
  - the property's own words kept, when removing them would leave a fragment of a compound.
- **Reject** on a full match in any form.
- **Accept only** when no content word is shared, no word of three letters or more begins another, and neither joined
  form contains the other.
- **Otherwise unknown**, which leaves the decision to the plain-value check and the cart judge, as v3 did.
- **Count words** (`multi`, `multipack`, `bundle`, `pair`, `set`, `pack of`) against a number above 1 in a field named
  for the property's head noun (`pack size: 6 pieces`, `6-pack`): reject.

**Acceptance:**
- **Kevin's `exclusions` probe:**
  - 0 multipacks and 0 six-packs accepted, under both `excluding multipacks` and `excluding multi-packs`;
  - singles at least 27 of 29 (v5 29);
  - the sleeve pair selects the long sleeve under both wordings.
- **Wesley's catalogue wordings:** false accepts 0 of 755 kept; right accepts at least 2,500 of 2,557 (v5 2,545).
- **The qualifying labels:** 11 correct, 3 not, kept.
- **An independent label set.** About 60 listing-wording pairs (pack, sleeve, closure, material) are labelled by
  reading the listing. They are committed **before** C3 is coded. Bar: 0 accepts of an excluded listing.

### O1 (optional, the user decides): C re-tested on more seeds

JC2 kept C out (+3.20 heard against the 4 required), but passes leaned to C (z +0.64).
- **JC3:** the same cells (P½, N, D′, A) and tasks as JC2, on **new seeds 4-7**, v6 against v6c (v6 with
  `scarce_partner`'s budget-above-two guard removed, as before).
- **C enters if all four hold:**
  - pooled over seeds 0-7, the race-weighted heard rises by **8 or more of 224**;
  - seeds 4-7 alone are not negative;
  - pooled race-weighted passes are not lower at z ≤ −2;
  - no repaired cell is lower at z ≤ −2.
- The bars are fixed here, before any run. Seeds 0-3 come from v5's base. C1-C3 do not touch the interview, which is
  why pooling across the two bases is accepted.

## 3. Gates and judges

**Offline, binding, before any paid call:**
- **Artifact rules:**
  - size below 900,000 bytes (v5 leaves 9,438);
  - the build gate;
  - originality: every change reachable, with a trace;
  - binding check 2 against fork_2's current source and the six;
  - no comments, docstrings or identity strings.
- **Earlier checks:** v3's 42 checks, v4's 24 fixtures, and `checks_v5.py`'s cases copied to the v6 build with
  their assertions on the purchased map (the "acknowledged one of two" case must now pass on the outcome). v5's own
  file is kept as recorded.
- **The acceptance tests of C1-C3** (section 2).
- **The shape inventory (P3).** Every cart-write shape and answer form recorded in races 50-54 gets at least one
  fixture:
  - writes: one-line add or set; several-line set; removal by enum, by negative count, or of some units;
  - answers: flag; status word; echo; lines with count first; lines with price first; failure key; nothing.
- **Playback:** v6 on v5's 153 recordings and on v4's. Each difference is listed with its cause, and a difference in a
  decision must come from C1-C3.
- **Opportunity counts (P4).** For each changed branch, report separately:
  - receipts taken, other, refused and unknown;
  - several-line writes;
  - holds and approvals;
  - resolved exclusions.

  "No opportunity" is reported apart from "no failure".
- **The freeze checklist (P1).**
  - `analysis/v6-build/registered-checks.md` lists every check of this plan with its output path and pass line.
  - The freeze script refuses unless each output exists and passes.

**Paid, on the user's instruction only.** Not while race 55's runs draw on the same account (the v5 ledger, caution 5);
the paid steps start once race 55 has finished, or earlier with the user's word on the account's headroom.

| Judge | What | Cost | Bars (fixed here) |
|---|---|---|---|
| J5 | v6 on v5's cells, seed 0 | about $3.7 (limits $6.40) | one-item passes and complete baskets **at least 102 of 153** (v5's 107 less the paired noise of 5); no error, hang or 300-second episode; no episode above the ceiling by more than its last call's **estimate**, recomputed from the recorded request with v6's own estimator and reported beside the bill (Kevin P2-2); opportunity counts reported |
| JC3 (O1) | section 2 | about $4 (limits $12.80) | section 2 |

About $3.7 without O1 and $7.7 with it; limits $6.40 or $19.20.

**Race reading.** v6's readout is registered before any upload:
- v5's R1-R14, with the R13 addendum;
- one reading per change, each reporting the branch reached and its outcome from the bodies:
  - C1: every receipt verdict on several-line writes, and any decline holding a complete cart;
  - C2: holds, and orders after a hold;
  - C3: resolved exclusions.

## 4. Order of work

1. **Offline, today.**
   - Commit the independent C3 label set.
   - Build the race-check harness and reproduce v5's 1,542 and 9.
   - Build C1, C2 and C3 in that order, each with its acceptance tests, then playback, coverage and the freeze
     checklist.
   - About four to five hours.
2. **Paid, after race 55 has finished:** J5, and JC3 if O1 is approved (about 45 minutes).
3. **Freeze** `agent_v6.py` when every binding bar passes and the checklist is complete. C goes in or out by JC3.
4. **Readout registration, hotkey checks and staging.**
   - The target is race 56. The upload is the user's, from about 05:46 UTC on December 16, before race 56's
     qualifying closes.
   - If race 55's bodies are public before the upload, v5's R13 readout is run first and reported with the staging.

## 5. What the user decides

1. **The plan** and its paid step J5: about $3.7, limits $6.40.
2. **O1 (JC3):** about $4 more, limits $12.80.
3. **The account constraint:** paid runs after race 55 has finished, or earlier if the account's headroom allows.
4. Still open from the v4 plan: the dated corrections of the v2 and v3 build logs' "declined with an empty cart".

## 6. Not in v6

- **The interview's reach** beyond C. No tested change exists yet.
  - Kevin's suggestion comes first: measure which answer changed a choice, and whether the whole basket passed.
  - An offline analysis of v5's K4-K5 recordings (per hidden requirement: planned, asked, answered, changed the pick)
    can run beside the v6 build at no cost, as an input to v7.
- **R4.** Its expected saving is small (a median of about $0.002 an episode). Its replay needs the control first. It is
  re-tested in v7, or earlier if race 55's readout shows declines at the spend ceiling.
- **A several-line variant of the shared replica.** It would let the paid judges exercise C1. The shared files are not
  edited here; if wanted, a request goes to the replica's maintainer as a note in `notes/fork-diagnostics-2026-12-15/`.
