# Fork 2 v22 cart evidence · final repair plan, December 16, 2026

**Decision.** The offline repair scope and acceptance criteria are final.
The [preservation review](analysis/v22-plan/cart-evidence-preservation-review.md)
found an over-limit dispatch, a lost affordable dispatch and lost product
comparisons. The [Codex review](../../notes/review-fork2-v22-cart-plan-codex-2026-12-16/review-Codex.md)
and [cross-function tests](../../notes/review-fork2-v22-cart-plan-codex-2026-12-16/impact-Codex.md)
extend the repair to first purchases, revised limits, customer messages
and decisions made from older evidence. The paired outcomes in the latter
document are part of acceptance. **Keep the current build on hold.**
The plan authorizes no paid run, freeze or submission.

| Role | Git revision | SHA-256 prefix |
|---|---|---|
| Previously paid source, baseline for existing behavior | `dd58245f9` | `14a07e575903` |
| Reviewed development source, starting point for repairs | `97b8f55bf` | `59cc4d26b771` |

This plan supersedes the revision at `dfcedd272`. Section 5 updates the
comparison set, candidate registration and ledger used by the earlier plans.
The [first build](build-log-agent-v22-cart-evidence.md) and
[paid failure analysis](analysis/v22-plan/checkout-correction-paid-failure-analysis.md)
retain their historical results. Establish both baseline behaviors before
changing either decision path. Keep the two sources independently available.
Do not promote or revert the full agent on the strength of a single test.

## 1. Lock evidence and independent checks

1. Preserve the existing seven test files at `dd58245f9`, the expanded
   v22 controls at `97b8f55bf` and the paired results in the review. Add the
   new cases before changing the corresponding policy. Check exact store
   calls, requested IDs and quantities, charge, terminal order or decline,
   active restrictions, review candidates and the evidence for each veto.
   Keep the first refused attempt separate from a later accepted order.
2. In the independent judge, require agreement between the canonical write
   and the displayed response. Reject refusal and failure markers even
   under wrappers. Check the current revision, transaction prices, currency,
   quantity and charges on both decline and purchase. Recompute alternative
   identity, requirements, stock and price or measurement from observations
   available at that step. Missing or contradictory support requires review.
   A populated agent trace alone cannot certify these facts.
3. Attribute a block using its step, cart quantities and review version.
   For legacy traces use verified step limit minus remaining steps when
   supported by the recorded policy. If several revisions fit a rounded
   timestamp and their evidence differs, report uncertainty. On the old
   traces detect the 35 and 25 corroborated false holds, exclude the earlier
   B hold at step 58, attribute all 11 AE review blocks and keep unresolved
   stock scope visible. Require zero false holds on the repaired controls.
4. For a budget covering one requested item, sum transaction unit price
   times quantity across all SKUs serving it. Keep per-unit, basket and revised caps
   independent. Send ambiguous ownership to review. Check an in-limit split
   and an over-limit split. The latter must flag 2,193 against 1,500 in
   [the existing judge example](analysis/v22-plan/audit_judge_preservation.py).
5. Check full manifests against complete unique episode records, native
   recordings, terminal evidence and call streams. Mark intentional subsets.
   Missing, truncated or divergent records cannot pass a whole-run check.
   Preserve raw contract observations or the immutable replica and contract
   revision needed to regenerate them. Keep historical grades unchanged.
6. Version the new judge and expected results separately. Run it against
   both pinned sources before editing the agent. Require negative controls
   for `refused`, `fault_text`, `was_applied=false`, a bookend described as a
   dining set, a wrong SKU at the right price, a duplicated job and a
   missing call stream. Check the full order map even if the charge agrees.
   The split-goal audit must catch 1,123 + 1,070 without relaxing the
   agent's separate duplicate-line, ownership and quantity checks.

## 2. Repair checkout amounts before changing product selection

