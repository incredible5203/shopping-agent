# Basket coverage and the owner of a choice

December 17, 2026 · [Protocol](protocol-Codex.md) · [Position audit](coverage-Codex.py) · [Per-task results](coverage-Codex.json) · [Owner experiments](owner-Codex.py) · [Store receipts and replay limits](owner-Codex.json)

**Preserve current choice ownership and contact limits.** Asking about every item is impossible in these baskets. Removing modifiers from product names can change a valid group approval into a different question. Neither approach has a verified race benefit.

## How much information reached the shopper

The [v29 replay](grid-Codex.json) was exact under v30 and all trials in the primary grid. For the 14 baskets, join each actual contact to the task routed by the store and each grade to that same task ID. This is retrospective evaluation only. Positions are counted once per basket even if contacted twice. Parsed item indexes and the order of the final receipt are unsuitable substitutes for a routed ID.

| Basket result | Episodes | Positions | Contacts | Distinct positions contacted | Exhausted message limit |
|---|---:|---:|---:|---:|---:|
| Complete | 5 | 22 | 15 | 14 | 5 |
| Partial | 5 | 26 | 15 | 12 | 5 |
| Declined | 4 | 24 | 6 | 4 | 2 |

Every actual contact preceded the first quantity write or occurred on a path with no write. All 14 baskets allowed three messages. Each had four or six items. Requiring a dedicated exchange per position would have blocked every successful basket on the recorded evidence. This arithmetic screen makes no prediction about how a model would replan.

- Of the 37 credited positions in completed orders, 16 received no direct contact, seven saw only another reply type and 14 had at least one `recorded` or `hidden_need` event.
- Of the 11 misses in accepted orders, six received no contact, one saw another type and four had a `recorded` response. Routing alone cannot prove that the message identified the right preference. Similarly, a listing or the original task may already supply a condition.
- In the two six-product baskets starting `t-3254025544`, positions one and five missed both times. The ordinary store routed to positions 2, 2 and 4. The event store routed to 1, 1 and 2. Adding contact to the first position did not distinguish success. The stores and other decisions also differed, so this is not a controlled estimate.
- Two declined six-product baskets sent no question. Here the next issue is whether an offer can be constructed at all. The other two used the entire allowance. Pool or review failures require different remedies. No grade on a declined line can establish what a purchase would have earned.

## Why an outstanding choice blocks an edit

[choice_due](../../agent_v30.py#L7891) retains required steps until resolved. [offer_choices](../../agent_v30.py#L7904) checks owner, proposed lines, [proven candidates](../../agent_v30.py#L14062), field evidence, contact reserve and response. An unsatisfied obligation can block [cart dispatch](../../agent_v30.py#L2301) or [payment](../../agent_v30.py#L13755). Absence of a message does not establish a shortage of contacts. [The earlier field study](../v30-plan/choice-results-Codex.md) distinguishes 15, 8, 19 and 27 blocked proposals. Calls also occur outside edits.

| Uncredited example | Observed on frozen v30 | What a looser owner test can do |
|---|---|---|
| Ordinary footwear | 17 offer invocations, 17 nonempty candidate checks, no question. The duty supplies no usable property. | No change |
| Event footwear | Nine invocations, nine empty checks, fastening condition unproved | No change |
| Ordinary six-product cola | 25 invocations, 20 empty checks, sugar requirement unproved | No change |
| Event six-product cola | 29 invocations, zero checks. The question omits part of the parsed name and the group branch supports at most four products. | Both variants first change a store operation or observation after 61 matched actions and three model requests. The continuation is unknown. |

The five other histories entering this path, including a successful four-product sibling and an uncredited single-product order that did ask, stayed exact in both variants. In total eight of nine histories remained exact. The changed six-product path was never assigned a hypothetical win.

## Alternative tests

Use only a fallback after the original full-name test fails. One trial removes words appearing in the item's explicit requirement values and requires one surviving non-generic head. A deliberately loose comparator accepts any shared word. Both keep the candidate and field checks. The fresh fixtures vary parsed item names, explicit requirements, item order, proof, availability and termination. Failures on an ambiguous or unsupported assignment use a strict local oracle requiring no speculative choice. A changed question in a fixed-answer fixture is a test of a particular continuation, with no claim about a real shopper.

| Arm | Existing controls | Fresh correct | Gains | Losses | Separate responsive group approvals |
|---|---:|---:|---:|---:|---:|
| v30 | 44/44 | 32/40 | 0 | 0 | 4/4 |
| Remove explicit modifiers | 44/44 | 32/40 | 8 | 8 | 0/4 |
| Any overlap | 44/44 | 28/40 | 8 | 12 | 0/4 |

The narrower trial recovered the unique-item and unavailable-choice paths. It lost four ambiguous assignments where only one of two similar names had an explicit modifier in its requirements. It also replaced four valid group questions. The additional responsive shopper explicitly grants only a proposal listing both products and otherwise asks to see them together. With one available message, v30 obtained a valid 2,002-cent order in all four cases. Both interventions used that contact to ask about color and then declined. This is enough to reject both proposals independently of the ambiguity oracle.

**Next study.** Identify the first unresolved, decision-relevant requirement per line and track its source, revision and owner through the actual cart write. Compare a targeted clarification against the existing contact at the same allowance. Protect pacing replies, an already valid grouped approval, duties waiting for evidence, budget changes, late overrides and credited baskets without direct questions. Disallow test-only routing or grade information in production. No owner, contact, search or proof change is admitted here.
