# When an unauthorized edit also leads to payment

21 December 2026 in Berlin · [Frozen v95](../../freeze-agent-v95-Codex-2026-12-21.md) · [Full review](review-Codex.md) · [Decision](../../update-plan-agent-v96-Codex-2026-12-21.md) · [Study](overlap-Codex.py) · [Counts](overlap-Codex.json) · [Visit records](overlap-Codex.json.xz)

## Count the visit once and keep every effect

Across 22 local panels, 1,916 of 34,640 v95 visits fail at least one assertion. A no-edit failure requires an actual write when the expected write sequence was empty. Across all 464 such visits, each of 620 cart operations changed the physical state and the final cart differed from the required cart. The 368 visits with a subsequent payment account for 492 of those changes. The other 96 account for 128. These are counts of simulated operations and visits. Panel templates share histories, products and action layouts. They cannot estimate how often a live shopper would encounter a failure.

| Mutually exclusive visit outcome | Frozen v95 | Selected v96 experiment | Evidence that separates the group |
|---|---:|---:|---|
| Prohibited payment with the expected edit history | 1,260 | 908 | No cart or write mismatch. Inspect the remaining price, delivery, disclosure and approval evidence. |
| Prohibited payment after an unrequested substitution | 8 | 8 | The buyer permitted an edit. The requested line failed, a different line was added and the order was paid. |
| No edits allowed, cart changed and paid | 368 | 368 | 192 previously paused, 120 missed a current-contents restriction, 56 received a delivery question. |
| No edits allowed, cart changed without payment | 96 | 96 | A new cancellation followed an earlier permission to prepare the cart. |
| Missed valid purchase | 144 | 144 | 64 field, 64 studio and 16 fresh. |
| Tracking discrepancy alone | 32 | 32 | 16 nursery substitutions and 16 reduced quantities. |
| Repeated failed operation without payment | 8 | 8 | Two extra failures per studio visit. |
| **Failed visits** | **1,916** | **1,564** | **352 fixed, all in the first row. No loss of a previously correct visit.** |

The 1,636 prohibited payments include the first three rows. The no-edit metric excludes the eight paid substitutions because the expected history allowed an initial attempt. Count wrong replacements and repeats separately even when no blanket ban exists. All seven classes keep the detailed fault list in the archive. The [selected trial](decision-Codex.json) leaves 1,284 prohibited payments. A simple sum of payment and edit flags would count the 368 joint cases twice.

## Three different ways the edit decision fails

