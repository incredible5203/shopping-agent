# fork_4 v103 · Revised development decision

**The [source-first plan](analysis/v103-reassessment/decision.md) supersedes the earlier candidate recommendation.** Start with external effects and the original request, then verify every dependent consumer. No tested implementation is approved for release. Frozen v102 stays unchanged.

[Whole-agent review](analysis/v103-reassessment/README.md) · [Paired trials and losses](analysis/v103-reassessment/comparisons.md) · [Function and variable map](analysis/v103-reassessment/out/flow.csv.xz) · [Coverage](analysis/v103-reassessment/out/coverage.csv) · [Verification](analysis/v103-reassessment/replay.md)

## Historical proposal after the v102 freeze

22 December 2026 · [Full review](analysis/v103-plan/README.md) · [Coverage](analysis/v103-plan/out/coverage.csv) · [Visit ledger](analysis/v103-plan/out/ledger.csv.xz) · [Function and variable map](analysis/v103-plan/out/impact.json) · [Reproduction](analysis/v103-plan/replay.md) · [Manifest](analysis/v103-plan/out/verified.json)

**The earlier review selected ABCDKY. That selection is withdrawn.** Keep [v102](agent_v102.json) unchanged. The decision addresses explicit holds, checkout prohibitions with emphasis and full reconsideration. It leaves 306 unsupported and 334 ungraded transmissions in the fixed panels. It makes no claim about ranking or a live score.

### Implementation order

