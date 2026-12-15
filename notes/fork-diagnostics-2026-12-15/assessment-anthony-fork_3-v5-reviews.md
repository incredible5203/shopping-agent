# Assessment of the fork_3 v5 reviews (Kevin's Codex review, Wesley's review), by Anthony's builder session

**Written.** December 15, 2026, about 13:40 UTC, on the user's instruction (translated): "Assess the two v5 reviews."

**What was assessed.**
- **Kevin's Codex review**: [`review-Codex.md`](../review-fork3-v5-codex-2026-12-15/review-Codex.md), with its
  reproduction guide, scripts and outputs, as committed in `8b25e5b70` (review SHA-256 `f97042c393d36f0b…`).
- **Wesley's review**: [`review.md`](../review-fork3-v5-wesley-2026-12-15/review.md), with its scripts and outputs, as
  committed in `3571de7b7` (SHA-256 `9c16ae5fe93d331e…`), and his R13 addendum to the race-55 registration
  (`f812b5fd3`). His findings carry ids V1-V6.
- The reviewed version: [`forks/fork_3/agent_v5.py`](../../forks/fork_3/agent_v5.py), 890,562 bytes, `e0358796…`. It
  is `me` v2 on ridge/hot1 and is racing in race 55.

**How** (AGENTS.md, "Review assessment"): each claim was checked against the frozen bytes, the reachable code and the
recorded runs.
- **Kevin.** Every command in his reproduction guide was re-run on the frozen file:
  - the four controlled probes (`receipts`, `retry`, `approval`, `exclusions`) and `checks`;
  - the full checks (`checks --runs`, `outcomes`, `history`, `playback` 4 and 5).
  - **All nine outputs are byte-identical to the review's.**
- **Wesley.** Five scripts were re-run on the frozen file and the same race bodies: `whole_cart_probe`,
  `exclusion_lost`, `receipt_on_races`, `whole_cart_incidence` and `answer_forms`. `thinking_share` was re-run on v5's
  runs. `r13_readout` was dry-run on race 53.
  - **All are identical to the review's outputs.** The only differences are the path labels and, in `answer_forms`,
    the order of the races given on the command line (identical as sorted lines).
- **Independently of both reviews' scripts.** v5's `_shuns_ok` and `Cairn.cart_took` were called directly with
  minimal inputs; the results are below. The code was read at the lines both reviews cite.
- No paid call was made. Both reviews and the registration are unchanged.

## In brief

- **No finding is rejected.** Most are confirmed. A few are partially supported: their mechanism is right, but either
  their effect is not measured or the plan meant it that way. One case is unresolved.
- **The main finding is a new defect of A2′, which both reviews found on their own** (Kevin P1-1, Wesley V1).
  - v5's receipt check compares every line of a several-line cart write with a single number: the first count in the
    arguments.
  - So it refuses a correct cart write when a later line's count is below the first. In races 50-54 that is 1,542 of
    40,814 store-taken additions, in five world tools.
  - In the other line order, it takes a short cart.
  - v4 compared no counts, so the false refusal is new in v5.
