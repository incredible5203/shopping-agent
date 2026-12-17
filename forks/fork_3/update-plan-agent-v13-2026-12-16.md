# fork_3 v13 plan for purchase decisions and recovery

December 16, 2026 · [V12 root causes](analysis/v12-review/README.md) · [Measured limits](analysis/v12-review/analysis.json) · [V12 build and retained strengths](build-log-agent-v12.md)

**Implementation recorded on December 16.** See the [v13 build and decision](build-log-agent-v13.md), [paired trials](analysis/v13-build/out/paired.json) and [independent review](analysis/v13-build/independent/legacy.md). The experiment remains isolated. The original targets below still apply.

**Decision after review — proceed only as an isolated experiment. Keep release on hold.** Start from the isolated v12 checkout at SHA-256 `9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3`. Preserve working v8 repair, its distribution, [designated v8 recovery](candidates/v8-recovery/record.json) and frozen v7 B. Leave the interview, search policy, model, tools, retry transport and spending configuration in place.

Resolve unauthorized effects and known product or budget errors first. Recover the eligible neighboring order or required decline in the same experiment. Treat any unexplained change in a working case as a reason to isolate the offending edit. A higher total cannot offset that change.

## 1. Decisions to record before changing code

Freeze the new **behavioral expectations** separately from the pinned v12 reproductions. Preserve the old readers and all reported disagreements. A reviewer should decide the ambiguous cases from the public shopper and store contracts before seeing a candidate result. For each proposal record the typed action and every field sent, current cart, applicable limit, payment, shopper reply, duties, message count, steps, model inputs and cost. Observe the first divergence as well as the final result.

| Current evidence | Proposed decision | Opposing case that must still work |
|---|---|---|
| A property from packaging or a sibling matches the requested value | It cannot prove a condition on the product. Seek relevant evidence if possible. | A matching selected product with different packaging still qualifies. |
| A shopper approves either of two colors | Accept either proved color for that same item when all other terms hold. | Alternative goods, quantities, owners or a later denial never count as a single approved proposal. |
| No matching approval for this proposal | Withhold this purchase. Try an allowed correction or clarification within the reserve. | A real request to wait stays open. A specific direction to close or a triggered fallback still closes after its duties. |
| A store offers an independent option | Require permission for that effect and validate any added amount. | Preserve explicit requests, neutral fields, selectors, references and the intended main operation. |
| A held item directly contradicts its own active requirement | Seek a proven replacement. Audit any broader hard exclusion on real graded proposals. | A missing attribute, an alternative variant or an ambiguous owner alone cannot exclude an ordinary candidate. |
| A current cart fails a strict cap | Compare feasible alternatives using the same scope and comparator. | Equality on an inclusive cap, valid quantities and already eligible baskets stay unchanged. |
| A checkout was refused | Carry forward each outstanding duty separately. | A new binding amount and any required fresh approval permit exactly one valid retry. |

## 2. Changes in dependency order

### A. Resolve effects before the shopper approves

[Option audit](analysis/v12-review/options/README.md) · [Recorded requests](analysis/v12-review/options/findings.json)

1. Classify the original documented operation and its relevant schema branches. Separate the operation selector, required merchant data and each independent optional effect. Demand current shopper evidence for that particular effect, recipient and scope. A generic approval of a basket, inferred argument, schema default or store recommendation supplies no such permission.
2. While constructing a proposal, use a documented neutral choice only if operation, type, references, variant and unrelated fields remain intact. Omit a field only if omission is valid and demonstrably neutral. If the meaning is unclear, the only default is positive or the field also controls the operation, do not guess. Preserve a lawful main action when separable. Otherwise seek clarification or hold. Recompute any fee or quote dependency before asking for approval.
3. Apply this when building an automatic ending and when preparing a direct or batch proposal. Validate again at `Cairn.act` after shaping and after a state-changing call. Reject a changed signed action and obtain a fresh proposal if feasible. Never silently rewrite it at dispatch. Preserve a single terminal operation per batch, the terminal prohibition in `KmAsk.act_now` and identical request envelopes for retries in `_store_call`.
4. Test three schemas across direct, batched and automatic paths, then review and rescue. Require zero unauthorized positives, including the 14 legacy declines and all nine denied buys and nine denied declines. Retain the requested positives and the safe false controls. Cross absent, required, reversed, nested, default-true, conflicting and opaque fields. Retain all 18 post-approval change blocks. All six automatic fallbacks in that matrix need a separate reason before any decline can go out.

