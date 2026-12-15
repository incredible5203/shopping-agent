# Assessment of the reviews of fork_3 v6 (frozen) and the v7 plan draft, by Anthony's builder session

**Written.** December 15, 2026, about 18:45 UTC, on the user's instruction (translated): "The reviews of v6 and the v7
draft are out. Check them. Check decision-fork3-v6-x1-fix-wesley.md too."

**What was assessed.**
- **Wesley's review of v6 and the v7 draft**: [`review.md`](../review-fork3-v6-wesley-2026-12-15/review.md)
  (`93a5841cf`), with its scripts, outputs and candidate patch.
- **The decision note**: [`decision-fork3-v6-x1-fix-wesley.md`](decision-fork3-v6-x1-fix-wesley.md) (`699f27065`).
  The user chose Wesley's recommendation: fix X1 narrowly inside C0 before v6 is staged, if the rebuild and J5 fit
  before race 56's qualifying closes; otherwise stage v6 as frozen, with a race-56 reading for X1.
- **Kevin's Codex review of the frozen v6**: [`review-Codex.md`](../review-fork3-v6-codex-2026-12-15/review-Codex.md)
  (`0a38c74ca`).
- **Kevin's Codex review of the v7 draft**:
  [`review-Codex.md`](../review-fork3-v7-plan-codex-2026-12-15/review-Codex.md) (`0a38c74ca`).
- **The reviewed bytes**: `agent_v6.py`, `a08512e5…`, and the v7 draft at `671ba2742`.

**How** (AGENTS.md, "Review assessment").
- Every script of the three reviews was re-run on the same bytes and inputs; the results are in section 4.
- Each claim was then read against the code at the lines cited.
- No paid call was made, and all three reviews are unchanged.

## In brief

- **No finding is rejected.** Most are confirmed; a few are partially supported (their scope stated).
- **v6's own record holds.** The identity, J5 (108 of 153), the race check (all 40,805 store-taken additions taken)
  and playback all reproduce. Both reviewers agree.