- **Four other purchase defects are confirmed:**
  - **a repeated uncertain addition** (Kevin P1-2): the rescue adds a second unit after an unclear answer, and v5 buys
    two for a request of one;
  - **a cleared refusal** (Kevin P1-3; Wesley's A1′ gap 3): any gate step followed by "no call" clears the hold, so
    "I need more time" or a stock check is enough to order;
  - **hyphens and compounds** (Kevin P1-4): `excluding multi-packs` accepts every multipack, and `excluding short
    sleeved` buys a short sleeve;
  - **counts read from the wrong key** (Wesley V4): a price named `amount` is read as the count, which hides V1 in one
    race-52 world, and a removal of some units is read as refused.
- **My build had two errors.**
  - **A false pass.** The build check "acknowledged one of two" asserted only that v5 wrote twice. Its own recorded
    trace shows v5 **bought one of two**. The 69 of 69 should have read 68 of 69.
  - **A registered check that was never run.** The plan registered the race check of A2′ (expected: 9 refusals
    refused, the other 40,805 writes taken). It was not run before the freeze. Run now, it would have shown V1 at once.
- **For race 55.** v5 cannot be replaced before about 05:46 UTC on December 16, and nothing here calls for a change
  to the race. Exposure to V1 depends on race 55's worlds.
  - In races 50, 51 and 53, a world with a several-line cart tool that answers with the lines' counts was present.
  - Wesley's R13 addendum, already registered before any race-55 result, counts the triggers. I dry-ran it.
- **For v6** (section 4): first, A2′ per line, together with V4, the removals of some units and V2. Then the uncertain
  write, A1′'s approval, and B′'s normalisation. The race check becomes a binding gate before the freeze.

## 1. Direct checks (independent of the reviews' scripts)

A minimal stand-in object (known listings `B100`, `C200`; no cart view) and the module's own functions:

| Input | v5 returns | Reading |
|---|---|---|
| `_shuns_ok({'pack_type': 'multipack'}, 'pack type: excluding multipacks')` | `False` | excluded, as meant |
| the same listing, `'pack type: excluding multi-packs'` | **`True`** | the excluded pack is accepted |
| `{'pack_type': 'multi-pack'}`, `'pack type: excluding multipacks'` | **`True`** | the reverse spelling also passes |
| `{'sleeve': 'short sleeve'}`, `'sleeve: not short'` | `False` | excluded |
| `{'sleeve': 'short sleeve'}`, `'sleeve: excluding short sleeved'` | **`True`** | `sleeved` ≠ `sleeve`: accepted |
| `{'bag closure': 'none'}`, `'bag closure: not zipper'` | `None` | the placeholder rule; one of Wesley's 3 lost right accepts |
| write (bowl ×2, cup ×1), answer lists exactly that | **`False`** | V1: a correct cart refused |
| write (cup ×1, bowl ×2), the same answer | `True` | the same cart, other order: taken |
| write (bowl ×1, cup ×2), answer holds cup ×1 | **`True`** | a short cart taken |
| write of an unknown id, answer `{"issue_text": "not found"}` | **`True`** | V2: taken at once |
| write qty 3, answer line `{qty 1, amount 12}` | `False` | the count key comes first: right |
| write qty 3, answer line `{amount 12}` (a price) | **`True`** | V4: the price read as the count |
| removal of 1 (schema enum `add`/`remove`), line left at 2 | **`False`** | V4: a partial removal read as refused |
| removal, line gone | `True` | right |

The code agrees with both reviews:
- `want` is the first positive integer in the flattened arguments (line 8795).
- The count regex includes `amount` (line 8804).
- `if not named: return True` (line 8817).
- When lines exist, each named listing must hold at least `want`; for a removal its line must be gone (line 8820).
- In the gate, `approved = bool(said[1 if stated else 0:])` on a "no call" answer (line 8168). `said` collects
  shopper Q&A and store results alike.

## 2. Kevin's Codex review

| # | Finding | Rating | Assessment |
|---|---|---|---|
| P1-1 | **The first item's quantity decides the whole basket.** 1,541 of 5,031 exact mixed-count writes are refused, and 1,542 of the 40,814 broad positives. A short order passes in one ordering. v5 catches 7 of the 9 known refusals; the other 2 are taken because they name no known listing | **Confirmed** | Reproduced byte-identical (`receipts`, `history`). Also confirmed directly (section 1). Sorting the requests removes every exact rejection, so the cause is the first count alone. Same defect as Wesley V1. The 7-of-9 and Wesley's 5-of-9 count the same 9 cases: Kevin's stand-in has no cart read, while Wesley's reads the next recorded cart (section 3, V2). His sub-claim "the planned race check fails on the frozen code" is also confirmed. The build did not run that check (section 5) |
| P1-2 | **An uncertain addition can be repeated, and a short order passes the build test.** With `{"status":"Cart updated."}` and no cart view, the strict rescue adds a second cup and v5 buys two. With a readable cart, v5 buys one. A generic flag after a capped retry buys one of two | **Confirmed** | Reproduced byte-identical (`retry`). **The false pass is mine.** In [`checks_v5.py`](../../forks/fork_3/analysis/v5-build/checks_v5.py) the case asserts only `len(writes) >= 2`. The recorded v5 trace ([`cart.jsonl`](../../forks/fork_3/analysis/v5-build/out/probes/cart.jsonl)) shows writes `C200 ×2` twice, recorded `C200: 2`, and **bought `C200: 1`**. "Cart updated." is not a whole status word, so A2′ cannot take it, and the rescue then writes again. How often a race store answers this way, with no cart view, is not measured |
| P1-3 | **A stock check or undecided reply can clear an explicit refusal.** After "No", both "I need more time to decide" and a read-only inventory check lead to an order | **Confirmed** | Reproduced byte-identical (`approval`, unmodified `agent_main`). The cause is line 8168. Not a regression: v4 also buys in both cases. A1′'s single-refusal path is sound (No → declines; No, No → declines; No, then Yes → orders). Same as Wesley's A1′ gap 3 |
| P1-4 | **A hyphen changes whether the agent buys an excluded pack.** `excluding multi-packs` accepts 41 of 41 multipacks. `excluding short sleeved` buys a short sleeve. In the empty-cart path this is new against v4 | **Confirmed** | Reproduced byte-identical (`exclusions`) and directly (section 1). The reverse spelling fails too. The cause has two parts: `_words` splits `multi-packs`, then `_shuns_ok` drops the field's own word `pack`, leaving `multi`. The empty-cart regression is real: `_v16_fit` now asks `_shuns_ok` first and skips v4's plain-value check, which declined both. **The scope note is accepted.** My build log's "0 of 755" holds only under the content-word-overlap label of Wesley's script. A six-pack is a multipack by meaning, which that label cannot see |
| P2-1 | **The reader reports no opportunity counts.** Attempted, rejected and ambiguous receipts, several-line tools, real approval challenges and resolved exclusions | **Confirmed** | [`judge34_read_v5.py`](../../forks/fork_3/analysis/v5-build/judge34_read_v5.py) reports only orders after selected failure keys and holds. As in v4, the "no order after a refused write or gate" bars passed with no opportunity. Kevin's playback supplies the counts: 241 receipt checks in 145 episodes, all one-line and all taken; 0 gate prompts in 1,998 requests; 758 exclusion calls, all unknown. **v5's judges therefore exercised none of B′, A1′ or A2′'s failure paths** |
| P2-2 | **The ceiling bar was read against the bill, not the registered estimate** | **Confirmed** | The reader compares the excess with the last call's `cost`. The registered bar names the estimate. Outcome unchanged: K5 `t-6fd2a792df…` exceeded by $0.0031425, against an estimate of $0.0188 and a bill of $0.0225006 |
| — | **Measured results.** Outcomes v0 110, v4 108, v5 107 of 153. Cross-replay identical 153/153 in both directions. Single tasks judged on both v0 and v5: 90 and 89 | **Confirmed** | `outcomes`, `playback` 4 and 5 identical. The "earlier 89 and 88" that Kevin corrects is not in my records. His recount stands |
| — | **Remaining performance constraint.** 2 of 14 hidden requirements disclosed in K4-K5 in each version. Hidden-need goals pass 8 of 26, against 72 of 76 for the others | **Confirmed as measured** | From `outcomes`. As Kevin says, the groups hold different tasks, so this does not estimate an effect. It agrees with JC2 and with the race data that the interview's reach is the main gap (section 4) |

## 3. Wesley's review

| # | Finding | Rating | Assessment |
|---|---|---|---|
| 1 | **Identity.** 12 units changed, 1 added, 8 removed, 6 constants removed. The removed interview code was unreachable | **Confirmed** | Matches the build record ([`make_v5.out`](../../forks/fork_3/analysis/v5-build/out/make_v5.out)) and the gate's reachability check |
| 2 | **The judges reproduce:** 107 of 153 against v4's 108 | **Confirmed** | Also Kevin's independent recount |
| 3 | **B′ fixes W1 and W2 on his checks.** False accepts 162 → 0. The 12 lost accepts: 9 placeholders (intended) and 3 "bag closure: none" right accepts | **Confirmed, as scoped** | `exclusion_lost` identical. The direct check returns `None` for "bag closure: none". The claim is limited to his wordings and his label. Kevin's P1-4 shows wordings outside them that B′ still accepts |
| V1 | **Several-line writes with a smaller count after the first are refused.** 1,542 of 40,814, in five world tools. Incidence: 28, 37, 20, 15 and 9 tasks of 90 offered the shape. The answer's form decides. On v5's own code: a correct cart is refused in one order, the first checkout is turned away once, and the wrap-up declines when the larger count comes first | **Confirmed** | `receipt_on_races`, `whole_cart_incidence`, `answer_forms` and `whole_cart_probe` are identical. Also confirmed directly. Same defect as Kevin P1-1. **"Why the build did not catch it" is right on all three counts:** the registered race check was not run (section 5); the replica has no such tool; the one-count rule is A2′'s own |
| V1 (cost) | **What V1 costs in a race:** a stale cart view, a turned-away checkout, and a decline of a correct cart; an additive tool might double | **Partially supported** | The path is traced through the real code (`whole_cart_probe`). The frequency in a race is not measured, and Wesley says so. The doubling on an additive several-line tool is untested. R13a measures it in race 55 |
| V2 | **Two of W3's four refusals are still taken at once** (no known listing). A third is taken after a cart read, harmlessly. The fourth (E65) is not verified | **Confirmed** (two cases) / **unresolved** (E65) | Directly confirmed: an unknown id with a refusal answer returns `True`. For E65, the body does not show what a live read right after the refusal would return. Wesley marks it as not verified himself |
| V4 | **Counts read from the wrong place.** (a) `amount`, a unit price, is read as the count: in race 52's `hold_item` (2,321 of 2,321 answers satisfy price × count = total) and in a race-54 `my_items`. This masks V1 on 541 writes. (b) 32 removals of some units in a race-53 world, all taken by the store, are read as refused | **Confirmed** | Both are confirmed directly (section 1) and in `answer_forms` part 2 (identical). **His caution is accepted:** fixing (a) alone would expose `hold_item`'s 541 writes to V1. (a) and V1 must be fixed together |
| A1′ gap 1 | **The hold lapses as soon as the cart's signature changes** | **Partially supported** | This is the plan's design: a refusal is kept "for the cart it refused". A changed cart goes back to the gate's usual rule. The gap is real only in that the plan's "the gate approves the new cart" rests on the gate model asking again. Nothing enforces it |
| A1′ gap 2 | **The signature is v5's view of the cart, which V1 can leave stale** | **Partially supported** | The mechanism is right by reading: `_cart_sig` uses `held_units`, and a refused write is not noted. It is a consequence of V1 and V4, not reproduced as a hold error, and it goes away with their fix |
| A1′ gap 3 | **Approval is "any step, then no call"** | **Confirmed** | Line 8168. Reproduced as Kevin P1-3 |
| V3 | **R4 is not decided, rather than out.** Thinking is a median 32-38% of a long turn's cost (v5: 33%). The replay compared effort low and thinking off without a control, so 35% and 32% agreement cannot be read as worse decisions | **Partially supported** | `thinking_share` on v5's runs is identical. **The evidential point is right:** the v5-prep README already records that no control was run. So the replay does not show that R4 decides worse. **The decision stands, however.** The bar was fixed before the replay, and the registration said the control "does not change the bar". So R4 was correctly left out of v5 by its registered rule. My build log's "R4 out by its replay" now carries a dated note that the reason is the bar, not a shown harm. His W4 self-corrections (the cost share; the bound) are his own and are noted |
| 9 | **JC2 keeps C out** (+3.20 against 4). Passes lean to C (z +0.64). More seeds are warranted | **Confirmed** | This is my own JC2 reading. I agree that a test with more seeds belongs in the next plan |
| V5 | **R13 sharpened** (R13a V1 triggers, R13b removals of some units, R13c writes masked by V4), registered as a dated addendum before any race-55 result | **Confirmed, adopted** | The addendum is in the registration (`f812b5fd3`). It was added by Wesley's session on the user's instruction, before any race-55 result. My dry run on race 53 is identical to his. R13 runs with the rest of the readout once race 55's bodies are public |
| V6 | **Next-version order:** (1) A2′ per line with the right count; (2) unknown when nothing known is named; (3) A1′ cleared only by a shopper's answer; (4) the interview's reach; (5) R4 re-tested with the control first | **Accepted, with two additions** | Items 1-3 are agreed, in that order. The list leaves out Kevin's P1-2 (the uncertain write) and P1-4 (B′'s normalisation), which are needed before 4 and 5 (section 4) |