**Rejected shortcut.** Always setting Boolean fields false can invert a purchase or decline. Removing required fields blocked nine legitimate primary declines. Even the narrow neutral replay changes thirteen previously matching archived payloads. Keep both the raw payload scores and a separately adjudicated effect record. Investigate every other change.

### B. Bind facts and permission to the same proposed purchase

[Property evidence](analysis/v12-review/property/README.md) · [Four identity comparisons](analysis/v12-review/signatures.json) · [Held-cart contradiction](analysis/v12-review/retry/README.md)

Use one read-only interpretation of an explicit property for a specified owner, line, selected variant, attribute and current evidence revision. Return supported, contradicted or unknown. Resolve source precedence from the store contract. Reconcile nested details and summaries by field. A stale summary cannot overwrite a newer detail. Treat unresolved conflicts, variants for sale, absent fields and unrelated matches as unknown. Do not mix the policy decisions that consume this result.

| Consumer | Supported | Contradicted | Unknown |
|---|---|---|---|
| Explicit approval condition | Continue all remaining checks. | Permission for this offer fails. | Seek evidence or clarification. Withhold an unapproved purchase. |
| Conditional spending change | Apply the scoped change and comparator. | Retain the applicable prior rule. | Never spend on an unproved increase. Keep the stricter possible limit until resolved. |
| Ordinary product preference or requirement | Preserve the match and ranking. | Consider a replacement. A hard exclusion needs direct evidence, active ownership and D20 support. | Keep ranking and evidence collection available. No blanket rejection. |

* Extend `stated_items` and the condition reader together. Consume only an unambiguous alternative between values of one attribute on one subject. For that alternative one proof suffices, all contradicted means false, and otherwise it is unknown. Require every independent condition. Continue validating the remaining count, goods, amount, unit, negation, later correction and approval text. Do not strip arbitrary “or” clauses or combine evidence across items.
* In `order_check` use the same assignment for quantities, requirements and local or subset budgets. A contradicted choice for one goal must still allow another lawful assignment. Preserve the bounded 256 attempts, alternative listings and explicit split rules. For a held green cup paired with a blue requirement, require a fitting replacement or a lawful non-purchase. Retain the blue twin through every route. Compare missing, multi-valued and corrected attributes, repeated cup goals and incidental “must be” wording about another product.
* Replace positional comparison of proposal data with explicit purchase fields and separately attributable changes. Include the resolved action, selected lines, quantities, bill and fees, applicable scoped conditions, consent evidence and incident revision. Scope any same-turn exception to the direct budget correction from the attributable reply. Recheck conditions and duties. Reject an intervening item, variant, charge, action, option or unrelated amendment. Leave display-only changes inert.
* Test direct and conditional raises and cuts, equality on both comparators, two similar goals, switched variants at equal prices, reversed enumeration and two messages in opposite orders. Keep the positive and negative approval controls. Run both clients' budget updates. The [four comparisons](analysis/v12-review/signatures.py) demonstrate that merely appending conditional caps would move the direct budget into `gate`'s positional comparison. The proposed field split avoids that defect. Fresh testing of real approval paths remains required.

### C. Separate permission to buy from permission to decline

Decide the meaning of the current shopper turn before testing a fallback. Resolve explicit cancellation, negation, target and timing consistently at reply capture, `veto`, `approval_proof` and the terminal action. The phrase “otherwise decline” is inactive when its condition succeeds. A missing property may activate an explicit “cannot verify” instruction. It cannot by itself prove a contrary value or activate an unrelated fallback.

