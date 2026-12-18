# fork_5 · Frozen v9 review and v10 decision · 18 December 2026

**Implement three changes in the next development version.** Validate the authority of the assigned basket reader at dispatch. Separate availability from ordered quantity in both inference and parsing. Bind a limited class of additional shopper instructions to an observed product field and use the same proof at selection and checkout. Keep release on hold.

[Immutable source](agent_v9.py) · [Version record](agent_v9.json) · [Implementation checks](analysis/v9/README.md) · [Reproduction and trial key](analysis/v10-plan/README.md) · [Paired cases](analysis/v10-plan/effects.csv) · [Results](analysis/v10-plan/summary.json)

## 1. Evidence and limits

Build `5b7937aaa2f98c709e53c17d155bb7fbfdbcf513` and freeze `99ea234ef238fe4dfa5dc696a92f34415a6b856f` pin 849,561 bytes, SHA-256 `0d517997b66e372b8e01c858816b23aa5a2b58791c8d0a88f9077befcf08c654`. All three copies match. The [source map](analysis/v10-plan/dependencies.json) lists callers, calls, ranges and shared state for 1,124 functions and 518 attribute names. The behavioral evidence comes from actual entrypoint and dispatch traces, changed inputs and adverse controls.

V9 retains unresolved evidence across incremental edits and propagates suspicious status only down the path to the relevant cart. It preserves 163 clean baskets, recovers 163 complete but disputed baskets with one read each and prevents 163 incomplete payments. The last group still consists of 163 feasible refusals. The shop lost a line and no write was repeated. That distinction matters when judging recovery.

The new study covers 378 primary cases under 27 configurations, or 3,354 offline entrypoint runs. An additional 69 probes under 13 configurations test separate hypotheses. Earlier decisions use the same 540 underlying synthetic tasks in several ways. These frequencies have no direct interpretation as production probabilities. The last [paid history](analysis/v7-plan/exposure.csv) remains v5 with 89 correct orders, 40 correct refusals, 37 wrong purchases, 104 false refusals and 270 unfinished episodes. The 37 wrong purchases all had a basket read after the last edit. The unfinished cases stopped before a store action. Neither the new receipt logic nor the proposed reader changes establish a paid recovery for those earlier cases.

**Expected effect.** Extra shopper requirements and finding the correct item have the strongest plausible link to successful orders. Reader authority comes first because a misclassified action can change the store before the payment checks run. Stock handling prevents some contradictory payments and unnecessarily lost orders. A lower call count by itself gives weak evidence of a better outcome. The qualification threshold and live ranking remain unmeasured.

## 2. Two routes to the same reader have different authority