## 4. For v6 (when the user asks for it)

The order is by purchase risk first, then race effect per unit of work.

1. **A2′ per line** (V1, V4, V2; Kevin P1-1):
   - pair each written id with the count in its own line object;
   - read a line's count from a quantity key before `amount`, and never from a value equal to the line's price;
   - compare a removal with the expected remainder, not with "gone";
   - a write naming no known listing, or with lines that cannot be paired, is unknown: read the cart, otherwise do not
     record it;
   - require the same verdict for every permutation of a request and its receipt.
2. **The uncertain write** (Kevin P1-2): keep an unresolved write across rescue attempts; read the cart before any
   further additive write, or decline; after a partial receipt, require counts before trusting a generic flag.
3. **A1′'s approval** (Kevin P1-3; Wesley gap 3): clear a hold only on an affirmative shopper answer for the current
   cart. Keep the hold after uncertainty, unrelated store results and exhausted messages.
4. **B′'s normalisation** (Kevin P1-4): join or split hyphenated and compound forms before the field's own words are
   removed (`multi-pack`/`multipack`, `sleeved`/`sleeve`). Read the pack count and the pack type together.
5. **The interview's reach (C or its successor)**, with more seeds or the replica's repaired cells at more tasks.
6. **R4 re-tested**: the control first, against the recorded default, with the bar read against the control.