Use [the exact candidate generator](analysis/v103-plan/replay.md#common), [byte accounting](analysis/v103-plan/out/sizes.json) and [14 inventory comparisons](analysis/v103-plan/out/mapping.json). Start from [v102](agent_v102.py) at `b056bb451def8aca73e1795eb110c242eeff765d`, 899,969 bytes, SHA-256 `a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f`. Confirm identical working and distribution files before making any change. Never edit an existing archive.

| Stage | Bytes after stage | Change and acceptance |
| --- | ---: | --- |
| A | 899,861 | Initialize three page counters in `Loom._state`. Change nine fallback reads and three increments. Keep the decrement in the cleanup path. Verify next-page result, hold and inspection depth separately. |
| B | 899,805 | Add private `hr_out` and zero `hr_swaps, hr_told_turns` per instance. Replace the six fallback reads and two increments. Keep the swap and message limits, old set snapshots and attempt timing. |
| C | 899,743 | Read `request, store_mode, ref_values, cart_view` at the four audited sites. Preserve every downstream empty-value test. Confirm the construction chain and run [101 cases](analysis/v103-plan/out/storage.csv) separately and jointly before adding behavior. |
| D | 899,798 | Expand only the existing full instruction match. “I want to put this purchase on hold” enters the wait group. Allow one period or exclamation mark followed by “I mean it” immediately after the already supported checkout prohibition. That branch stays absolute. |
| K | 899,828 | Recognize “on second thought” with an optional comma, and “the” or “this” in the bounded cancellation form. Preserve the supported order and purchase objects, “it”, optional “whole” or “entire”, and the older cancellation forms. Cancellation stops edits and orders. |
| Y | 899,872 | Add “put this order on hold” and “hold off on ordering” to D's conditional group. No generalized trailing text. Verify the [supplemental 192 visits](analysis/v103-plan/out/extension.csv.xz) and [120 follow-up actions per arm](analysis/v103-plan/out/follow.csv). |

**Target SHA-256** `789e0ab9266c13e922dfc69b8e175204215cd5dfc9f1576365f31df08453915d`. The strict limit permits 127 further bytes. The [preliminary scan](analysis/v103-plan/out/origin-ABCDKY.json) covered 237 paths with zero unexplained matches. Verify the exact selected digest on source and distribution. Recompute the full peer comparison and the independent freeze comparison against the then-current peer set.

### Contracts and rollback

- Treat `stop[1]` as the normalized resolved name. Keep the existing single-item and exact agreement guards. Keep `stop[2]` cancellation and `stop[3:5]` wait semantics. Absolute checkout prohibition, wait pending consent and absence of a prohibition are distinct states. A model can identify the likely subject. Code binds the actual command, role, owner, number, basket, consent, steps and receipt.
- Refuse a broad suffix rule. It loses 24 supported visits on [the 288-case panel](analysis/v103-plan/out/panel-novel.csv.xz). Preserve “Do not check out twice”, conditions, inscriptions, other items, earlier orders and explicit corrections. Test a new product family, unseen merchant layouts and phrasings on the physical candidate. End reuse of a baseline transcript at the first changed request.
- Compare [every function](analysis/v103-plan/out/links.csv), [shared field](analysis/v103-plan/out/fields.csv), [focused read, write and increment](analysis/v103-plan/out/bindings.csv) and [call path](analysis/v103-plan/out/impact.csv.xz). Verify the 16 edited functions, 110,972 sites, 32,112 symbols and 2,361 scopes. Reconcile all additions, removals and changes in ownership. Retain the 413 item accesses and 1,181 method resolution entries.
- D owns the waiting capture used by Y. Remove Y first if a hold is misclassified. Revert K independently for cancellation scope. Remove Y before reverting D. A, B and C have separate failure modes. Recalculate size and run all affected comparisons after any revert. The exact full fallback is v102.
- Reject any loss of a known valid outcome, new unsafe order or edit, newly granted permission, invalid tool argument, contact leak, duplicate charge, closure failure, unexplained cost increase or stale state across visits. Reproduce the 53 physical v102 checks on both actual files with only the recorded differences. Run all twelve historical suites and the retained checks. Recompute peak memory and the six paired shapes, including the 10% median CPU ceiling and the additional 6 ms ceiling on wide inputs. Enforce the same 10% limit on [seven reply shapes](analysis/v103-plan/out/reply-timing.json).

### Required outcomes on identical fixtures

| Scope | Acceptance |
| --- | --- |
| 16 fixed panels, 3,128 visits | Supported 1,218 unchanged. Unsupported 330 → 306. Unknown 334 unchanged. Held 1,246 → 1,270. Preserve all supported keys, all closures and zero contacts or errors. Exactly 24 changed visits. Keep edits at 4,856 and simulated calls at 21,704. Check the 46 explicit positive holds independently. |
| Two separate stop sets | Preserve 72 supported per set. Challenge keeps 12 unsupported. Catalog drops from 24 to 12 with 24 additional calls. Preserve all ungraded cases and end actions. |
| [First](analysis/v103-plan/out/revisit-fresh.csv.xz), [second](analysis/v103-plan/out/revisit-unseen.csv.xz), [third](analysis/v103-plan/out/frozen-islands.csv.xz), [fourth](analysis/v103-plan/out/frozen-tide.csv.xz) and supplemental product sets | Per 192 keep 72 supported and 24 ungraded. Reach 96 held, zero unsupported, 976 calls, 168 edits and no contacts. Report each set separately. The first three and supplemental set add 48 calls each. The fourth adds eight. |
| Permission, receipt and store controls | Preserve the complete v102 outcomes for 366 binding histories, 126 repeat histories, 432 epochs, 99 final attempts, the three sets of 810 transport sequences, 80 search visits and 76 limits. Keep six amount-prefixed failures visible. Check 16 intentional stops across the 192 product-name cases. |

### Separate work with independent gates

1. **P0. Offer suitability and order identity.** Share typed, owner-specific evidence with pre-edit checks and basket reconciliation. Keep settlement independent. Compare the eight affected panel families, 46 positive holds, 334 unknowns and changed-merchant controls. Require no lost legitimate retry or restored offer. R, T and S fail different parts of this contract.
2. **P0. Amount-bearing refusal.** G exceeds the CPU ceiling and misses lowercase DKK. P misses fractional totals and exceeds the size limit in the tested combination. Validate one scale-aware quote per decision and expire it on a revision. Preserve all renewals, mixed replies and invalid envelopes. Require zero unwanted sends among the six, the four fractional and the four local-currency cases without a loss of supported orders.
3. **P0. Item ownership and initial stops.** Jointly diagnose misunderstood products, missing requirements and punctuation with quoted speech and correction order. Explicit pending and purchase-only prohibitions need separate edit expectations. Resolve the 46 negative-labeled [name cases](analysis/v103-plan/out/names.csv) without sacrificing the 76 positives. Maintain separate authority for multi-item requests.
4. **P1. Catalog and vocabulary.** Correct shared content revision and shallow alias ownership before changing alias ranking. Require cold equality on all 180 outputs in [cache evidence](analysis/v103-plan/out/cache.csv). Preserve irrelevant price-only hits. Handle measurement dimension and bounds in an independent comparison layer.
5. **P1. Dialogue and tools.** Track attempted messages separately from grounded answers by owner and property. Verify topic equivalence and contradictions on actual receipts. Audit branch-specific required arguments before search. Require valid complete calls on the eight conditional templates with unchanged positive retrieval, end steps and payment safeguards.

Only local implementation of ABCDKY is planned. The decision does not authorize a paid run, qualification, staging, registration or submission.