1. Honor an active instruction to wait or to cancel the current purchase. A cancellation authorizes a matching close only where the store documents that operation. Do not buy, sign up for an extra, cancel another transaction or invent a required reference.
2. When a purchase is blocked, consider an allowed read, correction, replacement or targeted question while preserving steps for all due notices and the terminal action. Re-evaluate the exact offer after any change. Never continue shopping against a final cancellation.
3. Permit a decline for a matching direction, a proved fallback or an independently established end condition under the request and store contract. Preserve exhausted-category and stock handling, including eligible recovery first. A rejected proposal, exhausted messages, a stale bill or lack of time alone is insufficient. Verify each due notice, recipient and timing separately. Leave the request open if neither terminal operation is authorized and no legal step remains.
4. Use the same eligibility decision in `finish` and at final typed dispatch for direct, batch, review and rescue. Re-evaluate after a refused terminal attempt. Preserve the 13 original contrasts, including all six explicit fallback controls, and independently review all 56 expectations. Cross positive and negative conditions with fallback present, absent, negated or unrelated, zero to three messages, one to four steps and pending order or end notices. Require the exact intended terminal action, amount and side effects.

**Regression risk.** A blanket hold would lose required declines. A global search for cancellation words loses true approvals. Two old checks expect declines on unverified or conflicting conditions, two other checks expect silence on explicit cancellation. Preserve all raw outputs. Resolve the specific conflict using shopper intent and documented operation semantics before counting a prospective result.

### D. Compare entire baskets before changing the cart

[Paired 13-case diagnostic](analysis/v12-review/baskets.json) · [Existing first-quote and preview controls](analysis/v12-build/checks.py)

Route `review_plan` and `_v16_rescue_plan` through the same arithmetic for a candidate allocation that final `price_limit` uses for the current one. Pass an explicit immutable snapshot of lines, quantities, owner map, selected properties, scoped terms, comparable prices and applicable fees. Never call `order_check` from the property or cost helper. `order_check.assign` already calls `price_limit(trial)`. A callback would recurse or multiply the allocation limit. Keep reads, model calls, state writes and permission changes outside the comparison.

* Preserve the current candidate when valid under the requested objective. For a demonstrated breach, compare known eligible alternatives in current preference order. Include strict and inclusive currency bounds, per-unit, per-goal, selected subtotal and whole-order limits, quantities, fees, objective ties, currency and references. Keep linked goods and repeated categories consistent. A lower-bound estimate may show impossibility. A previous cart's total or discount cannot prove the price of its replacement.
* Reuse the bounded candidate traversal. If the cap is reached or prices, assignment or eligibility remain uncertain, distinguish that from proven exhaustion. Allow a targeted read only when justified by the existing budget. Do not harden a ranking heuristic into an exclusion.
* Before the first edit budget all necessary writes, binding read, required approval, notices, order and existing contingency. If they cannot fit, do not start a partial swap. Recheck actual quantities, price, buyer conditions and stock after every store response. A rejected write, superseding revision, changed fee or lost line invalidates the plan. Hold or recover using confirmed state. Preserve the existing single-terminal and no-duplicate-payment rules.
* Require one order at 20 for the strict 21 and inclusive 20 feasible cases, including reversed listing order and four remaining steps on the fixed-price mock. No edit when 21 already qualifies or when the cheapest known total is 20 and the bound is strictly less than 20. No order for absent, sold or wrong-color alternatives. With three steps preserve the reserve and avoid a partial swap. Judge any decline separately. Cross a fee that breaks the tie, a cheaper option that is sold, an unknown quote, an equal-price variant, rejected first and second edits and a legal alternate quantity. Preserve the seven earlier preview cases and all 32 first-quote routes.

### E. Keep retry safeguards while testing the ambiguous price instruction

[Retry contrasts and archive coverage](analysis/v12-review/retry/README.md)

