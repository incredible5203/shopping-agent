# Fork 2 v24 follow-up plan and regression review

December 17, 2026 · [Development build](build-log-agent-v24-Codex.md) · [Experiments and reproduction](analysis/v24-plan/README.md)

**Decision.** Fix incorrect purchases caused by the scope of quantity instructions first. In the first implementation, reserve the available space for that change and its safeguards. Preserve the current cart refresh, approval checks, strict field matching and question ranking. Review the smaller follow-ups independently after the purchase fix passes.

The control is commit `2c76c52818e160c0598fcd3d023a6b9f127d6d50`, [working v24](agent.py) with SHA-256 `cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926`. [v22](agent_v22.py) remains available and [v23](agent_v23.py) stays frozen. This review changes only analysis files and documentation. No paid calls, service check, freeze or submission took place. The service did not identify the cause of the reported v23 rejection. Its acceptance of v24 remains unknown.

| Order | Proposed work | Decision from the experiments |
|---|---|---|
| Preparation | Recover space with independently tested edits | Up to 1,091 bytes saved. Recheck compatibility before removing diagnostics. |
| 1 | Apply same-listing, distinct-listing and flexible quantities to the right request group | Highest priority. Two common item representations each permitted 40 incorrect purchases in the same 240 constructed layouts. |
| 2 | Avoid asking permission for a verified unaffordable order | Limit to a single, unambiguous permission duty. A broader check suppressed a required total notice. |
| 3 | Investigate related product fields | Use hints to select an informative read. Both proposals to accept hints as proof bought unsupported items. |
| 4 | Reduce redundant contacts | Keep the current schedule and ranking. Only test exact repeats of a resolved request. |

These are matched offline comparisons. The test distribution deliberately includes difficult states. The counts measure consequences under those conditions and cannot estimate their live frequency.

## 1. Preserve what already works while making room

[Space measurements](analysis/v24-plan/space-Codex.json) use a maximum of 899,999 bytes. The working file is 899,289 bytes, leaving 710. The combined scratch source is 898,198 bytes, leaving 1,801. This is the maximum measured headroom before any functional edit.

| Separate trial | Saved bytes | What to check before using it |
|---|---:|---|
| Share six constructions of the current held basket | 242 | Preserve ID order, one quantity lookup per ID and the existing zero filter. Test isolated adapters, writes awaiting confirmation and refreshed quotes. |
| Remove 41 annotations on local empty collections | 570 | The nested compiled code comparison agrees. Leave class fields, signatures and any useful non-obvious type information intact. |
| Remove three write-only attributes and `over_stated_limit` | 279 | Check external diagnostic consumers. Keep version-specific callers on their frozen source. Leave any externally needed member in place. |

Each edit and their combination matched all 54 [normalized comparisons](analysis/v24-plan/space-comparison-Codex.json). This includes 49 current invocations and five historical diagnostics with existing failures. Each source also passed its own seeded cases. The combined trial preserved the item-scope study, including its faults. For all 176 archived episodes its two-clock summaries and four aggregates matched the v24 replay byte for byte after the manifest. Some comparisons stop before an ending. These results establish parity on the observed paths only.

Start with sharing and locally redundant annotations, which together would leave 1,522 bytes. Rebuild and measure that pair before using it. Remove diagnostics only where their callers have been checked. If the purchase fix cannot fit, defer the optional work and find another independently measurable simplification. Keep the existing safety checks, readable source and full test expectations.

## 2. Make quantities and listing identity agree from selection through checkout

### Reproduced failure

In the [scope study](analysis/v24-plan/scope-Codex.json), a shopper requests two different blue cardigans from two distinct listings. With one request entry of quantity two, v24 accepts two units of the same listing and rejects one unit from each of two listings. Splitting every quantity into separate entries fixes that example. It also lets a same-listing pair split across two IDs when an unrelated cap is added. Neither representation alone is safe.

The experiment presents the same 128 valid and 112 invalid baskets to each arm. It uses two unrelated product families, two insertion orders and both direct checkout and forced finish. It supplies the item records and tests an existing cart. The rows are paired alternatives and must not be added together.

