# Assessment of the fork_3 v6 plan reviews (Kevin's Codex review, Wesley's review), by Anthony's builder session

**Written.** December 15, 2026, on the user's instruction (translated): "The v6 plan was reviewed and shortcomings
were found. Check Kevin's and Wesley's reviews."

**What was assessed.**
- **Kevin's Codex review**: [`review-Codex.md`](../review-fork3-v6-plan-codex-2026-12-15/review-Codex.md), with
  `probes-Codex.py` and `history-Codex.py` and their outputs, as committed in `c9af3210c`.
- **Wesley's review**: [`review.md`](../review-fork3-v6-plan-wesley-2026-12-15/review.md), with its scripts and
  outputs, as committed in `241cf4379`. His findings carry ids M1-M6.
- **The reviewed draft**: [`update-plan-agent-v6-2026-12-15.md`](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md)
  and its [cause analysis](../../forks/fork_3/analysis/v6-prep/root-causes-v5-defects.md), both at `c9a4c000e`.

**How** (AGENTS.md, "Review assessment").
- **Kevin's two scripts** were re-run on the frozen v5: **both outputs byte-identical**.
- **Wesley's four scripts** were re-run on the same race folders: `checkout_refusals` on races 53 and 54,
  `several_line_semantics` and `write_answer_semantics`. **All identical.**
- **Each claim about the draft** was checked against its text. Each claim about v5 was checked against the code:
  - `_v21_list_cart` (line 535) and `_v21_qty_guard` (line 593);
  - the gate's tool list and store calls (lines 8132, 8186);
  - `unproven` (line 8159);
  - `checks_v5.py` line 82;
  - v4's fixture at line 198;
  - the race-55 registration's stop rules;
  - fork_2's R3 output.
- No paid call was made. Both reviews are unchanged.

## In brief

