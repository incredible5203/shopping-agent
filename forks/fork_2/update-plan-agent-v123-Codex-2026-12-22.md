# Train v123 decision after the v122 evaluation freeze

22 December 2026 in Berlin · [Frozen control](freeze-agent-v122-Codex-2026-12-22.md) · [Failure analysis](analysis/v123-plan/review-Codex.md) · [Evidence and reproduction](analysis/v123-plan/README-Codex.md) · [Case effects](analysis/v123-plan/effects-Codex.tsv) · [Experiment table](analysis/v123-plan/experiments-Codex.tsv)

## Decision

Use `pick/combined` as the v123 implementation reference for a bounded change to customer replies. Preserve an applicable amount and a pending decision independently, and honor an explicit payment veto following approval of an attribute. Leave the wider reservation, checkout renewal and cart policies out of this build. The current agent, distribution and freeze stay on v122. No live evaluation or submission is authorized by this plan.

| Source | Bytes | SHA-256 |
|---|---:|---|
| v122 at `2e37a521fb2cda8ee49f7f84436575ea3936be62` | 899,890 | `0db5081d4582d288d7199536aac25480148f7f64f59baf16e2337360092ad4a2` |
| Factoring control | 899,478 | `191c18ee2b9771b321293d81c80dc4ffab203df80f7c6910c7ed3602050ac291` |
| [v123 reference](analysis/v123-plan/decision-Codex.json) | 899,931 | `5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42` |

The [review](analysis/v123-plan/review-Codex.md) follows the 192 scripted agent-entry cases from the original question through the seller receipt. Of 60 wrong payments, 48 began when an omitted duty left the last question available to the preference interview. Twelve reached the formal gate and were misread as assent. Four additional visits wrongly retained a hold after genuine assent. The selected repair directly addresses the formal veto and the separately demonstrated errors in free-form replies. The first and third failures remain open.

## Implementation order and rollback