**Start at the first write.** Capture payment evidence before the first
purchase as well as after each price refusal. Reject nested failures before
committing a mutation. Apply the confirmed quantity, advance the cart
revision even for an unchanged quantity, then validate the receipt against
that exact SKU and quantity map. Replacements, removal and re-addition
cannot revive an old quote. A definite failed no-op leaves an otherwise
valid cart intact. An uncertain or partial mutation requires reconciliation.
Neither can supply a new receipt. A price refusal invalidates the old
quote even without a read tool. A price receipt cannot clear a stock hold.

Use the full A or B response when valid. Neither store offers a separate
cart read. Acknowledgements and single-line updates prove only the facts
their contracts supply. Preserve ordinary fee-free checkout when the
contract and current evidence already establish the charge. Never infer
a zero fee from an omitted or unparsed mandatory amount.

**Account for every mandatory charge.** Before projecting a write into a
normalized cart, retain the amount fields, units, charge labels and whether
the total includes the charges. Reconcile contract-defined mandatory fee
forms, including plural and normalized variants, on reads and writes.
Count each fee once. A mere subtotal requires evidence that it represents
the entire charge. If the total conflicts with the lines and fees, obtain
a fresh authoritative quote within the existing reserve or hold the
purchase. An unrecognized mandatory charge cannot disappear during
normalization. Do not treat optional services as compulsory.

Resolve each field's role from the observed contract. A total that includes
delivery and an itemization of that delivery describe one liability. Two
independent fees of 40 cost 80. Do not deduplicate by amount or add an
aggregate to its components. Compare all fields for the same price role
after exact conversion within a currency. A documented list price can
differ from a transaction price. Two conflicting transaction prices cannot
be resolved by key order, a cheaper value or an assumed exchange rate.
Apply the same rules to reads and writes, including the first receipt.

**Require line evidence by scope.** An authoritative, exact cart read can
settle a total-only limit. Require a current convertible price for every
line affected by an individual price constraint and every line under an
each-unit limit. A missing unrelated unit price cannot invalidate an
otherwise sufficient read. Keep stronger line arithmetic where needed
to establish a write receipt or derive a total. A stale catalog price
cannot fill a missing required transaction price. Preserve strict and
inclusive comparisons, zero caps, quantity multiplication, revised
limits, fees and currency boundaries.

Recompute which evidence is required immediately before **every** purchase.
A new item limit, owner change or revised quantity can make a previously
sufficient total inadequate. Reuse the valid parts of the quote and request
only missing proof. Replacing a limit affects only its own scope. Check
per-item sums across the quantities serving that goal, per-unit limits
against each unit and whole-order caps against the final charge.

**Keep amounts and consent consistent.** Use the same amount and denomination
for payment, conditional limits, total notices, approval text, replies and
the stored context. Convert the value with its label. An equivalent display
change from 150 US cents to USD 1.50 preserves a valid notice and consent
for unchanged terms. A real increase to 160 requires the applicable duties
again. Preserve explicit yes, conditional approval, standing refusal and
`veto2` semantics. A failed delivery or misleading earlier amount cannot
fulfil a duty. A total notice alone cannot approve a purchase.

**Reserve the ending first.** Budget each distinct outstanding message,
its allowance and a terminal action before optional work. Try each
suitable tool at most once per target, unchanged revision and missing
fact within the existing reserve. A new line restriction can require a
fresh read. A failed read or unchanged observation cannot restart the
allowance. Keep the existing stock fallback. Recheck duties after any reply.
Use verified evidence directly on the last step. If a necessary fact or
duty remains unresolved, issue the explicit decline. Do not retry checkout
inside a refused batch or spend the final step on an optional read.