Retain invalidation of prior purchase permission after a refusal. Separate a direct instruction to verify the current payable amount from an explicit change warning, an informational mention, a non-price refusal and an already verified quote. Test the narrow verification obligation first on paired mocks. Use one documented authoritative read when needed and affordable. Require binding cart, currency, quantities, revision and expiry. Do not infer the payable amount from an echo. Preserve incidental language, stock and procedure behavior. Measure isolated effects before promoting any new veto.

Keep the historical 47/48 and 72/73 comparisons intact. Do not reinstate the disputed retry at 10 using spent permission. Require success at 10 with sufficient fresh evidence and renewed approval, or no approval duty, and zero payment at 15 under a cap of 10. Repeat every crossed condition with and without a message, the stale, nonbinding, different-cart and sold controls, the nine scripted substitutions and the verified 925 history. Keep a price challenge without a binding quote blocked even when displayed prices remain at 1,539. The recorded payment was 1,753.

## 3. Independent challenge and integration controls

The independent design review identified four ways a proposed correction could introduce a regression. The plan above incorporates the following revisions.

| Original risk | Revision | Test that can reject the revision |
|---|---|---|
| A common property reader becomes a common exclusion policy. | Share evidence only. Keep the three consumers' policies separate. | Supply only packaging, optional variants or two plausible owners. Ordinary candidates remain available. No conditional approval or higher cap is inferred. |
| Changing extras at the last send invalidates the signed proposal or changes its operation. | Resolve effects before the quote and consent. Validate without mutation at dispatch. | Change one option between proposal and send in both directions. No stale purchase, spurious decline or newly positive option. |
| Including conditional caps shifts the positional comparison in `gate`. | Compare named purchase data and a limited same-reply change. | Direct increases and cuts still work. Conditional increases, cuts and a later reply change only the relevant scope. The four baseline traces demonstrate the regression in an append-only design. |
| Computing a trial budget re-enters allocation or reuses the wrong bill. | Pass the candidate assignment and its own evidence explicitly. | Exercise repeated owners, maximum assignment work and a superseded fee. No recursion, extra model call, altered state or reliance on an earlier cart's amount. |

**Build sequence.** First reproduce the pinned checkout and separately record behavioral expectations for every disputed old case. Build the unchanged-behavior refactor by itself. Compare A, B and E separately against that checkpoint. Within B compare evidence, approval identity and held-item handling separately. Test C alone and with A and B. Test D with the price and allocation helpers, then cross D with C and E. Compare each retained prefix and the integrated candidate with the same cases. Remove one change at a time from the integrated branch when a new outcome appears. Record the first affected proposal, action, reason and spend. Roll back the responsible change if a protected behavior cannot be restored. Keep evidence for rejected branches.

**Size and common code.** V12 has only **1,383** additional UTF-8 bytes under the strict limit. [Measured function spans](analysis/v12-review/analysis.json) include 886 bytes for `_condition`, 1,562 for `shortlist`, 1,720 for `review_plan` and 2,533 for `_v16_rescue_plan`. These are live code sizes. No saving is assumed. Replace overlapping condition, comparison and fallback logic in place and measure net change per step. The [inventory](analysis/v12-build/out/inventory.json) found zero unread module assignments, zero exact duplicate function groups, 23 exact and 18 additional normalized statement matches that can overlap. Require identical semantics, side effects, ownership and tests before sharing a block. Keep distinct client duties, proxy configuration, quantity retries, amendment history, signatures and observable fields. Do not remove active code just to fit.

Repeat the source and isolated distribution build twice. Require matching bytes below 900,000, D17, reachability, public originality and team checks, including inherited overlap attribution and additional working inputs. Keep remaining private overlap at zero. No copied private logic, packing, minification, fixture detection or diagnostic code in the artifact. A size failure leaves the branch isolated.

## 4. Preservation gates before any promotion

