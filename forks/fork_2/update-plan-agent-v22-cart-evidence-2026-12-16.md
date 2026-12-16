# Fork 2 v22 cart evidence · confirmed revision, December 16, 2026

**Decision.** The recovery design is retained with the corrections below.
The [preservation review](analysis/v22-plan/cart-evidence-preservation-review.md)
found an over-limit dispatch, a lost affordable dispatch and lost product
comparisons. The implemented candidate is **on hold**. This document fixes
the next implementation scope and acceptance criteria. No additional paid
run, freeze or submission is authorized by this review.

| Role | Git revision | SHA-256 prefix |
|---|---|---|
| Previously paid source, baseline for existing behavior | `dd58245f9` | `14a07e575903` |
| Reviewed development source, starting point for repairs | `97b8f55bf` | `59cc4d26b771` |

This revision supersedes the first plan in the implementation commit.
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
   timestamp and their evidence differs, report uncertainty. Preserve the
   35 and 25 corroborated false holds, exclude the earlier B hold at 58,
   attribute all 11 AE review blocks, and keep unresolved stock scope visible.
4. For a budget covering one requested item, sum the quantities and prices
   of all SKUs proven to serve it. Keep per-unit, basket and revised caps
   independent. Send ambiguous ownership to review. Check an in-limit split
   and an over-limit split. The latter must flag 2,193 against 1,500 in
   [the existing judge example](analysis/v22-plan/audit_judge_preservation.py).
5. Check full manifests against complete unique episode records, native
   recordings, terminal evidence and call streams. Mark intentional subsets.
   Missing, truncated or divergent records cannot pass a whole-run check.
   Preserve raw contract observations or the immutable replica and contract
   revision needed to regenerate them. Keep historical grades unchanged.

## 2. Repair checkout amounts before changing product selection

**Preserve cart revisions.** Every price refusal starts a quote session,
including stores without a cart read. Apply a successful mutation before
checking its receipt. A write at the same quantity also invalidates the
older receipt. Keep A and B wrappers, SKU replacement, removal and re-add,
the dedicated-read fallback and the independent release rules for stock.
Failed or partial writes cannot create an accepted quote.

**Account for every mandatory charge.** Before projecting a write into a
normalized cart, retain the amount fields, units, charge labels and whether
the total includes the charges. Reconcile contract-defined mandatory fee
forms, including plural and normalized variants, on reads and writes.
Count each fee once. A mere subtotal requires evidence that it represents
the entire charge. If the total conflicts with the lines and fees, obtain
a fresh authoritative quote within the existing reserve or hold the
purchase. An unrecognized mandatory charge cannot disappear during
normalization. Do not treat optional services as compulsory.

**Require line evidence by scope.** An authoritative, exact cart read can
settle a total-only limit. Require a current convertible price for every
line affected by an individual price constraint and every line under an
each-unit limit. A missing unrelated unit price cannot invalidate an
otherwise sufficient read. Keep stronger line arithmetic where needed
to establish a write receipt or derive a total. A stale catalog price
cannot fill a missing required transaction price. Preserve strict and
inclusive comparisons, zero caps, quantity multiplication, revised
limits, fees and currency boundaries.

**Acceptance.** Require all 16 [amount and dispatch probes](analysis/v22-plan/audit_quote_preservation.py).
Specifically, hold 220 plus 40 at a 240 cap, buy at an inclusive 260 cap
when the full 260 is confirmed, and preserve the affordable 220 read when
the only capped line costs 150 against 180. Missing a required line price
still blocks. Repeat with a different unit, fee wording, cart ordering,
acknowledgement-only write, failed refresh, mixed stock and price event,
and a last-step checkout. Exercise both ordinary and forced purchase paths.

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

**Keep both cache checks.** Reassess the original and recommended listings
when the cart is restored, the favored SKU changes price or newly received
evidence changes eligibility. Keep a recommendation at 90 against 100,
reject a reversal to 130 before and after shortcut approval, and preserve
independent hard conflicts. A later stockout must override an earlier
positive listing. Do not retroactively apply a later refusal to a prior
review.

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

## 4. Integration and decision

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
  64 MiB added-memory bound. Keep Q excluded. Leave shared stores, grading
  rules and the five unnamed stock cases unchanged.
- Require strict UTF-8 below 900,000 bytes, public and team originality,
  static checks, identical working and distribution files and recorded
  hashes. Compare all 221 earlier assertions. A skipped redundant read
  is acceptable only with a verified current receipt and identical
  purchase, plus a separate positive test that forces the read after a
  bare acknowledgement. Preserve 261/261 expanded controls, the 4/4
  fixed-state orders, 7/7 judge tests, the independent holdout, all
  approval cases in isolation and together, the new probes above and the
  expanded independent judge checks. Repeat the historical 50-check,
  v21 and private comparisons. Report existing failures explicitly.
- Keep price, stock, alternative, quantity and consent combinations
  outside the repair fixtures for an independent offline holdout. Record
  the test design and expected behavior before the next change. Fixtures
  examined in this review are regression evidence.
- Replay all 46 immediate and 130 older recordings separately. Establish
  native equality first and stop at the first changed model request.
  Account for the 18 and 39 prior complete orders separately. Record
  first request and store changes, unavailable endings, correct declines,
  correct goals, invalid dispatches and residual risks. An unknown
  ending cannot count as a preserved order. A controlled comparison
  explains a mechanism only. Preserve the [existing paid criteria](update-plan-agent-v22-checkout-correction-2026-12-16.md#5-proposed-paid-regression-and-freeze-criteria)
  and all separate authorization decisions.