**Gates to add** (both reviews' tests, made binding before a freeze):
- the race check (`receipt_on_races.py`): no store-taken addition refused, race 52's `hold_item` included; the nine
  refusals refused or read;
- several-line fixtures in both orders, a price-first answer and a removal of some units (`whole_cart_probe.py`);
- Kevin's four controlled probes, with the **purchased map** asserted against the request in every case;
- the reader's opportunity counts (P2-1) and the ceiling bar read against the estimate (P2-2).

## 5. Corrections to my records

These are added as dated notes, with the original text kept:
- [`forks/fork_3/build-log-agent-v5.md`](../../forks/fork_3/build-log-agent-v5.md), "Corrections after the v5
  reviews":
  - the false pass (68 of 69 under a correct assertion);
  - the registered A2′ race check, not run before the freeze;
  - the "0 of 755" scope;
  - the ceiling bar read against the bill;
  - R4 out by its bar rather than by a shown harm;
  - "the receipt check never refused a write the replica took" is true only because the replica has no several-line
    tool.
- [`notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md`](../submissions/fork3-v5-ridge-hot1-2026-12-15/README.md):
  a dated note to caution 6. v5 does not fully remove the three v4 defects, and A2′ adds V1.
- The race-55 registration is not changed. R9, R12 and R13 (with Wesley's addendum) already cover V1, V4 and the
  cleared hold. Any further addition would have to be dated before any race-55 result. None is needed for this
  assessment.

## 6. What this means now

- **v5 stays in race 55.** It cannot be replaced before about 05:46 UTC on December 16. Its outcome depends on whether
  race 55 has a world whose cart tool writes several lines and answers with their counts. Races 50, 51 and 53 had one;
  races 52 and 54 did not (one masked by V4, one answered with a flag).
- **The rest of v5's measured level stands:** 107 of 153, level with v4. Cross-replay is identical in both directions.
  B′ removes the 162 false accepts of v4 under Wesley's label.
- **The readout after race 55** runs R1-R14 with R13a-c. A decline that held a complete cart after a trigger is traced
  first.

## Correction (December 15, about 15:30 UTC)

Kevin's review of the v6 plan (`c9af3210c`) found a wrong denominator here. 40,814 is **all** additions of races 50-54
selected by the original filter: **40,805 with positive evidence of being taken, plus the 9 failures**. So V1's count
is **1,542 of the 40,805 store-taken additions**, not "of 40,814 store-taken". The text above is kept as written.