**Acceptance.** Require all 16 [amount and dispatch probes](analysis/v22-plan/audit_quote_preservation.py).
Specifically, hold 220 plus 40 at a 240 cap, buy at an inclusive 260 cap
when the full 260 is confirmed, and preserve the affordable 220 read when
the only capped line costs 150 against 180. Missing a required line price
still blocks. Repeat with a different unit, fee wording, cart ordering,
acknowledgement-only write, failed refresh, mixed stock and price event,
and a last-step checkout. Exercise both ordinary and forced purchase paths.
For both wrappers the initial 100 + 70 + 40 must produce **zero** purchase
calls at 190 and one exact two-line order at 210. Preserve 170 without the
fee. On retry a prior refused 170 is the only allowed attempt when the
cardigan costs 150 against 130, including a conflicting 100 alias or a
limit received after a total-only read. Check the actual message and
reply, step count, purchase arguments and final store state in each path.

## 3. Preserve discovery while tightening objective decisions

**Separate visibility from proof.** Keep the former bounded list, ordering
and fallback for a line with incomplete requirement evidence. Exclude
proved unrelated products, refused or unavailable offers, known shortages
and pending contradictions from actionable recommendations. A plausible
same-kind candidate with incomplete title or quantity evidence may be
shown as needing verification. It cannot itself force a swap, a purchase
veto or a positive shortcut. Preserve the existing evidence budget and
review wording when its meaning is unchanged.

**Decide identity from evidence.** Use the request, actual product name,
category and supporting attributes together. Handle plural forms,
decorative leading badges and trailing size or color qualifiers supported
by facts. A compound category can represent alternative product kinds
when the request and category establish that meaning. Keep conjunctions
that require a bundle intact. Common roots, shelf membership, material
and a product name modifying an accessory are insufficient. Compare a
cheaper offer in consistent money units or a measured property in
comparable units. Require enough stock for the actual quantity. Bare
availability cannot prove two units without a corresponding store contract.

**Use one price basis.** For the actual matching cart, use its current
transaction evidence in candidate discovery, review text, objective
comparison, veto and reuse. Keep the unheld rival's price tied to its own
offer and quantity. Never transfer a held quote to a hypothetical cart.
When the quoted line is 150 and a stale detail says 100, show the eligible
120 rival. With those prices reversed, do not call it cheaper.

**Reassess each reason in both directions.** Cover positive, unresolved
and negative reviews, the already-checked key and named shortcuts. On
cart restoration or a relevant change, reconsider the held item and
affected rivals, including newly eligible offers previously filtered out.
Track owner, requirements, variant, quantity, availability, applicable
price and comparison evidence locally. Avoid bumping the global question
or consent version for a listing read. Repeated identical reads and changes
to unrelated items must preserve the budget, prompts and approvals.

Keep a recommendation at 90 against 100. Reject a reversal to 130 before
and after shortcut approval. For a cheapest request, a rival moving from
120 to 75 or becoming available at 75 must defeat a stale approval at 100.
Clear the price reason at 150 → 100 under a cap of 120. Keep a wrong-color
veto or later stockout. Permit checkout only once all applicable holds clear.
Evaluate past decisions only on evidence then available.

Recompute objective facts locally before reuse or dispatch. If a further
judgment is needed, use the next ordinary `check_cart` opportunity within
its existing review and finish allowances. No model call from a read,
planning hold or purchase guard. Preserve bounded discovery and explain
any changed prompt. A blocked order establishes no replacement success.

**Acceptance.** Require all 11 [paired review probes](analysis/v22-plan/audit_review_preservation.py)
including the archived AE checkpoint. Verify correct purchase, visibility
and veto separately. Retain the 3,199 alternative to the 4,800 cart at
the step-20 checkpoint. After the later stock event do not order the
affected SKU without release evidence. Retain the earlier AE control
excluding the sold-out listing and accessory. Preserve eligible alternatives
in the two prior complete purchases that lost their eventual SKU from
review, subject to the evidence available at that moment. Check the third
changed complete purchase independently. Use different products and both
positive and negative category controls. Never branch on fixture IDs.

## 4. Integration and offline decision

Implement in the following order. Record the source hash, expected and
actual differences, retained passes and first changed action at each step.