| Item representation or intervention | Correct orders | Correct blocks | Wrong purchases | Missed valid orders |
|---|---:|---:|---:|---:|
| v24 with one quantity per requested group | 40 | 72 | 40 | 88 |
| v24 with one record per unit | 104 | 72 | 40 | 24 |
| Supply the correct grouping and choose a representation for each relation | 120 | 112 | 0 | 8 |
| Also run the existing integer allocator independently for each disjoint group | 128 | 112 | 0 | 0 |

All 192 veto checks across the four arms held when stock, budget or permission failed. The last two arms are feasibility tests with supplied relationships. They do not prove that the agent can infer the relationships, construct the right basket from empty, or handle overlapping candidate groups. The remaining eight misses in the third arm pair a distinct group with a flexible group. A basket-wide restriction unnecessarily forces both groups to split.

### Repair sequence

1. **Retain the original request owner.** Record the requested count and the scope of an explicit relation before line diagnostics run. Keep identifiers stable for later corrections, exclusions, choices, price caps and approval. Distinguish “same listing” from “same color” and “different listings” from “different sizes”. Only allow a flexible mix when supported by the request. An ambiguous reference must never authorize a disputed basket. Clarify if permitted and affordable.
2. **Use one allocation decision.** [Line diagnostics](agent.py#L12480) currently reject multiple uniquely owned lines and check quantity per line. [Final assignment](agent.py#L14070) can accept a unique mapping before testing distinctness. It considers sameness only when all item names agree and passes a single distinctness flag to the whole solver. Check relations before that shortcut. Replace only the incompatible quantity diagnostics with the same group result used at purchase. Keep the existing wrong-kind, forbidden-value, price, stock and pointer checks.
3. **Conserve units.** Reuse [integer allocation](agent.py#L11609) independently only if candidate ownership is disjoint. A repeated listing contributes its actual units once. For overlapping owners, require one jointly feasible assignment with each group's identity constraints. Keep the existing solver for unaffected requests. Hold a constrained overlap if feasibility cannot be established within bounds. Never allocate one unit twice, expand arbitrary quantities into individual records or evade the 4,096-pair limit by partitioning.
4. **Apply the result before proposing and before charging.** [Basket construction](agent.py#L14835) currently chooses one ID per item then merges quantities. Allow a bounded choice of IDs per group, validate the merged basket, preserve cheapest eligible alternatives and reserve enough steps for writes, rereads, approval and finish. Revalidate on [every purchase path](agent.py#L14099), including short routes and recovery. A changed ID, quantity, fee, charge or shopper instruction must invalidate affected evidence and permission.

**Acceptance.** Run both original representations through the unmodified candidate entry points with no supplied group labels or solver replacement. Require all 128 valid orders and 112 blocks in each arm, exact IDs, units, charge and terminal action, with zero veto failures. Add a separate text-to-cart suite covering unseen wording and categories, negation, later corrections, same titles with different IDs, repeated categories, independent constraints, ambiguous ownership, missing evidence and quantities above two. Start empty as well as prefilled. Cross with per-item and aggregate budgets, fees, replacements and last-step paths. Use an independent small exhaustive oracle for overlapping groups. Preserve all prior unconstrained successes and safe refusals. Unresolved constrained overlaps remain a documented gap until tested.

## 3. Preserve recovery information and protect customer instructions

The [refusal study](analysis/v24-plan/recovery-frontier-Codex.json) compares 672 states per arm. Frozen v23 and working v24 produced identical store calls, 156 orders and no invalid or unfinished results under the fixture's checks. With an eligible replacement, reprice, stock loss and a combined change needed at least 4, 5 and 5 remaining actions respectively. Renewed approval raised those minima to 5, 6 and 6. These are observed limits for the scripted store.

| Intervention against v24 | New orders | Lost orders | Different purchased ID | Decision |
|---|---:|---:|---:|---|
| Skip a cart read after a stock refusal | 2 | 111 | 9 | Reject. The cart can report that the original item is back in stock. |
| Skip only with a proven replacement and just enough actions | 1 | 6 | 1 | Reject. Having an alternative does not establish that the earlier offer is gone. |
| Check a fresh payable amount before asking for permission | 0 | 0 | 0 | Test only the limited version below. |

The cap was 2,000 cents. v24 asked for permission at 2,300 cents 106 times, split between 52 price changes and 54 joint changes. No such order was placed. Suppressing those requests reduced post-refusal actions from 1,855 to 1,749 and stub model attempts from 2,462 to 2,154. This measures saved work in a scripted environment. It demonstrates no additional completed orders or monetary savings.

**A second test changed the recommendation.** The broad check before [the order gate](agent.py#L11321) suppressed the total notice when both notice and approval were required. The [18 gate observations](analysis/v24-plan/notice-Codex.jsonl) cover three duties, two prices and three arms. Limiting the check to a single known approval duty preserved all original notices and below-cap messages. It leaves the original mixed-duty approval question in place. These observations measure messages before checkout. A successful gate alone cannot authorize an over-budget purchase.

Implement only if the active duty is unambiguously permission alone, the cart revision and lines match a fresh authoritative quote, the applicable unit and limit are known, and the final amount including mandatory fees definitely exceeds that limit. Use a structured spending decision from [the budget check](agent.py#L2936). The experiment identifies its fixture instruction and inspects a reason string. Neither is a production classifier. Keep tell-only, combined duties, renegotiation, refusals, withdrawals, unclear currency, missing fees, changed limits and later cheaper quotes on the existing path. Do not mark skipped approval complete. Recheck a repaired order under its own terms.

Require identical purchases, declines and charged amounts across the 672 cases, no requests for the 106 impossible approvals, all notices preserved and no lost recovery when a later quote becomes affordable. Repeat on changed item caps, tax and delivery, contradictory totals, approval with conditions, genuinely unavailable messages and a quote that changes between the read and the question.

## 4. Keep product discovery separate from proof

The [field experiment](analysis/v24-plan/alias-Codex.jsonl) loads 112 records from a real eyewear shelf, then calls the local finish path. With an empty cart, `frame style: rimless` proves none of seven labelled correct listings and leads to a decline. Both `frame` and `frame type` prove all seven and produce a labelled correct order. With a correct listing already held, all three arms keep that purchase. The experiment supplies the shelf state directly. The original shopping trajectory remains untested.

| Proof rule | Labelled matches for frame style | Positive transfer cases bought | Unsupported transfers bought |
|---|---:|---:|---:|
| Current [field binding](agent.py#L12404) | 0/7 | 0/4 | 0/6 |
| Require related field support on two same-aisle records | 7/7 | 4/4 | 6/6 |
| Also require pairs of agreeing values on a different subject | 0/7 | 2/4 | 3/6 |

The second arm offered 37 candidates, including 30 without labels, and chose one labelled correct listing. It also treated a valve spring as evidence about its housing, a finish as evidence about material and a shown model as the shipped model. It passed the 12 earlier field cases and 35 controls for conflicts, missing evidence, aisle, stock and price. Those controls alone would have missed the new mistakes. Reject both proof changes.

**Next experiment.** Allow a related field to suggest at most one detail read for an eligible item with unread or changed evidence, only when no strict candidate exists and the action, customer and finish reserves remain intact. Keep the original requirement. Recheck exact item ownership, contrary evidence, stock, price and the current revision. Never promote a hint into purchase evidence, an exclusion override or approval. Track an attempted read for the same item, requirement and revision.

The [detail-read experiment](analysis/v24-plan/discovery-Codex.jsonl) used nine extra reads. Three explicit matches produced the intended orders, six unchanged or conflicting details ended in declines and three one-step states skipped the read and declined. It does not show that the archived shelf has new evidence to reveal. Require a gain on previously unseen incomplete records before integration, zero unsupported transfers, preservation of direct matches and held orders, and no new reads when evidence is already complete.

## 5. Preserve useful follow-up questions

The [recorded plan study](analysis/v24-plan/questions-Codex.jsonl) fixes four plans per task. The qualifying comparison uses seven tasks and 40 seeds per plan. Practice uses six tasks once per plan. The optional two-message cap reduced qualifying contacts from 3,360 to 2,240 but reduced disclosures from 960/1,280 to 800/1,280. Practice fell from 24/32 to 14/32. There were 160 qualifying and ten practice losses with no gains.

On the one recorded choice task, stopping immediately after a choice saved 320 of 480 contacts while retaining 160/160 disclosures and captures. The [follow-up controls](analysis/v24-plan/secondary-Codex.jsonl) expose the weakness. With a second preference on message two or three, v24 bought the correct mug in 3/3 cases. A cap of two achieved 2/3 and stopping after the first choice achieved 1/3. The latter bought ceramic when the customer would have specified steel.

Reordering [offered choices](agent.py#L8134) by coverage preserved 13/13 purchases with fixed replies while changing 11 prompts. When the [reply depended on the question](analysis/v24-plan/synthetic-Codex.jsonl), each rank won two of four and every outcome changed. The new rank lost both sparse pack preferences and gained both container preferences. Reject the general rank change and both global stopping rules.

Keep [question selection](agent.py#L8543) unchanged unless the same item, field, displayed IDs and order, eligible terms and evidence revision were already resolved by a delivered answer. Test skipping that exact duplicate alone. A new field, correction, replacement, failure to deliver or changed price or availability must reopen the relevant question. Preserve required notices, approval reserves and optional fallback opportunities. Require zero per-run disclosure or correct-order losses, all 160 captures, all three follow-up controls, current sparse-field wins and a measurable reduction in genuinely repeated contacts.

## 6. Integration and rollback

Test each change alone against the same pinned control and again in combination. Keep all existing expectations. Compare each store ledger, displayed amount, approval sequence, prompt and ending, including correct refusals. Discard a change that loses an established valid order or permits an unsupported charge. Record intentional improvements separately. A net score gain cannot waive a lost safety case.

| Combined risk | Required check |
|---|---|
| Distinct pair beside a flexible pair, per-item limit and fee | Sum quantities once, preserve owner-specific caps and validate the final payable total. Reordering listings must preserve feasibility. |
| Repriced, replaced or restocked member of a group | Refresh the cart and eligibility, invalidate affected approvals, retain independent choices and honor any standing refusal. |
| Pending write and last action | An echo cannot confirm a write. Reconcile or end safely. No partial purchase may bypass the final allocation check. |
| Hint, later contradiction and answered choice | Invalidate stale evidence. Ask only if the affected choice reopened. Do not transfer a different field's answer. |
| Tight time or message budget | Skip optional discovery first. Preserve total notices, permission, cart verification and a terminal action. |

Rerun the [v24 checks](analysis/v24-build/README.md) with the candidate, including 48 transaction cases, 96 short routes, 25 choice envelopes, 117 monetary cases, both dispatch matrices, 74,896 small assignments, four extreme counts and 31 store controls. Repeat seeded cases with old and candidate digests, the 21 paging comparisons, archive-backed extensions and paired resource measurements. Record model attempts, prompt bytes, contacts, store actions, memory and elapsed time by path. Explain every extra action and reject budget overruns. Recheck size, source and distribution equality, provenance and local build results.

Replay the 46 recent and 130 earlier episodes on both clocks. On the original clock the present recent control has 18 equal traces, 20 changed requests and eight native mismatches. The earlier cohort has nine equal, 109 changed requests, ten native mismatches and two different endings. The [existing build record](build-log-agent-v24-Codex.md) separates the supplementary clock and its three changed endings. Stop at changed model requests. Only fresh authorized responses can settle those continuations. Preserve reproducible correct orders and declines, document all newly stopped traces, and keep the last passing source if any stage regresses. None of the behavioral trials here is an integrated release candidate.