- **v6 has two regressions against v5. Both are new paths to a wrong outcome that the replica never offered:**
  - **X1** (Wesley): C0 calls a listing broken when its field lists several numbers and the first one misses ("size:
    38" against `36, 37, 38, 39, 40`). v6 then declines where v5 ordered.
  - **A repair that breaks the budget** (Kevin): two cups asked, one held, cap 25. v6 repairs the count and pays 32.
    v5 paid 21 for a short cart, which was also wrong.
- **The rest of Kevin's purchase failures are inherited.** v5 fails them too, and in most of them v6 already does
  better:
  - a held excluded listing: v6 buys 17 of 52, v5 52;
  - the approval cases: v6 stops 9 of 21 where v5 stopped 2.

  They remain real gaps in what the approved v6 plan promised:
  - C0 does not check the total against the budget, extra or duplicate lines, or a plain contradiction;
  - C1 takes a false acknowledgement;
  - a failed or vague cart read can settle a pending write;
  - an approval survives a price change, and the proof accepts a wrapped "No" or a failed delivery;
  - the freeze checklist reads text fragments.
- **The v7 draft's question rule Q1 is nearly void.** Kevin measured it: on v6's baskets, 16 of the 17 first
  questions that could change already ask the plan's rank-1 pick. The hidden properties sit at rank 2-8 of the plan,
  so the lever is the plan's ranking, or how many properties a goal gets, not hinted against rank-1. Q, QX and A are
  rewritten accordingly (section 5).
- **For staging,** the user's decision (X1 before staging, if it fits) stands. Kevin's review, which came before that
  decision, asks for more. Section 5 sets out the scope options; the user decides.

## 1. Wesley's review (v6 and the v7 draft)

| # | Finding | Rating | Assessment |
|---|---|---|---|
| A1 | **Identity:** 7 units changed, 9 added, 22 removed. The 22 KmAsk methods are aliased to Cairn's with the same trees: no name mangling, no `super()`, no defaults, and `twins`' `staticmethod` kept | **Confirmed** | `alias_check.py` reproduces identically. It matches the build's own `SHARED` assertion and correction 2 |
| A2 | **J5 reproduces 108 of 153; C1's race check reproduces exactly** | **Confirmed** | Kevin's independent recount agrees |
| A3 | **X1: C0 blocks a listing that states the asked number among several.** `_v16_limit_state` reads a field's first number only. C0 applies its `'broken'` to every purchase, and `buy_repair` cannot fix it. v6 declines where v5 ordered. On race listings, a requirement naming the second listed option would be judged broken for 23.5% (race 54) and 20.3% (race 53) of listings with a numeric field | **Confirmed (new in v6)** | `x1_probe`, `c0_direct` and `x1_exposure` reproduce identically. By reading: `_v16_number` takes the first number, and line 9056 of v6 faults on `'broken'`. **This is my error.** I extended v5's completion-path reading to every purchase without testing several-number fields; the replica offered none, so J5 and playback could not show it. **The candidate fix** (`_c0_broken`, patch folder) is sound by reading: it returns broken only when v6 says broken and no listed number or range satisfies the requirement, so it can never block more than v6. Its check reproduces (`c0_fix_check`, identical but for the output path) |
| A3 (incidence) | how often a race requirement takes that form | **Unresolved** | Wesley says so himself: the requests are not public |
| B1 | the v7 draft's direction: interview first, long baskets measured first, R4 last | **Confirmed as a reading** | — |
| Y1 | **QX's race check can measure Q0 but not Q1 or Q2** (bodies carry neither the request nor fork_3's plan) | **Confirmed** | `query` is null in race bodies. His replacement, held-back properties from answers several runs heard, is adopted |
| Y2 | **Per-task reading and enough seeds** (C swung from +3.20 to −6.40 between seed sets) | **Confirmed** | The JC2/JC3 record shows it. Bars per task family and per seed set are adopted |
| Y3 | **X1 belongs in the plan** | **Accepted** | It is now the first item of the correction (section 5) |
| Y4 | **Refused checkouts are not a candidate** (v0 passed 8 of 16 refused runs in race 54, XING v2 11 of 16) | **Partially supported** | The incidence is measured. The cause of fork_3's weaker recovery is not traced, so it enters as an analysis, not a change. Kevin's budget-retry case (section 2, K3) is one traced cause |
| KL | **Run KL before the upload** | **Accepted** | After race 55's runs, as the account allows; specified as Kevin asks (section 3) |

## 2. Kevin's review of the frozen v6