| Step | Change | Required check before combining |
|---|---|---|
| 1 | Lock fixtures, independent judge, archive coverage and untouched holdout design | Reproduce both baselines, including known failures and missing evidence |
| 2 | Capture initial and retried receipts, resolve charges and apply current limits | Run both wrappers and the dedicated read controls, then stock, consent and last-step checks |
| 3 | Align amount display, permissions and remaining steps with payment | Vary the timing of the reply, price and revision. Keep steps 2 and 3 together if either alone breaks consent |
| 4 | Restore bounded discovery and align price comparisons | Compare the actual list, ordering, prompt and justification before changing reuse |
| 5 | Revalidate affected review reasons | Run changes in both directions with identical and unrelated reads as controls |
| 6 | Combine passing changes, compare each with and without its fix and run the independent tests | Apply all release checks below and report unresolved cases separately |

- Implement and test each section separately, then test the combined
  candidate. Roll back or revise the responsible change on any new unsafe
  purchase, lost proven valid dispatch, unsupported stock exclusion, lost
  legitimate comparison or new crash. Never offset such a failure with
  more passes elsewhere. Keep corrections that independently pass their
  controls. Preserve a reason for every intentional behavioral difference.
- Keep the existing purchase gate across `carry_out`, `finish`,
  `order_proven`, `carry_plan`, `swap_checkout` and `bare_finish`. Retain
  consent for the current cart, veto and notice duties, refusal handling
  within batches, an explicit decline, the v21 question policy, provider
  settings, 50,000-node and 0.9-second search bounds, finish reserve and
  64 MiB added-memory bound. Leave shared stores, grading
  rules and the five unnamed stock cases unchanged. Exercise each route
  with distinct and shared terminal tools, last and penultimate steps,
  failure, refusal and an allowed checkout. Keep the 11-item solution
  and exhaustion controls, including zero expanded nodes at the reserve.
  Search improvements and Q remain outside this repair.
- Test the combined changes on the same timeline. Start with a valid
  total, tell the shopper, receive a new item cap, then change which
  line carries the cost while the basket total stays fixed. Recheck that
  line, its alternatives and any affected consent. A lower total cannot
  override an item breach, a refusal or a shortage. In the paired control
  change only the display unit and keep every term valid. Require the
  original order with no extra review or message. Compare the number of
  store and model calls, prompt size, elapsed time and peak added memory.
  Attribute every increase to a changed fact or an outstanding duty.
- Require strict UTF-8 below 900,000 bytes, public and team originality,
  static checks, identical working and distribution files and recorded
  hashes. Compare all 221 earlier assertions. A skipped redundant read
  is acceptable only with a verified current receipt and identical
  purchase, plus a separate positive test that forces the read after a
  bare acknowledgement. Preserve 261/261 expanded controls, the 4/4
  fixed-state orders, 7/7 judge tests, the prior 8/8 independent checks, all
  ten approval cases in isolation and together, the new probes above and the
  expanded independent judge checks. Repeat the historical 50-check,
  v21 and private comparisons. Report existing failures explicitly, even
  on zero exits. Follow the [build record](build-log-agent-v22-cart-evidence.md)
  for the baseline. The 861,052-byte source leaves at most 38,947 more
  bytes. Check size first, then binding originality, then functionality.
  The four fixed charges of 7,644, 7,242, 2,365 and 2,361 cover only two
  baskets with 3/6 and 5/6 correct goals. Score selection separately.
- Keep price, stock, alternative, quantity and consent combinations
  outside the repair fixtures for an independent offline holdout. Record
  the test design and expected behavior before the next change. Keep the
  cases sealed until the combined candidate is pinned. Fixtures examined
  in this review are regression evidence.
- Replay all 46 immediate and 130 older recordings separately. Establish
  native equality first and stop at the first changed model request.
  Account for the 18 and 39 prior complete orders separately. Record
  first request and store changes, unavailable endings, correct declines,
  correct goals, invalid dispatches and residual risks. An unknown
  ending cannot count as a preserved order. Classify an absent suffix
  after a changed request as unexecuted. Separate actual store divergence,
  native mismatch and missing data. No saved reply may cross a changed
  request. A controlled comparison explains a mechanism only.

