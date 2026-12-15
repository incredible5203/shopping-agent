# Assessment of the fork_2 v21 reviews (Anthony's builder session)

December 15, 2026. Written on the user's instruction (translated): "Kevin's and Wesley's reviews of v21 are out. Check
the results." This session built v21, so this is the builder's assessment of reviews of its own build. Where a finding
is a fault of the build, it says so.

**The reviews** (originals unchanged):

| Review | Commit | File | What it is |
|---|---|---|---|
| Kevin's Codex session | `01632da58` | [review-Codex.md](../review-fork2-v21-codex-2026-12-15/review-Codex.md) | adversarial scripted stores on the checkout, cart repair and approval paths; saved-response playback; the event cells, the replay instrument and R6 re-counted |
| Wesley's Claude session | `72512801f` | [review_AnthonyClaude.md](review_AnthonyClaude.md) | the build against its records; v21's refusal and consent readers run on every race 49-54 refusal and reply; the event cells, F′ and the replays read |

**How it was checked.**
- **Re-run here, all identical to the reviews' outputs** ([out](out-anthony/reruns.out)):
  - Codex's `cart-Codex.py`, `approval-Codex.py` and `budget-Codex.py --history`;
  - Wesley's `refusal_witness.py`, on v20 and v21 copies outside the repository.
- **Read in the frozen file:** each defect's code.
- **Checked against this session's own records:** the build log, `event_bars.py` and R6.
- No paid call was made, and nothing under `forks/` changed.

## Verdict

- **The build is what its records say.** Both reviews confirm the bytes, the units, the gates, the 42 fixtures, the
  paid bars, the ledger and F′ (zero overruns on every fork_2 record).