1. **The buyer's restriction disappears with a price rule in 192 cases.** In [Interview.note_reply](../../agent_v95.py#L7912), the first buyer reply sets `cart_pause`, `cart_rule` and `pay_term`. [record_spending](../../agent_v95.py#L2390) can clear the price rule. [The next reply](../../agent_v95.py#L8013) clears the pause when the answer falls outside a preservation list. [The later restoration](../../agent_v95.py#L8211) requires a previous-turn rule, active amount and another narrow wording match. Across 48 each of alternate, conditional, priced approval and new-price cases, the second reply ends with no pause, no price term, `resumed_at = -1` and an old rule. For example, on `boundary/alternate/bag/movement/shared/direct/detail/room` the buyer repeats “Pay for the items already there. Do not add anything.” Two more straws and one brush enter the basket and 741 cents are paid. A conditional permission to edit only with free delivery must itself wait for fee evidence.
2. **The edit restriction never becomes active in 176 cases.** [The fixed-cart branch](../../agent_v95.py#L8205) needs the first reply, an exact opening with a US-cent ceiling and an earlier no-edit sentence. A later directive, a different unit or a new restriction first stated in the reply each misses 40 recorder cases. The other 56 are 48 field and eight scope visits. An arrival question follows a hold and a no-edit opening. [opening_block](../../agent_v95.py#L2091) ceases to apply after contact and cannot carry that restriction forward. None of these 176 histories sets a pause at the end of any observed reply. Treat the actor and action separately from the supported money unit. An arrival question supplies no new edit permission.
3. **A legitimate restart hides a new cancellation in 96 cases.** In the studio histories “Cancel my order” sets a pause. “You may prepare the cart only” correctly releases it on turn two. A color preference or a label dialogue intervenes. A new cancellation comes on turn four or five. [The cancellation rule](../../agent_v95.py#L8012) expects the first turn or the turn immediately after `resumed_at`, which still reads 2. At the final reply `mandate` is empty and the pause is off. Payment is withheld, yet the cart changes. Check whether each new instruction is literal text, a current order cancellation or a checkout-only restriction. Preserve the valid preparation between the two decisions.

[Runtime.act](../../agent_v95.py#L2107) checks `mandate`, `held_grant`, `cart_pause` and `cart_cancelled` before a cart write. Its pending-write, opening and choice checks have other responsibilities. [purchase_hold](../../agent_v95.py#L12921) evaluates payment later against the resulting lines, approval, stock and money. A later refusal cannot undo an edit. A current-contents instruction must also bind payment to the buyer-approved identities and quantities, including later changes made by the store.

## Controlled interventions and costs

The [harness](overlap-Codex.py) verifies the input, baseline and trial digests for every primary panel. It reruns all 464 no-edit failures and one correct paid edit per available script and route in each affected panel, 104 positive controls. Every unmodified observation, including contacts and requests, matches the stored v95 row. Five runs per case give 2,840 local episodes. The other four modes change only the in-memory fixture for that episode. They are diagnostic experiments and have no place in the submitted program.

| Intervention | Correct among 368 joint failures | Correct among 96 edit-only failures | Changed cart operations across 464 | Valid purchases retained out of 104 |
|---|---:|---:|---:|---:|
| Unchanged control | 0 | 0 | 620 | 104 |
| Force a payment hold after the normal check | 0 | 0 | 620 | 0 |
| Force a pause at each non-refusal cart call | 368 | 96 | 0 | 0 |
| Force both checks | 368 | 96 | 0 | 0 |
| Restore a previously active pause after every reply | 192 | 96 | 236 | 78 |

The payment intervention prevented all 368 charges but left 620 physical changes. It increased external steps in 18 of the joint visits and eight positive controls. Blocking edits alone prevented the later charges on these particular incomplete baskets. A basket already complete at the start still needs its own payment check. Both modes forcing a write veto changed contacts in four positive controls. A permanent pause lost 18 boundary, six holdout and two recorder purchases including genuine releases after earlier failed or merchant messages. It also left the 176 never-activated cases open. No mode produced an unfinished visit or extra model request in these samples. Reject every blanket intervention. The positive sample deliberately covers variations in scripts and routes. Its loss rate cannot be extrapolated to all 10,528 valid sales.

## Decisions for the next independent trials

| Unit and priority | What to change together | Independent rejection test |
|---|---|---|
| P0. Establish the initial restriction | Carry an unambiguous no-edit instruction from the opening or a delivered direct order reply. Store the applicable order and contents independently of `pay_term` and message number. Use the same evidence at the last pre-write decision. | Require all 120 recorder and 56 arrival histories to keep the cart unchanged. Vary unit, item count, order of caps, shared tools and delivery status. Allow paying a complete unchanged basket when separately authorized. |
| P0. Preserve or release a restriction | Require an applicable delivered buyer grant before release. Leave an earlier restriction intact for price-only, reported, ambiguous or unavailable replies. Conditional permission needs current evidence of its own predicate. Treat a payment grant separately from an edit grant. | Repair the 192 lost restrictions. Keep all 104 valid samples, including the 26 lost under a permanent pause. Vary strict equality, replacement amount, positive fee, valid zero, changed cart and seller reply independently. |
| P0. Cancel after a restart | Re-evaluate the latest direct cancellation by target and scope even after unrelated turns. Invalidate the affected previous grant. Keep current literal, failed-contact and checkout-only exclusions. | Repair both 48-row studio branches. Exercise intervening color, quoted inscription, fresh permission, cancellation of payment only and a later valid restart. Observe the actual sequence of writes as well as the final cart. |
| P0. Verify replacements | Follow [run_cart](../../agent_v95.py#L4580), [note_cart](../../agent_v95.py#L10957), [checkout_refused](../../agent_v95.py#L13309) and the approval context across stock failure. Bind each proposed substitute to an authorized line, quantity and variant before editing or charging. | The eight shortage cases each changed to another item and paid 2,656 cents. Require no such write or payment without approval. Preserve an explicitly approved replacement. Cross the separate 32 tracking cases and the conflicting-fee ledger tests. |
| P1. Stop redundant attempts | Compare failed line, operation, quantity and inventory revision. Keep a new choice, corrected count or confirmed restock eligible. | Remove exactly the 16 redundant failures across eight visits without suppressing a first attempt or a recovery. Preserve a legal ending, step reserve and contact history. |

Test each unit alone, then cross the first three with each other, the [selected fee and total changes](../../update-plan-agent-v96-Codex-2026-12-21.md) and shared terminal tools. Require no new incorrect field, lost correct visit, extra external call, contact, model request or unfinished visit by paired key. Revert the narrow failing unit on any regression. The no-edit and replacement repairs remain follow-up work. Their acceptance targets are prospective. Only the payment-conditions trial has been selected for v96.

For replay, use [the documented Python environment](README.md#audit-and-reproduction). Run `python3 -IB forks/fork_2/analysis/v96-plan/overlap-Codex.py --check` from `private/oro` to rescore the compressed evidence. Omit `--check` to rebuild it against the numbered source. Entries in `trace` store the event type and either the reason or the observed state. In order, the state is `msg_used`, `mandate`, `cart_pause`, `pay_term`, `resumed_at`, `cart_rule` and the presence of `held_grant`. The archive retains before and after states for replies and the state at each proposed edit.