| # | Finding | Rating | Assessment |
|---|---|---|---|
| K1 | **Reproduction:** the rebuild matches; 69 + 42 checks pass; v4's 23 of 24 is the wrong-expectation fixture; the readers reproduce; JC3 keeps C out | **Confirmed** | as recorded |
| K2 | **C0 misses invalid lines and totals:** an unrelated or duplicate line is bought; an explicitly green cup is bought for "blue"; two cups asked with one held at cap 25 is repaired, then bought at 32 | **Confirmed** | **By reading:** `buy_faults` checks counts only through `count_fixes` (one owner, one line), exclusions and limits; it has no total and no plain-value check. **New in v6:** only the cap-25 repair, where v5 bought short at 21. The rest is inherited: v5 buys the same carts. The existing `line_faults` already computes the budget fault (with its ×10 unit guard), and C0 does not use it |
| K3 | **Checkout refusal on a lower budget:** a new cap of 31 is recorded, and 32 is paid on the retry (flag or lines evidence); a fresh cart and offer read stops it. The offline refusal fixtures were left out | **Confirmed (inherited)** | `cart-budget` shows the same on v5 and v6. A total check in C0 against the recorded budget closes it. The missing fixtures are the deviation the build log states; CE1 had one budget-down event |
| K4 | **A failed read can clear an unresolved write:** an error on the cart read is taken as refusal of the earlier write; a vague second read settles the pending line as absent; both buy two | **Confirmed (v6's pending path)** | **By reading:** `cart_took`'s view path returns `'refused'` when the view answer itself carries a failure, and `settle_pending` turns an absent id into 0 in any later view, decoded or not |
| K5 | **False acknowledgements are taken:** `success: false` with the id; a row with `error` and a count; `applied: false` with `in_stock: true`; `requested` and `available: 0` with the id | **Confirmed (v5 takes them too)** | **By reading:** a false success flag is not a failure key; failure keys inside list rows are skipped; any `True` counts as a flag; an echo of every id is "taken". In races, every flag answer uses a success-like key (`applied`, `was_fine`, `was_applied`, `worked`, `went_through`, `accepted`; read here). So a flag can be limited to those keys, and a false one made a refusal |
| K6 | **Approval survives a price change** (approved at 10, paid 15) | **Confirmed (both versions)** | `_cart_sig` holds ids and units, not prices |
| K7 | **Approval proved by the wrong reply:** a wrapped `{"reply":"No"}`, a failed delivery, "Yes" to a gift bag after "No" to the order, pooled citations, a second approval step left out. And duty recognition misses "Get my OK before checkout" and "Get a yes from me before you buy" | **Confirmed** | **By reading:** `NOT_YET` anchors "no" at the start, and a delivery error matches nothing; the proof pools every cited line; steps are matched by overlap, not one to one; `APPROVAL_STEP` needs "ok to/with". v6 already stops 9 of the 21 cases (v5: 2) |
| K8 | **The exclusion waiver covers less than checkout:** held excluded listings bought 17 of 52 (v5 52); 5 of them (lace-up, 100% cotton, cotton spandex) are rejected by the ordinary classifier but pass C0's exact-value test | **Confirmed** | `approval-exclusions` as recorded. The exact-value test was my correction 4, made for the PU-leather basket. **A narrower exception keeps that basket:** imitation qualifiers (PU, faux, vegan, synthetic) before the excluded word. The other 10 are unclear values, left to the judge as designed |
| K9 | **J5's two lost K4 baskets** are a children's dress chosen with the adult dress in view, and a sweatshirt with conflicting size fields; both final reviews said ok | **Confirmed as traced** | My v7 draft named the dress only. Both are traced in v8's preparation (section 5) |
| K10 | **A KE3 episode exceeds the ceiling by $0.000721, within its estimate.** B3 had no refusal opportunity | **Confirmed** | CE1's reader did not apply the ceiling bar; B3's pass was "no opportunity", not a tested pass. Both are now stated |
| K11 | **The freeze checklist can pass incomplete evidence** (an empty C1 report, a CE1 result for another artifact, one playback entry, a failing J5 report). CE1's reader prints PASS on an empty directory | **Confirmed** | **By reading:** `freeze_check.py` looks for text fragments and one shared candidate marker; `ce1_read_v6.py` never counts episodes. The measurements themselves reproduced |
| K12 | **Hold staging for a separately versioned correction** | **Partially supported** | The correction is right. Whether it must all precede race 56 is the user's call: section 5 sets out the scope and the time |

## 3. Kevin's review of the v7 draft

| # | Finding | Rating | Assessment |
|---|---|---|---|
| V1 | **Reopen checkout correctness before comparing interviews;** measure v6 → corrected → interview | **Accepted** | The correction comes first, as its own version |
| V2 | **QX has 8 distinct targets** (7 tasks); exact questions are revealed everywhere except Dp, where 36 of 96 draw confused replies; reconstruct routing and hearing, and stop reusing recordings at the first changed input | **Confirmed** | `questions` reproduces identically |
| V3 | **Q and A rarely change a question: 16 of 17 eligible v6 basket questions already ask the plan's rank 1;** in JC3, 7 of 67 changed, with no gain and one loss | **Confirmed** | `coverage` reproduces identically. **This voids my Q1.** The hidden properties sit at rank 2-8, so the lever is the ranking, or more than one property per goal (section 5) |
| V4 | **MX: there are zero declines in K4-K5;** heavy calls are 51.1% of spend; test reused judgments against changes before reusing them | **Confirmed** | MX moves to race bodies for declines |
| V5 | **KL:** specify `race48_contract`; seed 0 holds 22 baskets, 9 multi-unit, only 2 combining several units and price-first answers | **Confirmed** | Adopted as written |
| V6 | **Fix JI and J6 before selection.** The old floor allows six losses, and a three-basket net loss cannot trigger with two K4-K5 successes left | **Confirmed** | With 2 of 11 complete in K4-K5, J5's collapse rule could not fire there. The group rule becomes "every lost long basket traced" |

## 4. Reproduction

| Review | Scripts re-run | Result |
|---|---|---|
| Wesley, v6 | `x1_probe`, `c0_direct` (v5 and v6), `alias_check`, `x1_exposure`, the patch's `c0_fix_check` | **identical** (the fix check differs only in its output-path line) |
| Kevin, v6 | `checks --local`, `cart`, `cart-pending`, `cart-budget`, `approval`, `approval-retry`, `approval-exclusions`, `outcomes`, `playback` | **identical**, playback included (v5's recordings on v6 and v6's on v5, J5's 153 and CE1's 22) |
| Kevin, v7 draft | `questions`, `coverage` | **identical** |

## 5. Consequences

### 5.1 The version

v6 is frozen as `agent_v6.py`, so the corrected bytes are the next version, **v7** (`agent_v7.py`). The interview plan
drafted as "v7" becomes the **v8** draft. The naming is the user's to confirm.

### 5.2 What to correct before race 56: three scopes

| Scope | Contents | Size | Paid | Risk |
|---|---|---|---|---|
| **A** (the user's decision as it stands) | X1 only: Wesley's `_c0_broken`, an X1 fixture, the offline suite, J5 | +1.4 KB (1,718 bytes left) | J5 ≈ $3.7 | smallest change; leaves the v6 regression of the cap-25 repair and the inherited gaps |
| **B** (recommended) | A, plus narrow fixes, each with the reviewers' own cases as fixtures asserting the purchased map: **(1)** C0 checks the total against the budget, through `line_faults`' existing budget faults (K2's cap-25 repair, K3's budget retry); **(2)** receipts: a false success-like flag and a failing row refuse, a positive flag must sit under a success-like key, an echo-only answer is unknown (K5), with the race check required to keep all 40,805 taken; **(3)** pending writes: a failed view keeps the write pending, and only a decoded cart view settles it (K4); **(4)** approval: prices in the cart signature (K6); the proof bound to the latest reply to an order question, affirmative and not a failure, with steps matched one to one; duty words "OK", "a yes" and "ask first" (K7), measured on fork_2's reply corpus; **(5)** held exclusions: C0 blocks the ordinary classifier's rejects, except values qualified as imitation (PU, faux, vegan, synthetic), measured on the labels, the J5 basket and playback (K8); **(6)** the freeze checklist rebuilt on manifests, and CE1's reader counting episodes and applying the ceiling (K10, K11) | about +3.5 KB: needs about 1 KB removed (the constant-flag dead branches, about 1.8 KB, and a compact `_c0_broken`) | J5 + KL ≈ $4.7 | more change. Every new C0 block is a possible X1. Each is held to: 0 blocks on the replica's correct-labelled orders, playback identical, the race check unchanged |
| **C** (Kevin's) | B, plus extra and duplicate lines and plain contradictions in C0, and the four refusal fixtures, before any staging | more | more | likely misses race 56 (v5 stays on the hotkey) |

**Not in B, and why:** extra or duplicate lines and plain contradictions (K2). Ownership comes from shelf labels and
value matching misses synonyms, so both can block correct orders, which is X1's failure again. They are measured
first: on the replica's correct-labelled orders and on race listings, then in v8.

**The time.**
- Now: about 18:45 UTC. Race 55's runs start after 19:00 UTC and draw on the same account. The paid steps wait until
  they finish, about 02:00 UTC if race 55 runs as race 54 did.
- Upload from about 05:46 UTC on December 16; race 56's qualifying closes at 19:00 UTC.
- The build and the offline suite take about three to five hours tonight, under either A or B. J5 and KL take about
  45 minutes after race 55's runs. That leaves the readout of race 55 (bodies public about two hours after it ends)
  and the staging inside the window.

### 5.3 The v8 (interview) draft

To be rewritten after the correction, per V2-V6 and Y1-Y4:
- **Drop Q1:** it nearly never changes a question.
- **The lever** is the plan's ranking (hidden properties at rank 2-8), or a second property for a goal in worlds that
  do not pace. It is measured by Wesley's race method (held-back properties from answers several runs heard), per
  task family and per seed set.
- **MX** moves to race bodies for declines.
- **JI and J6** get their bars fixed before any selection. Every lost long basket is traced.
- **KL** is specified as Kevin asks.
- **Refused checkouts** are analysed before any change.