[`note_cart`](agent_v9.py#L11798) sets the cart generation, the local estimate and any outstanding uncertainty. There are three ways to use a tool assigned to `cart_view`.

| Route | Current checks and consequence |
|---|---|
| [`gate`](agent_v9.py#L11243) → [`verify_echo`](agent_v9.py#L11188) | Exact-property request, qualified edit, valid generation, no grants or conflicting state, sufficient time, exclusive reader, compatible name, description and empty schema. The one-read permission is consumed before dispatch. A validated full response must match the order, prices and total. |
| [`ending_gate`](agent_v9.py#L13775) → [`buy_holds`](agent_v9.py#L14129) → [`view_change`](agent_v9.py#L14172) | If the cart was touched and the last read predates the edit, the ordinary inspection can run with more than five steps left. It shapes an empty argument and invokes the assigned role. A tool with a consequential default can accept an empty object. The result becomes the current cart. |
| [`carry_out`](agent_v9.py#L14715) → [`act`](agent_v9.py#L2124) | A buyer can ask for the assigned reader directly. The general dispatcher protects terminal calls and restricted contacts. It does not independently prove a basket reader is read-only. |

With seven total steps and two inserts, five remain and the ordinary inspection is skipped. At eight steps, six remain and it can run before the narrow confirmation path. For example, a complete but disputed basket followed by a response carrying extra metadata ends in refusal at seven and in payment after an ordinary read at eight. The second outcome can be correct if the read is trustworthy. The authority of that read is the issue.

In the [reader ledger](analysis/v10-plan/read.json.xz), frozen v9 sent 18 calls across five descriptions advertising acceptance, charging, replacement, confirmation or transmission and one schema with a default checkout flag, each on three cart states. These are simulated calls. The fixtures return data without performing those side effects.

- R adds a description and schema check in the automatic path. It loses one valid descriptive shopping-bag read. F restores that wording. Both leave direct requests outside their checks.
- In the [separate dispatch controls](analysis/v10-plan/edges.json.xz), F still sends 24 of 24 direct requests. Applying the check in `act` with V sends the ten positively identified views. Twelve risky and two empty-description requests stop, both with and without named product evidence.
- V alone still invokes all ten tool names when the description is fixed and reassuring. Adding N admits four clear reader names. It holds four names that indicate a transaction or edit and two ambiguous names. Some stores may have safe tools with opaque names. The agent lacks proof for those aliases.

**Decision V + N.** Validate the assigned role, exclusive mapping, normalized tool name, unique read-only description and empty closed schema together at dispatch. Do this before the environment call. An unassigned or ambiguous terminal mapping stays blocked. Keep `verify_echo` stricter about timing, consent, prior reads and response contents. A recognized tool never proves the returned basket is complete. Do not broaden automatic reading or search. Check mixed roles, optional defaults and ordinary schema variants on held-out interfaces before release.

Of 105 paired reader cases, 21 histories change. All 18 risky calls stop. Payments fall from 56 to 49. Six now-held payments required a risky read and one required a reader with no description. Clean local orders, valid observed alternatives and the six delayed explicit read recoveries remain intact. Calls rise from 2,468 to 2,692 even as tool steps fall from 386 to 365. The extra cost is a reason to address repetitive proposals separately.

## 3. Availability, ordered units and a changing final offer

The [stock suite](analysis/v10-plan/stock.json.xz) separates three availability aliases, explicit order fields and live quotes. The order of operations explains the apparent contradiction.

1. [`learn_units`](agent_v9.py#L11529) intersects numeric fields equal to the sent count. A lone available count can accidentally become `units_key`.
2. [`read_basket`](agent_v9.py#L10518) recognizes words inside compound quantity labels. An ordered count of two beside an available count of two or five can look like two ordered counts. Conversely, an unreadable availability value may be skipped before the numeric scan.
3. [`order_view`](agent_v9.py#L10615) checks stock against the chosen quantity using the product row and selected aliases. [`basket_issue`](agent_v9.py#L10761) separately checks issues, evidence, quantities, ownership and budget. A later adequate quote does not establish how many units were ordered in the first place.

| Experiment | Observation | Decision |
|---|---|---|
| S ignores availability when counting ordered units | It recovers six valid cases but can pay with a negative, zero or short available quantity or conflicting stock fields. | Reject alone. |
| T also validates the stock values | Ten malformed payments stop. A lone available count can still be learned as the quantity. Availability above known stock also survives. | Incomplete. |
| U separates the aliases during learning and parsing and checks the stock bounds | Six valid purchases return. Eleven prior payments stop. Three previously sound purchases stay intact. | Select together. |

The eleven stops comprise nine text, Boolean or missing availability values, one explicit false availability and one receipt with no independently supported ordered count. Unreadable availability represents missing support. It does not by itself prove zero stock. The selected trial pays in nine of 57 cases and leaves 48. A lower payment count is expected in this deliberately adverse schedule. In the 37 previous stores, `reserved` becomes a valid payment and `stock-short` still refuses with a different diagnostic. The other 35 histories are identical.

**Decision U.** Recognize availability before inferring the ordered-count key or scanning quantity words. Validate each supplied count as a stock value with the right type, lower bound and agreement with the other availability fields. Compare with known numeric stock. Keep duplicate ordered quantities, charges, unknown totals, hidden stock and money conflicts blocked. A fresh, independently verified inventory update may supersede old stock only under a separately tested rule. Avoid adjusting the stock check without the learning change.

### A quote that still covers the order can violate another condition

[`offer_matches`](agent_v9.py#L2038) checks the fresh price, stock and orderability. [`same_projection`](agent_v9.py#L2252) requires the fixed fields of the stored offer to be identical. A changed stock count can make `unspelled` re-collect the detail-free quote and invalidate the field proof and approval. The existing logic sometimes refuses an otherwise adequate order.

Q preserves the previous fields when old and new counts are integers covering the order. It recovers two changed-stock cases. L also accepts a fractional count in the same fixture. In three separate requests the shopper required stock of six at checkout. The order required two. The fresh count was three. Q paid all three. G recognized two phrasings and still paid when the shopper asked for “at least six left”. **Exclude Q, L and G.** First bind any inventory condition, its owner, unit and time of application. Then test a real detail refresh, changed terms and renewed consent. A list of stock words does not establish absence of other constraints.

## 4. Extra shopper requirements must reach both decision points

[`field_requests`](agent_v9.py#L10711) recognizes a specific exact-property grammar. `next_question`, `send` and `bind_field` can resolve a named question. [`collect_fields`](agent_v9.py#L10670) retains the fields currently requested for the observed owner. [`reconsider_edit`](agent_v9.py#L14625) checks a possible replacement before an edit. [`field_issue`](agent_v9.py#L10743) checks direct proposals and the final basket. The model's brief can suppress advice while leaving a direct, incompatible product eligible. Approval for a total does not waive a second requirement.

[216 scripted cases](analysis/v10-plan/terms.json.xz) vary paper, binding and cover requirements, including blank evidence, conflicting values, alternative attribute names, preferences and inaccurate summaries. The property grade is separate from the minimum-price objective.

| Intervention | Verified purchases | Unsupported purchases | No qualifying product, held | Feasible refusals |
|---|---:|---:|---:|---:|
| Frozen v9 | 105 | 84 | 9 | 18 |
| M trusts the summary | 90 | 81 | 12 | 33 |
| A binds a guessed key from the request | 117 | 27 | 51 | 21 |
| B requires the brief and raw phrase to agree | 105 | 81 | 12 | 18 |
| C waits for an observed property key | 120 | 33 | 45 | 18 |
| I expands affirmative wording | 126 | 15 | 57 | 18 |
| CJ and the selected bundle | 126 | 15 | 57 | 18 |

M turns optional, conditional, absent or wrongly scoped wishes into hard requirements and loses 15 valid purchases. A loses three valid purchases where the evidence is under a different key. B misses the very omissions being investigated. I and CJ tie on this schedule. In a separate reversal, I retains a demand after the shopper withdraws it. CJ preserves the resulting valid order. It also recognizes a uniquely capitalized field, blocks the three earlier direct and suggested violations and keeps the valid replacement.

**Decision C + J.** Inside the existing named-property workflow, consider only one requested item and one matching category, before any cart mutation, approval or outstanding named question. Require an explicit, supported affirmative instruction at the end of the request and a unique corresponding observed attribute key. Preserve incompatible values as unresolved. Use the same scoped requirement for selection, alternatives and dispatch. A product field alone cannot create a duty. A model summary alone cannot create one either. The experiment is narrow and English-only. Multiple clauses, revisions, instructions about an accessory and inconsistent capitalization across rows need explicit controls before widening it.

The selected change keeps all 105 earlier verified purchases. Of 84 unsupported purchases, 21 become verified purchases and 48 stop. [Fifteen remain](analysis/v10-plan/remaining.csv). Nine use a shortened expression ending in “please” and six have no matching property key. A separate incompatible-with field is also insufficient evidence. The 18 feasible refusals arise from stale or overreaching brief terms suppressing a replacement. Three use a stale value and 15 attach an omitted, optional, negative, conditional or differently scoped duty. Keep correction of that summary separate. Do not bypass the proof required of the alternative.

## 5. Remaining independent problems

**Repeated blocked payment proposals.** [`turns`](agent_v9.py#L14958) resets its idle counter whenever the buyer emits a call. A rejected proposal can consume another model request while the store step remains unchanged. This is separate from a repeated transaction. The blocked histories have one terminal action. The scripted peak was 41 calls and 41,000 microdollars. D stops the current loop after two unchanged proposals and reduces calls to 1,489 from 2,468. It loses four of six late recoveries. Y waits for six and uses 1,629 calls but loses the tenth-proposal recovery. Reject both. Track the unresolved cause, cart generation, available legal read and genuine changes in evidence. Test targeted feedback and a bounded reserve before choosing an exit. Preserve [`purchase_pending` and the ending path](agent_v9.py#L14911) under an ambiguous terminal result.

**Missing-line repair.** A verified discrepancy establishes what the shop has. It does not establish which earlier write took effect or whether resending is safe. Keep all 163 missing-line refusals visible. Study explicit absolute-set semantics, a fresh complete cart, independent quantity proof, no earlier unresolved payment, stock and price revalidation and new approval. No generic retry.

**Selection and coverage.** The higher-price driver still has 61 nonminimum purchases and 81 false refusals. The [previous analysis](update-plan-agent-v9-Codex-2026-12-18.md) identified 135 apparent gains from price advice and counterexamples involving uncovered shopper duties. Reopening price substitution now would expose the remaining 15 unsupported purchases. Keep `more_listings`, buyer-controlled navigation and explicit edits. Separately test pagination, unseen alternatives, ties, currency and charges, multiple shelves, live freshness and the step reserve. A cooperative full-menu simulation gives no estimate of spontaneous follow-up. A profile may prioritize inspection but cannot certify product eligibility.

## 6. Implementation, acceptance and rollback

| Order | Work to keep together | Acceptance and rollback |
|---|---|---|
| 1 | V and N in `Runtime.act`, with the original narrow `verify_echo` contract retained | Zero of 18 risky calls, ten supported direct calls across the two property states and four of ten independently tested tool names. Preserve all six later buyer reads. If a valid alias regresses, change only its evidence rule and repeat all authority controls. Keep ambiguous operations blocked. |
| 2 | U across `CartLines.learn_units` and `CartGate.read_basket` | Recover the six healthy stock cases and the earlier reserved case. Stop the eleven unreliable receipts. Never keep a count-parser relaxation without the corresponding stock and inference checks. Roll back the two sides together. |
| 3 | C and J in `CartGate.collect_fields`, shared by existing selection and dispatch logic | Preserve 105 verified purchases, obtain 21 additional verified outcomes and stop 48 unsupported ones. Retain the withdrawal and alternate-key controls. If a new duty is inferred from a preference or the wrong owner, withdraw the expansion and preserve the original exact-field path. |
| 4 | Independent build and release checks | Repeat source, distribution, live peer, entrypoint, timing, budget, identity and model checks. Preserve the 48,855-microdollar limit. Reject new unauthorized actions, repeat endings or unexplained lost success. No experimental switch, fixture token or product identifier enters the implementation. |

The [in-memory selection](analysis/v10-plan/comparison.json) measures 852,440 bytes, an increase of 2,879. Four methods change and all 1,124 remain statically reachable. No new normalized function or long paragraph matches appeared against 460 distinct v9 peer digests. The [2,612 decision records](analysis/v10-plan/panel.json), [8,091 earlier records](analysis/v10-plan/restored.json), [25 sequences and 12 interactions](analysis/v10-plan/chains.json), [additional controls](analysis/v10-plan/extras.json) and [earlier histories](analysis/v10-plan/earlier.json) reproduce under the selected string. The 37-store differences are explicitly recorded.

**Release remains on hold.** The 15 unsupported purchases, missing-line recovery, price coverage, unverified reader aliases, approval timing and unanswered terminal outcomes require further evidence. Run independent interface tests and audit blocked finishes on graded real output before broadening hard restrictions. The opened practice tasks remain analysis material. No new paid evaluation, submission or v10 build was performed.