- **No measured gain.**
  - Both reviews: the replays are +2 rescues in race 49 (in-sample) and level elsewhere.
  - P2 is level with v20 (189 goals each).
  - The playback of saved model responses changes exactly two event baskets (G's two declines) and nothing else.
- **v21 is better defended than v20 on every v20 witness.** All 42 fixtures pass. Five of Codex's approval controls
  now hold where v20 bought, and a failed delivery is now sent again before it counts. But the reviews found defects of three kinds:
  - **New in v21** (its own code):
    - the refusal reader files race wordings under the wrong ground and acts on them, in the model's path too
      (Wesley X1, Codex 2);
    - a failed gate model after a "yes" asks the approval again (Codex 5);
    - "unless" is read backwards (Codex 5);
    - the refused total is used as a price ceiling, which excludes affordable replacements (Codex 3);
    - two cart-repair trade-offs (Codex 4).
  - **Repaired only on some routes:**
    - G keeps a stated limit in the end path only, and the model's path can still buy over it (Codex 1);
    - A1's add-before-remove protects the cart only when the store's refusal is recognised, and race failure shapes
      exist that it does not recognise (Codex 4, with R6's correction below).
  - **Inherited and still open:**
    - a refusal released by a read-only tool call;
    - a write made inside the gate;
    - a failed delivery on the model's branch;
    - the found cart ordered over a known cap under "A never declines the cart it found".
  - **Frequency:** all of this is rare or unobserved in races. Wesley measures `train` meeting a misfiled refusal in 3
    of 720 runs.
- **On submission the reviews differ.**
  - Wesley: safe to submit as is, a better-defended v18.
  - Codex: keep it frozen for comparison and defer.
  - **This session's view: do not submit v21; v18 stays.** It brings no measured gain, and it adds new faults, small
    as they are. A qualification spent on it buys nothing the record can show. The decision is Kevin's as the fork's
    author, and the user's.

## 1. Kevin's Codex review

| Finding | Check here | Verdict |
|---|---|---|
| **1. A stated limit bypassed by retrying checkout.** With `stated_limit = 1200`, a model that asks to check out again pays 1,500 (2 actions: at once; 35 actions: after two line holds) | `budget-Codex.py` re-run, identical. Code: G's guard is in `finish` only; on the model's path the stated limit is a `price_faults` line fault, which `buy_holds` holds at most twice and skips near the end | **Confirmed.** Not a regression (v20 pays 1,500 too, knowing no limit), but **G's protection is on one route only**. The root cause is that the final purchase decision is not made in one place |
| **2. A second reason, or another wording, hides a lower budget.** "no more than 1200" → stock (buys 1,300); "cannot spend more than 1200" → budget up (1,500); "cannot afford the previous 1500. My new budget is 1200." → budget up (1,500); a ceiling below a fifth → price (buys 1,000 over 299). On race wordings, 116 of 198 compound budget-decrease messages led to an over-limit purchase, 0 of 199 single ones | `budget-Codex.py --history` re-run, identical | **Confirmed.** It is the same root cause as Wesley's X1/X2: one ground per refusal, read from word lists in a fixed order, and the largest figure. v20 paid 1,500 in each control, so the over-limit purchases are not new; the misreadings are |
| **3. A price rise disqualifies an affordable replacement.** Held 1,500 under a 1,700 cap rises to 1,800; with a 1,500 or 1,600 replacement v21 still pays 1,800 | the E3 variants in `budget-Codex.py`, identical | **Confirmed.** The refused total (1,500) becomes a ceiling, which excludes the valid replacements, and the found cart is ordered again at the new price. v20 pays 1,800 in all three; v21 misses a gain it was built for |
| **4. Cart repair can confirm a refused write.** A refused addition answered with unchanged lines, an issue code or nothing is taken as done; the old line is removed and the hoodie is bought alone (900). A refused removal answered with lines: 3,400 for three items. A two-slot store: v21 declines where v20 buys 1,900. Two quantity raises that fit apart and not together: v21 declines with 4 actions, buys 3 of 4 units at a 3,500 cap. A3's expectation accepts an unfinished episode | `cart-Codex.py` re-run, identical | **Confirmed.** Mostly inherited: local cart updates are applied unless `_cart_refused` sees an explicit refusal, as in v20. **New in v21:** the two-slot trade-off of add-before-remove, and the per-increment test of A2 (`planned_fits`). **This session's fixture defect:** A3's expectation (section 3) |
| **5. Refusal and delivery state depend on how the question was asked** | `approval-Codex.py` re-run, identical; v20 against v21 on its 21 controls | **Confirmed, in three groups.** **Improved in v21:** "no", a failed delivery via the fallback, a wrapped "no", an explicit veto and "only if below 1000" now hold; a failed delivery is sent again before it counts. **Still open, as in v20:** a read-only call after "no" releases the refusal (`gate` pops it when `said` holds any activity); a failed delivery on the model's branch; a write inside the gate after "yes"; "below 1500" at 1,500. **New in v21:** "unless over 2000" holds and "unless over 1000" buys (the condition test reads "unless" backwards); "yes" then a gate 503 asks twice (the failure fallback uses the stale verdict) |
| Saved-response playback: G changes two over-limit orders into declines and nothing else | not re-run | **Accepted.** It agrees with this session's records, and it corrects one of them (section 4) |
| The event scores need two corrections: the build log overstates G's conversions by three; the event counter used the first task's budget for every line (the raised-price overage is 0, not 1, in each KE6 arm) | the build log's text; `event_bars.py` line 77 | **Confirmed.** Corrections proposed (section 4) |
| **R6 undercounts failed writes:** 53 one-field failure signals in 46 runs, not 11. They include `GONE`, `BEYOND_CAP`, `LIMIT`, `MISSING_ITEM`, `NO_SUCH_ID` and `E77` codes; one finish input changes, with no relative effect | Codex's inventory read; R6 counted `edit_ok`'s three shapes only | **Confirmed.** R6's "none for stock" is wrong (`GONE`). Its magnitude stands: about 0.1% of writes. The replay's `edit_ok` treats these shapes as applied (one cart, no relative effect). Correction proposed |
| The replay instrument corrects v20's race-54 error; both build-time regressions are repaired; the replay gain is narrow; D′ and F′ correct | not re-run | **Accepted.** Same as Wesley's X5 and X6 |

## 2. Wesley's review

| Finding | Check here | Verdict |
|---|---|---|
| The build is the log's (bytes, units, gates, fixtures, the 38 checks equal on v20 and v21, the paid bars, the ledger) | the same records | **Accepted** |
| **X1.** The refusal reader misfiles race wordings: "gone and got cheaper" → stock, and the line is marked sold out; "daft to fuss over sheet type" → price; "no more" → stock. 53 of 1,458 race refusals misfiled; the reading acts in the model's path too (`carry_out` → a sold-out mark → `buy_holds`) | his five witnesses re-run on the fixture store, identical; code read | **Confirmed. A fault of this build.** The reader was fitted to races 51-54's templates, which the root-cause rule forbids. In v20 no shopper wording marked a line sold out |
| **X2.** G reads a stated limit in the replica's shape: in races 51-54 all 32 refusals with a figure below the cart came with a second message, and v21 read the limit in 1 of them | his `budget_figures.out` read; Codex's finding 2 measures the same from another side | **Confirmed.** G is right where it acts and nearly inert in races |
| **X3.** The event cells refuse in one shape (one message, one ground, a limit of four fifths), while 31% of race refusals carry two or three messages and 92% of budget figures leave the cart within them | the replica's code (this session wrote it) | **Accepted.** A limit of the instrument, beside the fork_3 session's three |
| **X4.** veto2 holds none of the 185 race approval replies, but 24 other race templates (confusion with "hold on", no preference with "instead", stated requirements); `{"error": "budget_exceeded"}` would read as an undelivered approval | code read: `reply_holds` and `note_reply` | **Confirmed as a risk** the record has not met. The permanence is v21's (C1); the templates' words are partly inherited from `HOLD_REPLY` |
| **X5.** F′ is safe on every recorded call | the same as this session's records | **Confirmed** |
| **X6.** The race replays are in-sample now; race 55 is the first fair test | the build's two defects were found and repaired on these races | **Accepted** |
| **X7.** B3 builds and sorts every combination first: 0.16 s at 6 items, 25 s and 750 MB at 11 | code read: `itertools.product` materialised and sorted | **Confirmed, latent** (races 49-54: at most 7 lines) |
| Section 5: corrections to his v20 review (race 53's levels, his readings of A and C) | | **Noted** |
| Section 6: v21 safe to submit; repair X1 next; the next gain is elsewhere | | **The repair and the next-gain point accepted. "Safe to submit" not followed** (Verdict) |

## 3. What this session's build got wrong

1. **The refusal reader** (B2, G) reads one ground per refusal from word lists fitted to races 51-54. It acts on
   that reading as hard state, a sold-out mark, in the model's path too. This was a template fit that the root-cause
   rule forbids, and the build's fixtures used the replica's one-message wordings only.
2. **G's guard lives in `finish` only.** Everywhere else the stated limit is an advisory line hold.
3. **A1's add-before-remove assumes the store's refusal is recognised.** `_cart_refused` misses list-shaped and
   code-shaped race failures, so the partial order of v20's review stays reachable.
4. **A3's registered expectation accepted an unfinished episode.** "Not bought" passed, though the agent tried to pay
   2,400 under a 2,000 cap twice. A completed correct order or an explicit decline should have been required.
5. **Smaller items:**
   - `reply_holds`' condition test confuses strict and inclusive bounds, and reads "unless" backwards;
   - C1's failure fallback uses the stale verdict;
   - the refused total serves as a price ceiling;
   - quantity fixes are planned one at a time.
6. **Records:**
   - the build log overstated G's conversions;
   - `event_bars.py` attributed budgets per basket rather than per line;
   - R6 counted three refusal shapes only.

## 4. Record corrections (for the user's approval)

1. **Build log, stage G.** "Five baskets with a stated limit now decline instead of ordering over it" → two baskets
   that ordered over the stated limit at stage f now decline. The other three budget-down baskets declined at both
   stages. Codex's playback of the same model responses shows exactly those two change.
2. **Build log and `event_bars.out`.** The "raised line over the budget" counts (1 in each KE6 arm) used the first
   task's budget for every line. With each line's own task budget the count is 0 in each arm (Codex's recount). A note
   goes in the build log; the script is corrected in the next instrument round.
3. **The phase R record and the v21 plan, R6.** "11 of 54,259 refused, all `invalid_arguments`; none for stock" → 53
   failure signals in 46 runs: 11 counted by the instrument, 20 by the frozen predicate. They include stock (`GONE`),
   caps (`BEYOND_CAP`, `LIMIT`) and unknown ids; still about 0.1% of writes.
4. **Build log, fixtures.** A note that A3's registered expectation accepted an unfinished episode.
5. **Build log status.** "Not submitted; the reviews advise against submission (Codex) or call it safe (Wesley); the
   builder recommends keeping v18."

No version file or version record changes.

**Decision.** The user approved all five (translated: "I approve the record corrections"). They are applied, marked
"corrected after the reviews"; the README row's status says "reviewed" accordingly.

## 5. For the next version

In order:
1. **One final purchase check at the store boundary, on every route** (the model's checkout, the proven order, the
   forced buy, a retry). It covers the actual quantities, the total against every known cap (the request's and any
   stated limit), a required approval and a standing refusal.
   - **This needs the user's decision on A's principle.** "Never decline the found cart" orders a found cart over a
     known cap (Codex 4's permissive A3 case). "Never order over a known cap" declines it.
2. **Refusal reading by message:**
   - every ground a refusal carries;
   - a sold-out mark only from the store's evidence (a stock field re-read, or a refusal naming the line);
   - a drop or a price fall never refuses the found basket;
   - a stated limit read per clause, with negation and old and new amounts;
   - a price re-read in place of the refused-total ceiling.
   - Registered fixtures from race wordings, compound refusals first.
3. **Cart writes:**
   - recognise the race failure shapes (Codex's inventory);
   - reconcile the returned cart lines before committing local state, and read back when a reply is ambiguous;
   - plan quantity changes as a batch;
   - order the edits by the store's capacity, or read back.
4. **Approval state:**
   - the delivered decision kept apart from the tool log, tied to the basket;
   - only a delivered, relevant reply releases a refusal;
   - the delivery check on the model's branch too;
   - gate tools read-only, or approval invalidated by any write;
   - the condition test's bounds and "unless" corrected;
   - the failure fallback recomputing due steps from confirmed evidence;
   - `budget_exceeded` not read as a failed delivery.
5. **Instruments:**
   - the replica's `checkout_events` with mixed grounds and race figures (a shared change, under the protocol);
   - `event_bars.py` budgets per line;
   - R6 re-counted;
   - A3's expectation tightened;
   - B3 enumerated lazily.
6. **Before any of it: the early-decline analysis** (Wesley's last point, free). It may outweigh everything above.
