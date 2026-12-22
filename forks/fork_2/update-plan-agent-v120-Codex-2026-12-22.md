# Train v120 update decision after the v119 freeze

22 December 2026 in Berlin · [Frozen control](freeze-agent-v119-Codex-2026-12-22.md) · [End-to-end review](analysis/v120-plan/review-Codex.md) · [Case ledger](analysis/v120-plan/failures-Codex.tsv) · [Tests and source reconstruction](analysis/v120-plan/README-Codex.md)

**Decision.** Use the [bounded combination](analysis/v120-plan/scope-Codex.py) as the reference for the next local build. Its 899,963 bytes have SHA-256 `57e5c6d0354ed438d08cae918ada77371659de0f7db085c4046db38aaf62d0de`. Only 36 bytes remain under the strict limit. The installed source and distribution remain frozen v119 at `eb208498c75a41130db72be029d584d59c2c842e`. No v120 archive has been written. **External release remains blocked.**

## What qualifies for the next build

Use the generators in the order [initial](analysis/v120-plan/trials-Codex.py), [wider scope](analysis/v120-plan/revised-Codex.py), [repricing](analysis/v120-plan/final-Codex.py), [price and copy controls](analysis/v120-plan/choice-Codex.py) and [authority preservation](analysis/v120-plan/scope-Codex.py). The last generator reconstructs the preferred combination directly from v119. Intermediate programs include rejected alternatives. Recheck the [hashes](analysis/v120-plan/decision-Codex.json) before installing any bytes.

| Change | Function, state and exact boundary | Required protection and rollback |
|---|---|---|
| Keep the active amount when interpreting an answer | In `Interview.note_reply` snapshot `lim` before `Request.record_spending`. Restore a missing prior cap only on verified, unscheduled order questions with a supported equivalent grant, report, hesitation, wait or arrival question. When a supported conditional grant follows a lost limit, retain the tighter amount and strictness and set `term_turn`. | Leave explicit waivers and replacements operative. Preserve failed, seller-originated and scheduled channels. The blanket restore lost four and eight valid cases. Removing this stage also requires removing the dependent copy and negation changes. |
| Separate a live refusal from text to copy | Preserve an existing hold and limit on the tested personal denials. Save `paused` before ordinary reply handling. At an eligible copy declaration restore `ban, paused, lim`, using the existing one-to-three reply grammar only when `tag_left` does not already own the interval. Keep the existing delivery and source rules for consuming `copy_left`. | Recheck a real stop after the last literal and failed delivery within the interval. Two counters governing one instruction caused 48 extra edits in 64 targeted controls. If violated, revert the interval as one unit. Never ship the wider interval by itself. |
| Interpret spaced negation without waiving price | Derive `negated` only for the supported complete buyer response to an order question, no existing process or order event. Suppress the false cancellation match. Restore both the prior payment decision from `ban` and its ceiling from `lim`. | Never derive a new grant from negation. Preserve the active hold and check the amount again. Skipping the amount step lost four successful controls at a one-cent increase. Restoring price alone also introduced 16 wrong charges in the final 96 cases. Revert all three operations together. |
| Resolve operation direction consistently | Use `_movement` only for the exact two-value reverse remove/add vocabulary, preserving the original values and casing. Route `cart_calls, adding_calls, whole_removal, note_cart, cart_moves` through the same interpretation. Keep seller schemas immutable. | Test all five readers together with `fix_counts, count_keys, cart_sets, count_line` and the real store response. Preserve absolute sets, reductions, refused writes and missing counts. Revert the helper and all five consumers together on any disagreement. Other vocabularies require additional evidence. |

The semantic changes start at reply interpretation or operation decoding. They introduce no new model or merchant request type. The proposal makes 60 additional confirmed cart edits across 40 newly correct mixed visits. Twenty need one extra action and twenty need two. All of these steps complete previously missing preparations. The other 32 recoveries use the original number of steps. Keep the existing refusal and approval reserves. The [trace comparison](analysis/v120-plan/evidence-Codex.py) rejects an additional step outside a recovered case.

## Paired decision tests

Each denominator describes its own fixture. Some panels overlap. The mixed sample is a fixed regression set. Its score is unsuitable for projecting race accuracy.