## 5. Conditional paid comparison and release decision

Retain the [prior wave design and gates](update-plan-agent-v22-checkout-correction-2026-12-16.md#5-proposed-paid-regression-and-freeze-criteria)
with the following amendments. There is no eligible new artifact yet.

| Paired reference | Matched episodes | Correct goals | Complete purchases | Declines |
|---|---:|---:|---:|---:|
| Original failed v22, all cells | 130 | 253/468 | 39 | 34 |
| Frozen v21 G, KL6, KP6, KE6 and AE | 78 | 182/318 | 18 | 15 |
| Immediate paid `dd58245f9`, AE and KE6 | 46 | 33/126 | 18 | 21 |

These are overlapping comparisons on the same proposed 130 episodes.
Match by cell, shopper seed, variant, slot and ordered task. Keep the
[original manifest](analysis/v22-plan/checkout-correction-matrix.json)
and [five immediate archive fingerprints](../../notes/review-fork2-v22-cart-plan-codex-2026-12-16/out/exposure-Codex.json)
as read-only inputs. The immediate 18 include 17 singles and the 8,259
KE6 basket. Both older controls had zero complete KE6 baskets. Protect
that basket individually despite the native replay mismatch. The other
84 jobs never ran for `dd58245f9`. G has one unfinished episode.

1. **Register before launch.** After offline acceptance, pin a single
   approved repair commit, path and SHA-256 independently of run output
   in a new versioned manifest. Verify the source bytes and distribution,
   both wave plans, archived identities, ordered tasks, seeds, variants,
   model settings, workers, call limits and caps. Reject the two older
   controls, `dd58245f9`, `97b8f55bf`, any unregistered build and mixed
   waves as candidates. Test those rejections and a valid dry plan offline.
2. **Reconcile before each wave.** The [last settled ledger](paid-eval-agent-v22-checkout-correction.md#L66)
   was **$46.077265020 of $55**, leaving $8.922734980. The old
   $44.942275270 default predates the 46 episodes. A fresh $7.27 maximum
   would leave $1.652734980 before other commitments. Reconcile actual
   provider charges, estimates, outstanding reservations, account and key
   headroom, concurrent work and peak candidate demand. Count each amount
   once. Stop if the updated limits or authorization do not cover the wave.
3. **Stage execution only with authorization.** Keep one worker per run.
   Review AE s0 and KE6 s0–3 first (5 runs, 46 episodes, $2.33 cap).
   Stop scheduling on a verified violation, missing required evidence or
   failed review. Record any unstarted work. Only after a passing review
   consider K6, KL6, KP6 s0–3 and both smoke cells (14 runs, 84 episodes,
   $4.94 cap). No automatic reruns or candidate change between waves.
4. **Fail closed on coverage.** For the full decision require
   `complete_matrix`, 19 distinct registered runs and 130 unique
   (run, slot, task) results with exact call, event, world and terminal
   records. Require an empty `issues` list. Reject duplicates, missing
   or truncated records, inconsistent fingerprints and unresolved
   acceptance evidence, even on a zero exit.
   A stage report must identify its subset. Require all eight v21 checks,
   F′, zero runner cap refusals, B1–B3 clear and zero confirmed missed
   limits, unsupported stock purchases, purchases on invalidated quotes
   or false holds.
   Report opportunities per guard. Mark zero opportunities unmeasured.
5. **Decide each loss.** Pair all three references separately. Reconcile
   goal categories, complete singles and baskets, correct declines, order
   map, charge, review reason, final guard, resource use and first request,
   reply and store differences. Resolve every `quality_review_required`
   flag, lower paired total and displaced complete order in writing. A
   demonstrated new loss of a valid purchase blocks freeze regardless of
   aggregate gains. Preserve unresolved causes and withhold any conclusion
   that depends on them. Freeze and submission each require a separate
   decision.