- **No finding is rejected.** The draft's C1-C3 stand, but it has real gaps. Most findings are confirmed; four are
  partially supported in scope (Wesley's "complete on the defect side", M4, M5, M6).
- **The main gap is at checkout** (Kevin's P1). Each change can see a problem while the agent still orders the wrong
  cart. All four of his controlled cases reproduce on v5:
  - **wrong counts ordered.** `count_fixes` finds the wrong count, but the quantity guard returns early for a
    single-line tool. v5 orders cups 1 and cups 3 for a request of 2;
  - **no hold, no approval.** With approval required and a first answer of "I need more time to decide", v5 orders.
    The draft left that path unchanged;
  - **the gate writes the cart.** The gate model set the cup count to 2 after approval of 1. v5 bought 2 and recorded
    1. The gate is a cart writer the draft did not list;
  - **an excluded item already held.** v5 buys the held multipack. C3 changed only acceptance.
- **Three acceptance rules in the draft were wrong:**
  - **matching "any value equal to the expected count"** would confirm `{qty: 1, stock: 2}` for a target of 2. v5
    rightly refuses it;
  - **"permutation invariance"** is false for requests that repeat an id: 1,292 race writes, where the last row wins;
  - **"≥ 27 of 29 singles"** conflicts with the draft's own count rule, since 3 of the 29 say 12 or 24 pieces. Also,
    "accept only when nothing is shared" would turn the existing right accept of `3 pin` against "not 2 pin" into
    unknown.
- **The race check was gameable and mis-specified:**
  - "0 refused" can be met by answering unknown;
  - "other" was not barred;
  - race bodies carry no schemas, so the harness must infer each tool's semantics (Wesley M3; Kevin);
  - **the denominator was wrong.** 40,814 is all additions: 40,805 store-taken plus 9 failures. The error is in my
    v5 assessment, the cause analysis, the fork README, the v5 ledger note and the draft. Each now carries a dated
    correction.
- **The order of work had three gaps:**
  - J5 would test base v6 while JC3 could then select v6c (Kevin);
  - v5's binding bar "no order after a refused write or standing refusal" was dropped (Kevin);
  - race 55's stop rules (R3, R4, R9, R12) were not scheduled before v6's upload (Wesley M2).
- **Wesley verified C1's foundation.** Every several-line cart tool of races 50-54 **replaces** the cart (seven
  measured, two by their totals; 0 merges). So `note_cart`'s whole-cart model is right in every world seen.
- **The draft is revised accordingly**
  ([revision](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md), section "Revision after the plan reviews"). It
  is still a draft for the user's approval.

## 1. Kevin's Codex review

| # | Finding | Rating | Assessment |
|---|---|---|---|
| K1 | **Make the final order depend on verified state.** Four controlled cases on v5 order the wrong cart. Add one last check shared by every buy path | **Confirmed** | `probes-Codex` identical: (a) `count_fixes` reports `[C200, 1, 2]` and `[C200, 3, 2]`, then `finish` orders 1 and 3 cups. `_v21_qty_guard` (line 593) returns early because `_v21_list_cart` (line 535) is false for a single-line tool. (b) "First reply PENDING": no hold, approval `done: false`, order. (c) "Gate mutation True": `set_qty` by the gate, bought C200 ×2, recorded ×1. (d) A held multipack: `states_needs` false, `_v16_fit` None, order. **The draft relied on repair after "other" and on per-change gates; neither stops these.** A shared final check at the buy tool's choke point (`act`, line 5399) is adopted as **C0** |
| K2a | **A recorded difference can survive to purchase.** Assert the purchased map on all paths; for a known correct cart require an order | **Confirmed** | Case (a) above. The positive-control requirement is accepted: "decline in every doubtful case" would hide lost purchases |
| K2b | **An unknown write needs a settlement rule.** Keep confirmed counts apart from pending intent; when an unresolved change can affect what is bought, stop without ordering. A malformed id must not replace the cart or its last view | **Confirmed (design gap, by construction)** | The draft's "record as written, never re-add" orders short in a store that answered `{}` and did nothing. That follows by construction; nothing was measured on v6. I had departed from Kevin's v5 advice on purpose, citing 2 of 40,814 additions that needed a read. On reflection, the rarity cuts both ways: the decline costs little, while an unverified order breaks AGENTS.md's recovery rule ("do not purchase using stale stock"). **Adopted.** The malformed-id point matches V2: `note_cart` must not run, so `cart_at` is not moved |
| K2c | **Conflicting numbers need priority rules.** v5 rejects `{qty: 1, stock: 2}` and `{qty: 1, requested: 2}` for a target of 2; the draft would confirm both | **Confirmed** | `probes-Codex`: v5 `taken False` for both. The draft's rule (draft lines 43-49) left out only price words and price-equal values, so `stock` or `requested` equal to 2 would confirm. **Revised:** metadata and intent keys are excluded (`stock`, `left`, `avail`, `limit`, `max`, `min`, `requested`, `wanted`, `target`); a held count is read only when exactly one candidate remains; otherwise unknown |
| K2d | **One writer is missing: the gate** | **Confirmed** | Line 8132 offers every non-ending tool to the gate model. Line 8186 sends its call with `act` and `absorb`, with no receipt check and no `note_cart`. Case (c) |
| K3 | **C2: require proof even before the first hold.** Match every due step, not only those the model returns; tie the approval to the current cart after its latest change | **Confirmed** | Case (b). `unproven` (line 8159) iterates only `shown`, the steps the model returned, so an omitted step leaves it empty. **Revised:** approval steps are classified from the process itself; the no-hold path is covered; a stated-total duty keeps its own rule |
| K4a | **C3's 27-of-29 bar conflicts with its own count rule** (3 singles say 24 or 12 pieces) | **Confirmed** | `probes-Codex`: 29 singles, 20 with no size, and sizes `24 pieces` (`p-674f0aeb5015`) and `12 pieces` (`p-895d4bb366d9`, `p-a528611ac181`) beside pack type "single". At most 26 can pass. **Revised:** the three are labelled apart; a floor is set on the other 26 |
| K4b | **`3 pin` against "not 2 pin" shares a word**; count words must not read mass or volume | **Confirmed** | `checks_v5.py` line 82 expects True. Under "nothing shared", `pin` is shared → unknown. **Revised:** numbers with the same unit word are compared as numbers; the count rule applies to item counts only (pieces, pack, count, ct, pcs), not g, kg, ml, l, oz, lb |
| K4c | **Existing carts**: test the order with an empty cart, an unrelated held item, a held excluded item and a held valid control | **Confirmed** | Case (d); covered by C0 |
| K5.1 | **The denominator**: 40,814 = 40,805 positive + 9 failures. The two extra views followed failures. Freeze the harness choice; never credit an intervening write | **Confirmed** | `history-Codex` identical. My error: the v5 assessment, the cause analysis, the fork README, the ledger note and the draft wrote "1,542 of 40,814 store-taken". Dated corrections added. Wesley's v5 table (39,263 + 1,542 = 40,805; 4 + 5 = 9) agrees |
| K5.2 | **Permutation invariance only for equivalent requests.** 1,292 writes repeat an id with conflicting counts; all receipts match the last row | **Confirmed** | `history-Codex`: race 50 `stashToCart` 347 and race 53 `SetToCart` 945, all "matches last", all "reverse changes target". `note_cart`'s whole branch keeps the last row (line 11032). **Revised** |
| K5.3 | **Carry state across calls** for removals: 20 of the 32 partial removals state units, 12 omit them | **Confirmed** | `history-Codex`: `('partial', 'stated'): 20`, `('partial', 'omitted'): 12`. Wesley's v5 note that its filter skipped the 12 agrees |
| K5.4 | **Require positive outcomes**: "taken" with the exact local map for all 9,861 unique exact controls; the 9 failures without false confirmation through the order | **Confirmed** | The draft's bar ("0 refused") can be met by unknown. **Revised** |
| K6a | **Fix old assertions before the build.** v4's fixture at line 198 expects a removal taken while the answer still holds the line; a string verdict is truthy | **Confirmed** | Line 198: removal of B100 answered `{'lines': [{'sku': 'B100', 'qty': 1}]}`, expected taken. I had called its failure on v5 "intended" without correcting the expectation. `check` takes a lambda's truth, so `'refused'` would pass. **Revised:** a v6 adapter with explicit expected verdicts; historical files kept |
| K6b | **If O1 is selected, run JC3 before J5**, and freeze only the tested bytes | **Confirmed** | In the draft's order, a v6c selected by JC3 would be frozen without J5. **Revised** |
| K6c | **Keep checkout safety binding** (v5's "no order after a refused write or a standing refusal") | **Confirmed** | v5's J3 + J4 had it (build log, J3 + J4 bars); the draft's J5 dropped it. **Restored**, with the new direct cases |
| K7a | **J5 cannot see a group collapse**: 91 + 12 + 4; losing all 4 long baskets still gives 103 | **Confirmed** | Arithmetic from v5's split. **Revised:** groups reported paired; a collapse holds the freeze until traced |
| K7b | **JC3's pooled bar** needs a fresh gain of 4.80; a new-seed pass drop can hide in the pool | **Confirmed** | The prior gain is 3.20, so 8 − 3.20 = 4.80. His example (z −2.19 on seeds 4-7, −0.27 pooled) shows why seeds 4-7 need their own pass check. **Revised** |
| K7c | **Keep the K4-K5 analysis on the work list now** | **Accepted** | It was "can run beside"; now scheduled |
| K7d | **Race readout**: internal verdicts are inferred from public bodies; extend R12 to changed carts; keep v5's R13 triggers apart from v6's outcomes; check race 55's validator stops before staging | **Confirmed** | **Revised**; the last point is Wesley's M2 too |
| K7e | **Staging**: the full fork checks of AGENTS.md (rule 1 source public, rule 2 every unpublished candidate), size after each change, and combined agent + validator projections | **Confirmed (plan text)** | The draft named only binding check 2. v5's ledger ran them all (sections 4-5), so this is a gap in the plan's wording, not in practice. **Revised** |

## 2. Wesley's review

| # | Finding | Rating | Assessment |
|---|---|---|---|
| 1 | **The plan is complete on the defect side**: every confirmed v5 finding has a change and a binding test | **Partially supported** | The mapping table is right. But the acceptance tests do not cover the checkout paths Kevin's K1 cases reach. So the plan was not complete for those findings' consequences |
| 2 | **C1's foundation holds**: every several-line cart tool of races 50-54 replaces the cart (seven measured, two by their totals; 0 merges) | **Confirmed** | `several_line_semantics` and `write_answer_semantics` identical. This is the evidence the race-check harness needs for those tools (M3) |
| M1 | **Refused checkouts are not tested.** 10.5%, 15.6%, 8.5% and 14.0% of checking-out runs in races 51-54. In race 54, v0 passed 8 of 16 refused runs against XING v2's 11 of 16 | **Confirmed (gap); effect unmeasured** | fork_2's `r3_checkout_events.out` gives the rates. `checkout_refusals` on race 54 is identical. v6 changes the checkout path, and the v5 plan promised a `checkout_events` cell. The race-54 comparison is one race and small numbers, as he says. **Adopted:** offline fixtures on fork_2's fixture store (`refusal_shape='race'`, imported unedited) are binding; one paid `checkout_events` cell with fork_2's B1-B3 bars is proposed |
| M2 | **Only R13 runs before v6's upload**, though v5's registration makes R4 > 0 a stop and R12 and R3 ≤ −6 a trace-first | **Confirmed** | Registration lines 30-39. **Revised:** R3, R4, R9, R12 and R13 run before staging, and a stop rule holds the upload |
| M3 | **C1's race check is under-specified**: race bodies carry no schemas, so semantics must be inferred; "other" also stops a path and needs a bar | **Confirmed** | The bodies hold `tool_name`, `args` and `observation`, no schemas. Section 2 above supplies several-line semantics; single-line set against add needs the same inference from views. **Revised:** 0 "other" on store-taken writes whose answer shows the request; per-tool totals of all four verdicts |
| M4 | **C2's opposite error**: a real "yes" the gate model does not prove now declines | **Partially supported** | It follows from C2's design, and v5 could not make it. Its frequency is unmeasured. **Adopted:** a readout line; an offline check of C2's proof on real approval replies (fork_2's `r2_replies.txt`: shopper replies to approval-like messages in races 49-53, labelled yes or unresolved); the paid gate replay stays optional |
| M5 | **Long baskets' levers are not named** (heavy calls at many goals; early declines) | **Partially supported** | A scope note. His figures come from earlier analyses and were not re-measured here. **Adopted** in "Not in v6", with race 55's R11 as the trigger for v7 |
| M6 | **Request the several-line replica variant now** | **Partially supported** | Without it, J5 again has no several-line receipt (P4), and the offline race check covers C1 only on recorded writes. It does not block v6. **Adopted:** a request note is drafted for the replica's maintainer, to send on the user's approval; J5's reading says "offline only" |
| S1 | **O1 should be the default** | **Accepted as a recommendation** | The interview is the largest lever. The plan now recommends O1; the user decides |
| S2 | **Name the headroom check** | **Accepted** | Both the key's limit and the shared account's credit are read before any paid step |
| S3 | **R13 needs v6's four verdicts** | **Accepted** | A v6 copy of the R13 harness takes C1's verdict function |

## 3. Corrections to my records

All are dated and keep the original text:
- [`assessment-anthony-fork_3-v5-reviews.md`](assessment-anthony-fork_3-v5-reviews.md): "1,542 of 40,814
  store-taken" → 1,542 of the 40,805 store-taken additions (40,814 additions in all).
- [`root-causes-v5-defects.md`](../../forks/fork_3/analysis/v6-prep/root-causes-v5-defects.md): the same; and the
  claim that `count_fixes` and `_v21_qty_guard` "correct the cart before the checkout". The guard runs only for list
  tools, and v5 orders known wrong counts on single-line tools (Kevin's case a).
- [`forks/fork_3/README.md`](../../forks/fork_3/README.md) and the
  [v5 ledger](../submissions/fork3-v5-ridge-hot1-2026-12-15/README.md): the denominator.
- [v5's build log](../../forks/fork_3/build-log-agent-v5.md): v4's fixture at line 198 had a wrong expectation; "23
  of 24, the one that fails is intended" stands only in that sense.