| Test family | Frozen v119 | Proposed combination | Outstanding evidence |
|---|---:|---:|---|
| Mixed seller visits | 3,632/3,880 | 3,704/3,880 | 80 unauthorized payments, 40 unauthorized edits, 64 misses. Eight cases combine both unauthorized effects |
| Existing edit before or after a reply | 436/488 | 460/488 | 12 wrong edits, 16 misses |
| Later interruption | 88/112 | 96/112 | 16 wrong payments, 8 wrong edits with overlap |
| Keeping an order versus authorizing payment | 68/96 | 96/96 | Restoring only the limit lost 16 existing successes. Requiring a grant on the preceding turn yielded 76/96. These controls informed the final design |
| Permission and price | 144/192 | 192/192 | Includes legitimate waivers and strict replacement |
| Additional wordings used in design | 108/240 | 240/240 | These cases informed the later design |
| Additional adverse wordings | 140/288 | 232/288 | 44 wrong payments and 12 edits. Four earlier losses were corrected using this set |
| Filter conditions | 308/464 | 316/464 | 32 wrong payments and 136 edits with overlap |
| Appliance conditions | 176/384 | 200/384 | 42 wrong payments and 176 edits with overlap |
| Direction, missing counts, refusal and local state | 32/64 | 64/64 | Component-level seller contracts |
| Full entry with explicit consent and property/consent | 128/128 and 52/104 | unchanged | 52 unsuitable edits |
| Product revisions and quantity | 3,040/3,080 and 4,328/4,576 | unchanged | 40 missed orders and 248 quantity failures |
| Dialogue, chronology and protected cases | 4,569/8,597, 8,208/10,704 and 552/568 | unchanged | The two wider trials fell to 504/568 protected. The chosen treatment restores the original result |

All 72 mixed recoveries have a matching v119 failure. Aquarium cases contribute 16, isolated 16, boundary 8, prior holdout 8 and delayed 24. Across the 11 groups there are no newly lost successes, new error types, changed contact or model histories, increased simulated spend or unfinished visits. The 39,554 historical store visits retain all seller actions and results. Of 3,808 histories with internal differences, 80 also change the reason for withholding 168 attempts. Every such attempt remains undispatched. Of 3,080 product histories, 64 change only the internal digest. The independent 376 and 152 approval and condition histories remain equal to v119. Full entry replays including the accounting transport match on every observation. See the [paired scores](analysis/v120-plan/experiments-Codex.tsv).

The final source captures 42 changed and 14 added named records. Rebuild the [scope and field comparison](analysis/v120-plan/dependencies-Codex.py) after any byte change. If more capacity is needed, factor repeated literals separately with inverse syntax expansion. Recheck every alias, default, external key and method resolution. Do not remove a branch on the basis of missing trace coverage.

## Remaining work in order of risk

### 1. Treat customer instructions as separate decisions about editing and payment

The mixed panel still has 176 failed visits. Resolving the payment and edit authority problems has higher priority than adding more purchase attempts. Retain the current raw utterance, normalized clause boundaries, verified speaker, delivery, turn, live versus quoted status and basket context together. Compute independently whether preparation, replacement, payment or refusal is allowed. Resolve these values once per delivered instruction. A model may suggest the intended clause and reference. Code checks the evidence and scope. Missing or contradictory authorization must keep the affected action blocked.

* For the 40 preparation or repricing cases, replay `aqua/prepare-gap` and its linked, sparse, direct and finishing variants. After a stop, preparation-only can release the relevant edit. Preserve the payment prohibition and earlier amount. A later payment instruction needs fresh evidence for the current basket.
* For 64 restarts, track the specific cancellation that a new grant supersedes. Carry the prior charge restriction across preparation, an intervening question and the next fee update. Clear only the released prohibition. A universal cancellation block lost 312 valid cases in the [earlier controls](analysis/v119-architecture/experiments-Codex.tsv).
* For 24 reported-time cases, 16 lost pauses, 16 remaining literal cases, 8 subsequent stops and 8 spacing or timing cases, check the speaker, tense, quoted span, delivery, question and scope before updating `mandate, held_grant, cancelled_order, cart_pause, resumed_at, pay_term`. Preserve “I will pay myself”, a seller quoting a shopper, a genuine new grant and a new cancellation after copied text. Include multiple languages and unfamiliar polite negatives as fresh controls.
* Recheck every route to `Runtime.act`, including automatic recovery and shared actions. A withheld action must not create a pending write. Any added wrong charge, edit, missed valid order or unexplained veto reopens the decision. Keep this redesign separate from the bounded v120 reference.