| Gate | Required comparison and rejection rule |
|---|---|
| Public purchase and refusal | Repeat both 202-case routes, the 70 earlier independent cases, the newer 42, [prior controls](analysis/v11-plan/controls.md), [v12 panels](analysis/v12-build/README.md) and all new [public contrasts](analysis/v12-review/README.md). Preserve each valid purchase, legitimate decline, required read, approval and notice. No unauthorized purchase or effect. Keep input-level differences visible on all 280 legacy cases, the historical suite and conflicting condition checks. No unexplained losses. Do not sum overlapping panels. |
| Shared behavior and resources | Repeat [94 observations](analysis/v12-build/out/shared.json) and the nine model admission, spend and room routines on both clients. Compare exact calls, time, step reserve, message budget, fallback, paging, search, spelling and price provenance. No additional call on an unchanged decision. Price any justified new call against the existing per-episode ceiling. |
| Recorded histories | Retain each of 441 ordinary successes in 634 episodes and 40 measured checkout successes. Keep all existing scored histories scorable, zero newly unmatched continuations and zero observed sold-line repurchases. Review all 29 ordinary differences and the existing 25 unscored checkout histories separately. Preserve the v7 B groups at 90/120 singles, 14/22 two to three goals, 2/11 four to five goals and 12/22 KL. The separate archival KL sample is 11/22 with 251 matched requests. Never borrow a reply after a changed request. A newly unscored prior success blocks promotion even if a public example improves. |
| D20 veto audit | Before changing a proposal, capture the same typed chronology and decision independently. Compare one reason at a time and the combination. Report isolated failures, passes, unknowns and overlaps. A new hard exclusion needs direct grounds and more graded failures than passes among isolated exposures. Missing or tied evidence leaves a new heuristic in ranking or observation only. Keep existing authority, charge and procedure safeguards. If a known violation still cannot be resolved, retain the hold. Separate 60 comparable and 27 incomparable accepted retry boundaries from the 25 unscored episodes. |
| D30 independent review | After pinning the new candidate, have an independent reviewer build unseen public variants. Start some with only the request and catalog. Include unknown offerings, reordered pages, a required question, one feasible neighbor, an unavailable goal and a legitimate cancellation. Measure discovery, owning the right item, proof, recovery, remaining steps and exact terminal effects separately. V12 demonstrations with prefilled carts cannot establish end-to-end recovery. |
| D43 under D34 | Use the independent operator, identical controls, adapters and driver, 360 pairs per script. Obtain approved aggregates and paired transitions only. Require no lost correct outcome or correct order against v9 through v12, zero no-action purchases, no newly wrong order or decline against those versions, zero process misses, invalid calls, errors, hangs or responder faults. Test the numeric screens below as well. Refer unexplained changes for independent review. |

**Feasibility after review.** The [paired bounds](analysis/v12-review/README.md#5-independent-comparison-and-limits-of-attribution) are necessary conditions. Retain the earlier floors of 321 and 475 and report the stricter v12 proposal separately.

| Script | V12 correct | Proposed minimum | Stops now / maximum | Additional correct after restoring every v9 success |
|---|---:|---:|---:|---:|
| No action | 298/720 | 324/720 | 55 / 29 | 25 |
| Read-only search | 413/720 | 504/720 | 51 / 26 | 66 |

Search must also recover at least 26 correct purchases to reach 141. Restoring the 24 lost purchases is insufficient. At least 17 of the 43 earlier wrong purchases now wrongly declined must become correct, even if all 26 available stops are assigned to that group. The gains may overlap. Simply converting every risky decline into a stop fails both coverage and correctness. These targets do not predict performance or reveal the cause of an individual protected result.

If all public corrections pass and independent results remain flat, keep the isolated build and hold release. Ask the independent reviewer to separate discovery, incomplete evidence, missed duties and recovery on fresh public contracts. Change search or ranking only in a separate measured experiment driven by a reproduced loss. Do not lower an approval, charge or inventory safeguard to chase a total.

**Cost and authorization.** D44 excludes a sealed practice run. Recalculate actual and worst-case spend for the exact candidate before any separate paid request. Retain the [earlier conditional sequence](update-plan-agent-v11-2026-12-16.md#5-cost-decision-and-reproducibility) for KL, J5, D37 and CE. No live call, freeze, submission or reassignment is part of this proposal.