1. **Recover 412 bytes first.** [Factor the quote test](analysis/v123-plan/trials-Codex.py) into `Ending.has_quote` with the same nine presence and six absence checks. Re-evaluate the field at each use, including a zero step. [Extract the five refusal log calls](analysis/v123-plan/second-Codex.py) with the same 160-character bound and evaluate the reply once at each call. Share the existing hesitation pattern in the same function scope. [Reuse CartCheck.offer_tool](analysis/v123-plan/choice-Codex.py) at six lookups, keeping the role fallback and caller-specific grouping. Require exact reverse expansion, unchanged MRO, no state cache and equality on the factoring controls. If any helper changes tools, logging, a prompt or a result, revert that extraction and remeasure before proceeding.
2. **Preserve the price term on eligible replies.** In [Interview.apply_instruction](agent_v122.py#L8366), keep the pre-reply `lim` tuple, including exclusivity, only when source, question, turn and process checks pass and the new term is absent. Extend the existing normalized compound grants, reported speech, delivery forms and questions as tested in [the scoped design](analysis/v123-plan/selected-Codex.py). A new stricter amount, replacement condition and explicit waiver have their own rules. A retained ceiling supplies no authority. Revert this branch if any fresh condition is lost, a valid waiver is overwritten or a fee increase is charged above the limit.
3. **Keep a pending decision on demonstrated non-grants.** Check [the previous turn](agent_v122.py#L7997), `swap_at` and `cart_at` for replacement-specific holds. Recognize a single question, supported delay, future decision, denial of prior permission and assent followed by a pause. Preserve `stop`, the cart restriction, literal-copy mode, failed delivery, seller speech and event routing. Treat an approved order followed by a delivery question separately from a question about approval. Revert the affected rule if an affirmative correction, fresh grant or informational follow-up loses a previously valid purchase.
4. **Honor the formal payment veto.** Add only the [anchored compound refusal](analysis/v123-plan/order-Codex.py) to [CartGate.reply_holds](agent_v122.py#L10764). It requires the complete approval clause, sentence boundary and existing `PAY_VETO` expression. Return the original text so `note_reply`, `refused_baskets`, `approval_hold` and `gate` agree. The change must not grant payment or permission to edit. Revert independently to the tested `proposed/combined` behavior and revalidate if a quoted phrase, reversed clause, later grant or unrelated product causes a new failure. Keep the existing guarded finish until a separately tested stopping rule can prove no duties or writes remain.
5. **Build and verify once more.** Reconcile each changed name, scope, field, key and call edge on the actual source with [the selected graph](analysis/v123-plan/README-Codex.md). Re-run controls in both seller orders and isolated imports, the adverse alternatives, the frozen history, interruption and recovery checks, the common gate and independent comparison. The trial comparison covered 199 files after 354 public sources, with zero extra function or paragraph matches. Recompute against the current peer set at build time. Keep the file under 900,000 bytes, with working, distribution and numbered hashes equal. Any source adjustment reopens review. Preserve v122 if an acceptance condition fails.

## Acceptance on identical inputs

Require every previously correct action and outcome, no new error category on an existing failure, no new improper charge or edit, no extra customer contact, no new incomplete termination and no resource-limit breach. Preserve the seller ledger, question sequence and chronological proof. Case sets overlap. These scores cannot be summed or interpreted as competition performance.

| Local panel | v122 | Required reference result | Outstanding failure or invariant |
|---|---:|---:|---|
| Compound replies | 76/108 | 108/108 | Both money and scope are required |
| Earlier separate wording controls | 256/288 | 288/288 | No new conditional failures |
| New sequence matrix | 184/384 | 384/384 | Include both clause orders, new limits and waiver |
| Second set of 24 phrases | 84/288 | 164/288 | 124 improper payments remain |
| Agent entry, direct proposer | 128/192 | 140/192 | 48 improper payments and four misses |
| Agent entry across four price conditions | 200/384 | 220/384 | 156 permission or price failures and eight misses |
| Accounted entry across both tariffs | 256/384 | 268/384 | 48 permission failures and 68 misses |
| Other products, tariffs and contact limits | 144/240 | 144/240 | 80 permission failures and 16 misses |
| Original entry and expensive replay | 206/232 and 172/232 | Same | 26 unsuitable edits and 60 expensive-run omissions |
| Eleven stores, interleaved and separate | 3,880/3,880 | 3,880/3,880 | Only 252 internal ceiling snapshots in 64 visits may differ |
| Timing, later responses and transitions | 488/488, 112/112, 192/192 | Same | Preserve delayed and expired proof checks |
| Challenge and extra changes | 364/432, 300/384 | Same | 68 and 84 missed purchases |
| Product conditions and another appliance | 384/464, 286/384 | Same | No new wrong charge or edit |
| Restart, omitted need and property cross | 220/384, 152/288, 288/384 | Same | Keep the adverse sparse and quantity cases |
| Merchant direction and alternative item | 57/70, 104/104 | Same | Keep the 56 valid alternatives purchased |

Preserve 192/192 ceiling, 240/240 earlier unseen responses, 96/96 negations, 64/64 movement controls and all currently passing cases among the 1,288 boundaries. Preserve the 144 expiry observations including the unaltered control. The historical counts in the [review](analysis/v123-plan/review-Codex.md) are floors for the implementation recheck. The 39 existing boundary disagreements need separate repairs.

**Cost limit for the measured tradeoff.** The direct proposer adds 21 model requests on each corrected formal veto and none elsewhere. At the ordinary simulated rate the accounting lane adds 11 calls on each of 12 corrected visits, at most $0.00165 each or $0.01980 together. Keep the two-tariff total at or below 2,588 calls, 240 contacts, 1,200 seller steps and $2.71620. Keep the original 232-case ordinary replay at or below 2,010 calls, 232 contacts, 1,082 steps and $0.30150. Reject any increase on old successes. The direct and accounted proposers differ. All prices here are simulations.

## Separate work in priority order

| Priority and dependency | Next design and rejection condition |
|---|---|
| P0. Recover a missing approval duty without suppressing a real grant | Derive the outstanding order obligation from the original shopper clauses before optional questions. Keep required message count and waiting scope distinct. Re-evaluate the matching obligation on a delivered answer against item IDs, quantities, total, fee and revision. Test zero, one and two messages, no ask tool, conditional and copied requests, 502/503/504 cents and both term orders. The wider trial scored 368/384 but introduced eight new misses on previous failures and two on the 240-case panel. Require zero such new misses before accepting it. |
| P0. Quantity changes, stale product proof and legitimate restart | Establish merchant, variant, current quantity and patch semantics before computing the increase or removal. Rebuild evidence for changed fields even at constant ID and quantity. Invalidate only the affected read and approval proof. Keep cart permission, payment and customer cancellation independent. Require no lost reductions, no paid sparse contradictions, no repeated ambiguous write and no extra reads for unrelated changes. The literal proof trial recovers 40 joint cases but still depends on current evidence. |
| P0. Remaining unrecognized responses and repeated blocked checkout | Split clauses by actor, purpose, quoted span, negation, time and target. Ask a constrained clarification only when an essential decision is genuinely missing and capacity remains. Use a stable refusal and unchanged revision to end a blocked checkout only when disclosures, alternatives, queued writes and pending evidence are exhausted. Reject a short exit if it skips a valid alternative or required message. Test the 124 second-set failures and the 12 higher-cost vetoes together. |
| P1. Requirement ownership and episode state | Preserve original spans, item indices, count basis, accessory links, optional wishes and corrections before merging. Scope `_FIRST_SPELLING` to the episode and compare reversed input, reused worker and clean import. Reject changes that conflate two products, promote wishes, lose a constraint or change another store. |
| P1. Monetary agreement and physical comparisons | Resolve quote aliases, exact minor units, fees and strict bounds independently from physical dimensions, direction, case and pack basis. Test all 39 discrepancies against all 1,249 passing boundaries. Require consistent checks at search, edit and payment without transferring a ranking shortcut into confirmation. |
| P1. Audit history and unfamiliar stores | Replay failed, partial and delayed operations from the first effect. Add unknown schemas, mixed catalogs, nested bundles, shared exits and multi-item revision changes. Keep unobserved values explicit. Reopen each experiment when the proposer or store changes behavior. |

The tests support the selected reply changes within the listed boundaries. They leave the larger routing and product-proof defects unresolved. A later implementation must repeat the historical and independent build checks before any new freeze.