### 2. Require current seller evidence before a positive edit

After resolving operation semantics, determine whether the write increases a line, decreases it, replaces a whole basket or remains ambiguous. Bind old counts to the current cart revision. Resolve pending edits before deriving a delta. For increases, require the correct item owner, current listing and variant, hard requirements, stock, price and compatibility. Use the same evidence in the direct, repair and finish paths. Allow safe reductions under their own policy. Never justify a new edit solely from an old checkout approval.

Pair this work with the seller revision reader. Preserve field path, variant, source and observation version. Retire omitted product fields only for proven replacements. Apply explicit patches selectively. Quarantine contradictions, a renamed block with unclear semantics or an unrelated shipping attribute. Invalidate `check_key`, the cached observation, the opening suppression, fit results and affected grant together. The [45-case trial](analysis/v119-architecture/increase-Codex.tsv) passes only with up to two reads and adds 27 reads. Require a demonstrated saving or a safe reserved read path before adoption. A single-read policy lost a valid action. Test sparse stores, absolute setters, deltas, existing lines, changed stock, unknown prior quantity and a last available step separately.

### 3. Establish independent numerical contracts

* Keep the original monetary decimal text, currency, declared exponent, strictness, scope, fee inclusion and quote revision. Sum exact values under the seller's precision rule. Check all applicable final-total aliases for contradictions and require reconciliation before a purchase. Test sub-cent units separately from two-decimal USD. The 70-case experiment rejects rounding an already converted float. Use consistent comparison in both `spending_hold` and `purchase_hold`. A pending, stale or incompatible quote requires a new observation.
* Preserve unit case and direction before normalization. Use exact dimension-aware conversions for comparisons and compatibility. Separate package count, capacity, per-item limits and aggregate quantities. Keep fuzzy candidates available to search. Assert strict and inclusive equality, bit versus byte, binary versus decimal, negative evidence and reversed unit order before using a candidate as proof. Numeric fixes can change eligible sets and must invalidate stale approvals. Roll back each monetary and dimensional reader independently.

### 4. Preserve requested lines through questioning and matching

Keep one identity per buyer occurrence before `merge_twins`. Record spans for item, variant, quantity, inner pack size, exclusions, preferences and fit endpoints. Permit a merge only when both records describe the same occurrence and compatible facts. Carry the complete mapping through `bind_fits, unmix, needs_now, owner_of, line_items, assignments_fit` and all question and budget keys. Test repeated products, accessories on the same shelf, one item with two constraints and a single requested set. Reset episode-local aliases when changing sellers. Compare fresh and warm state.

Reserve explicit obligations first. Ask an optional question only when it can alter eligibility or a required choice. Compare meaning, line, facts and purpose with prior questions. Do not equate different raw text with new information or a new answer with permission. Preserve original answers and a reference to the exact fact each revises. Measure contacts, reachable approval steps and unspent compulsory work for one- and two-message and failed-delivery cases.

### 5. Confirm the result and retry only when the evidence can change

For each attempted action, distinguish proposed, blocked, sent, accepted, refused and ambiguous. Bind each accepted line and receipt to the seller revision, buyer occurrence, quantity and charge. Count a prior improper operation even after repair. Permit a new attempt on changed evidence, a new buyer instruction or a confirmed unresolved observation. A missing reply requires reconciliation before resending. Test normal completion, `finish`, `bare_finish`, shared arguments, transport failure, cost pressure and the final step. Preserve valid delayed grants and avoid targetless repeated requests. The 24 unfinished chronology cases require separate causal traces.

## Acceptance and release

Before freezing the next implementation, reproduce the proposed bytes or fully reopen the comparison. Run forward, reverse, isolated and interleaved visits, the full historical and seller cases, entry profiles, adverse controls, both artifact checks and common builder. Check each group, all external arguments and attempts, completed obligations, first incorrect transition and resource ceilings. Replay new requests from their current state. The original, wider and repaired trials are available for rollback and causal comparison. Preserve the earlier reference only when all its measured gains and protections survive.

Live timing, real inference responses, arbitrary new schemas, languages, multi-buyer sessions, item bundles with substitutions and interrupted asynchronous writes remain unverified. No paid run or submission is authorized by this plan.
