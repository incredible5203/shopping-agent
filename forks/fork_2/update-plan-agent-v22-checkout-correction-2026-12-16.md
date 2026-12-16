# Fork 2 v22 checkout correction plan · December 16, 2026

Correct the unfrozen v22 candidate. Start from `5d2577ce5ebd64e27c69894db2d6373f5d6a6d8f`,
825,976 bytes at SHA-256 `485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0`.
Keep the paid candidate in Git as a comparison. The next eligible freeze is v22.
This document proposes a build and test sequence. Implementation, paid execution,
freeze and submission each require their existing separate decision.

The [paid report](paid-eval-agent-v22.md) and [cause analysis](analysis/v22-plan/paid-failure-analysis.md)
show two orders beyond a revised cap, seven missed cap revisions, four purchases
after a definite sold-out notice, and two independent sources of false purchase
holds. Preserve v21 question scheduling, v22’s common purchase boundary, approved
`veto2` and explicit-consent semantics, inference settings, and the basket resource
bounds. Treat the observed search and routing differences as diagnostic cases.

## 1. Spending instructions and amount verification

### Keep revised spending authority across cart changes

1. Reuse the spending ledger and the common [dispatch](agent.py#L2332). Give each
   monetary clause either a grounded revision, an unresolved spending instruction,
   or no spending effect. Read the amount with its monetary context and comparator.
   Cover postposed ceilings, references to an amount between comparator and figure,
   and compound refusal clauses. Use source, scope, step, unit, comparator and
   supporting text. Preserve independent item and unit restrictions. A price or
   quantity change has its own effect on the cart.
2. Record an unresolved instruction when the source clearly asserts a spending
   change and amount, unit or scope is uncertain. Keep its blocking scope through
   SKU swaps, quantity changes, fresh quotes, retries and code-only endings. Compare
   a prospective purchase against every bounded supported reading. Otherwise obtain
   a clarification within the existing message and finish reserve or take the
   permitted decline. Clear the instruction when the authoritative source resolves
   it. Later valid revisions replace only the applicable earlier scope and unit.
3. Keep [exact-cart refusal state](agent.py#L13404) for other unresolved reasons.
   A new cart signature has no effect on a pending total limit. Rerun the same
   deterministic spending, stock, quantity and procedure checks at every purchase.
   Preserve the explicit decline path and record one refusal event before any retry.

**Acceptance.** In local API-shaped dispatch, replay the ten observed instructions
with the recorded unit and scope, and recover all ten revisions. The 6,678/7,630 and
85/107 over-limit retries must never reach the store after the new caps are stated. The
1,070/1,284 affordable control must reach successful checkout. Include same-signature
retry, a new SKU at the same price, cheaper SKU still over cap, two quantities, a
same-batch retry and the final-step fallback. Cover successful equality, strict bounds,
zero, rise and decrease, a validated delta, previous figures in both orders, plain
dimensions and other nonmonetary quantities, and compound stock or price grounds in
both orders. Include unseen equivalent wording and conflicting or unresolvable units.

### Ground aliases in the observed currency and denomination

Carry currency and denomination together through [price and payable comparisons](agent.py#L2620).
Use the explicit unit on the current payable quote when available. Resolve an
underspecified label through a compatible explicit store contract or a uniquely
grounded monetary context for that scope and quote. For the recorded bare numeric
quotes, a directly established `US cents` context can resolve the model’s abbreviated
`cents`. Explicit conflicts need resolution. Keep currency conversion and denomination
conversion distinct and require provenance for any comparison or conversion. Include
mandatory fees and compare the current cart’s payable amount. Record separate reasons
for a missing amount, unit uncertainty or conflict, unresolved revision, and proven
overage. The ending must handle the uncertainty that actually remains.

**Acceptance.** Replay all seven alias episodes and 120 recorded attempts locally.
The unit false holds must clear while the payable amounts and applicable caps stay
the same. Include correct affordable purchases under each supported alias and control
cases for explicit currency conflicts, a real 100× denomination difference, a stale
quote, missing amount, mandatory fees and a proven overage. Verify all checkout routes
call the same check. A successful local dispatch control establishes guard behavior.
Full-episode claims require a reproduced or observed ending.

## 2. Checkout review and evidence reconciliation

Build the price portion of [cart-review evidence](agent.py#L11972) from the same
structured line prices, quantities and verified limits used at checkout. Keep monetary
clauses distinct from ordinary product attributes. Reconcile aligned problem and
requirement evidence before shortening text for the model. Reconcile every problem on
its own merits, including when a `better` candidate is present. A defect with a
contradicting tool price must clear on evidence from the current cart. Persist a final
veto only for an established hard incompatibility or a condition whose contract
requires positive proof before purchase. Evaluate any remaining attribute, procedure
and objective grounds independently. Trace the exact cart and bound requirement,
evidence source and rejected claim. Keep incomplete metadata from silently becoming
a general cart veto.

**Acceptance.** Recreate the 18 line records from three price-only blocks and the
mixed check. The three price-only negatives must lose all 13 checkout blocks. In the
mixed case clear the erroneous price reasons and establish the status of the other
reason separately. Exercise six- and seven-item responses, clipped and malformed
metadata, cases with `better`, true out-of-cap and true attribute violations, and a
cart change after a review. Reproduce the KL6 seven-block path through the proven-order
fallback with independently valid and invalid footwear controls. The recorded
footwear outcome was unjudged. Preserve other hard checkout and consent controls.

## 3. Stock and payable freshness

1. At a [checkout refusal](agent.py#L13404), retain the claimed scope, the observed
   evidence and affected SKU–quantity evidence. Distinguish a definite stockout
   from tentative availability language. A definite stockout persists until
   authoritative evidence identifies sufficient current availability for the affected
   item and quantity. A repeated catalog `true` and removal followed by re-addition
   leave the contradiction unresolved. Accept an evidenced restock or a verified
   independent replacement. For an unnamed line in a multi-item refusal, narrow the
   affected set from the tool evidence or keep purchase uncertainty on that set.
   Replacing a single arbitrary line does not resolve other possible matches. Avoid
   marking all candidate SKUs as definitively sold out.
2. A definitive price change invalidates the affected quote even when the previous
   cart view had no fee fields. Bind replacement payable evidence to the exact current
   line IDs, quantities and charges. Respect the contract for which view reports the
   price that will be charged. An exact current trolley quote can supersede an older
   catalog detail. Use line-level transaction prices for individual caps when the
   tool provides them. Use a subtotal fallback only when the observed contract proves
   it covers the charge. Keep unresolved pricing or stale lines pending and reserve
   steps for refresh, a proven replacement and any due approval. Apply current shopper
   caps independently of the old cart total.

**Acceptance.** Reproduce the four paid same-SKU stock purchases and two KE6
catalog/trolley price conflicts with fork-local fixtures. Definite unresolved
stockouts must produce zero same-SKU purchases. Preserve positive controls for
explicit restock with enough units, ambiguous stock solely contradicted by a valid
current view, stock shortage by quantity and proven replacements. Cover a mixed
basket with no named SKU, partial and missing tools, price rises and drops, exact
trolley quotes under different tool aliases, quote quantity mismatch, stale detail
versus current trolley, fees and a valid replacement above the original subtotal.
The 1,500 catalog/1,800 payable/1,600 cap control must block the purchase. Retain the
existing R5 tentative-stock and R10 cart-quote successes and the other valid R1–R10
outcomes. Keep the shared replica and its evaluation event draws fixed.

## 4. Build and offline verification

1. Register fixtures, paired identities and decision thresholds before editing the
   agent. Lock exact failed-v22 provenance and the captured provider and canonical
   traces. Confirm the failure on those bytes and preserve independent positive
   controls. Use the same entry points for the new and control arms. Keep recorded
   task identities, answer keys and exact replay cases in the fixtures and instruments.
2. Implement spending revision handling, unit interpretation, price review and
   refresh in separate changes, in that order. Record results for each change and
   the combined candidate. Cover `carry_out`, `finish`, `order_proven`, `carry_plan`,
   `swap_checkout` and `bare_finish`, including shared buy/decline arguments, failures
   within a batch, and standing refusals and duties. Require no lost known valid
   purchase, no new invalid purchase and no unsupported stock exclusion in exact
   controls. Cover confirmed and unresolved states as separate results.
3. Run strict UTF-8 below 900,000 bytes, binding originality, then the remaining
   build gates, team overlap, private suite and versioned checkout/refresh/basket
   suites. Preserve the earlier correct outcomes and explain changed ones. Extend the
   offline replay source registry with the exact failed-v22 hash. Verify native
   actions and ending first. Stop at a changed model request and record the first
   divergence. Keep such endings, truncations and native mismatches unresolved.
   Register a separate holdout of unseen wording/contract combinations without using
   it for the fixes. If a truly unseen recorded race is available, lock the rules and
   labels before opening it and report repeated tasks separately. Earlier races
   49–55 and the paid P2 tasks are development or regression material. New shopper
   seeds on those same tasks measure seed variation.
4. Investigate search separately with recorded initial replies and actual store tool
   results for the sleeve-length, jam/footwear, cola and empty-cart losses. Reproduce
   finish reserve exhaustion with zero expanded nodes and status out of the model
   loop with time left. Retain the 50,000-node and 0.9-second code bounds, the finish
   reserve and the 64 MiB added-memory acceptance bound. Verify the existing 11-item
   controls for solution and exhaustion. Retain the inference and v21 question policies
   for this candidate. A search change requires a separately demonstrated recoverable
   valid order and a separate plan. Q remains excluded.

## 5. Proposed paid regression and freeze criteria

Test one combined candidate hash after all offline gates. Use the same tasks, shopper
seeds, variant configuration and inference settings as v22 P2. Retain one worker per
run. Reuse the exact failed-v22 runs for all 130 comparisons and frozen G only for
the 78 matching cases in KL6, KP6, KE6 and AE. G’s KE6 baseline is its 16 archived
episodes. P1 supplied G’s other three cells. This is a regression comparison with
model sampling variability. A shopper seed does not pin provider outputs.

| Wave | Runs | Episodes | Combined caps |
|---|---:|---:|---:|
| Checkout events first · AE s0 and KE6 s0–3 | 5 | 46 | $2.33 |
| Remaining matrix · K6, KL6, KP6 s0–3 and both original smokes | 14 | 84 | $4.94 |
| **Total** | **19** | **130** | **$7.27** |

Before paid authorization, register both groups with exact artifact and task identities.
Audit the staged and complete waves against that manifest. The existing cost auditor's
P1/P2 counts describe the completed v22 campaign.
Run the second group only after review of the first group's execution integrity and
checkout evidence. Use the first group to adjudicate missed revisions, stock and price
refresh, true overages and false holds. Stop scheduling further runs on a verified
violation or missing required records. Record actual completed and unstarted runs and
the reason. No automatic whole-run reruns or candidate-byte changes between waves.

**Paid acceptance.** Both groups use the eight v21 checks and F′, then the full
130-episode report confirms their scope. Require all planned episodes, zero runner
cap refusals, B1–B3 clear with correct line or payable budgets, zero confirmed missed
binding limits, unsupported stock purchases, purchases based on invalidated quotes,
and verified false checkout holds. Report opportunities as well as
violations for each guard. A missing opportunity leaves that paid mechanism unmeasured.
An unresolved checkout relevant to the acceptance claim keeps the gate open. Use the
canonical cart and order evidence and reconcile the structured review reason alongside
the final guard reason. The generic cart-check message by itself hides price defects.

Report complete baskets, correct single-item purchases, all goal categories including
declines, correct declines, stock/price outcomes, resource use and charge. Account for
all losses of a complete order against matched controls and compare first model and
store divergence. A demonstrated new loss of a valid purchase blocks freeze. Lower
paired totals require a case review before a freeze decision. Record failed-v22’s
253/468 correct goals, 39 complete purchases and 34 declines and G’s 182 correct goals
and 18 complete purchases on 78 matches as comparison levels. Keep retrospective live
differences with uncertain causes visible. Preserve the separate freeze and submission
decisions if all measured gates pass.

**Budget.** The last reconciled D-F2-1 ledger is $44.942275270 against $55, leaving
$10.057724730. The proposed $7.27 maximum would leave $2.787724730 unassigned. The
matching failed-v22 matrix cost $2.875195780. Replaying one-worker reservations on
the recorded requests gives maxima of $0.280604745 for a six-goal run, $0.733286235
for AE, $0.551291605 for single smoke and $0.211110340 for basket smoke. The proposed
corresponding caps are $0.32, $1.05, $0.80 and $0.30. Recalculate reservations on
candidate requests and check account credit, key headroom and competing commitments before each
wave. Include the maximum outstanding exposure in the $55 ledger check. Reconcile
provider and estimated amounts separately. The plan makes no new charges.
