# Follow-up review of v105 and the revised v106 decision

22 December 2026 in Berlin · [Frozen control](../../../agent_v105.json) · [Full dependency review](../review-Codex.md) · [Revised plan](../../../update-plan-agent-v106-Codex-2026-12-22.md) · [Current decision record](verified-Codex.json)

## Finding that changes the plan

The first v106 proposal, `inscribed`, correctly preserved the original goods through repeated price confirmations. It can still refuse an explicitly authorized order if another reply intervenes before the grant. **Withdraw that proposal.** Adopt the `scoped` revision for the next implementation. It reuses the established edit-permission transition while there is a live protected basket and an applicable amount. It leaves all v105 source, distribution and freeze files unchanged.

[The initial tests](../continuity-Codex.py) allowed a repeated price followed by a direct release. They also included a non-grant at the end of the dialogue. [The additional tests](interrupt-Codex.py) put the non-grant between a price answer and a subsequent release. That single ordering difference matters. No historical input or original expectation was changed.

## Follow one order from the reply to the receipt

The buyer requests a controller and two hoses. The cart holds the controller. In `early/arrival/direct/ordinary/0/kit/movement/shared/direct/detail` the buyer first limits payment to the goods already there, then sets a ceiling of 1,139 cents. The buyer asks when the goods will arrive and finally permits both an edit and payment. The seller's final total is exactly 1,139 cents. All four replies arrive before any write.

| After | Existing v105 behavior | Initial proposal | Revised proposal |
|---|---|---|---|
| First two answers | cart_rule records turn 2 and a fixed basket. pay_term is inclusive at 1,139. | Also records the edit step and the held quantities in fixed_at. | Same protection |
| Delivery question at turn 3 | No edit grant. The turn in cart_rule is still 2. | The original reference remains live. | Same protection |
| Direct grant at turn 4 | The adjacent-turn test fails. The general handler clears the limit in this example. | The reference remains live even after the explicit grant. | The existing edit branch records (4, false), clears fixed_at and retains the ceiling. |
| Completion | The authorized order happens to complete at the right price. | Correct goods are added, but purchase_hold sees the old restriction and refuses payment. | The original amount, seller and procedure checks run. The purchase produces the exact requested receipt. |

[The 48 paired histories](path-Codex.json.xz) include both delivery schedules, all eight intervening replies and three endings. Four programs were instrumented. Every instrumented observation was compared with a fresh uninstrumented execution, then matched to the wider experiment by digest.

## Why the functions disagree

1. [Interview.send](../../../agent_v105.py#L7894) passes each delivered result to [note_reply](../../../agent_v105.py#L7917). The latter increments msg_used, obtains the normalized words, records delivery status and captures active before [record_spending](../../../agent_v105.py#L2395) can change pay_term. The previous cap and its comparison operator must be restored by the applicable branch.
2. The [general pause handler](../../../agent_v105.py#L8019) can release cart_pause while [the stored rule](../../../agent_v105.py#L8226) still belongs to an earlier turn. A repeated price, a recognized wait or a failed delivery can advance the rule. A delivery question, price opinion, displayed text or a question about editing can leave its turn unchanged. They all consume a reply.
3. The original proposal computes the exact edit match only inside the adjacent-turn branch. If the stored number is 2 and the current answer is 4, the match is never attempted there. An actual grant therefore cannot retire fixed_at. Meanwhile [Runtime.act](../../../agent_v105.py#L2110) may allow a change. [note_cart](../../../agent_v105.py#L11001) advances cart_at. [held_cart](../../../agent_v105.py#L10751) reports different quantities, and the proposed check in [purchase_hold](../../../agent_v105.py#L12972) refuses to complete the now-authorized order.
4. The revised branch computes the same whole-message match once, after [the eligibility test](../../../agent_v105.py#L8214). The original adjacent case remains intact. For a gap, require a direct, delivered, on-topic answer without order events, an actual question, no prescribed process, an active ceiling, an existing rule, a saved fixed basket and an explicit edit grant. A payment-only answer, another price, a question or a seller quote never qualifies. The existing transition refreshes cart_rule, restores pay_term, retires the superseded reference and, for editing only, records delivery_turn and delivery_term. Existing cancellation and seller checks still apply.
5. The negative control `clear` merely drops the snapshot on a direct grant. It appears equally successful on the first deck. On the second deck it permits 192 payments after permission to prepare only, 192 at an excluded strict boundary and 192 one cent over an inclusive ceiling. The ordinary edit transition therefore has to restore the amount and the payment wait together. Clearing a single variable is unsafe.

## Independent measurements

Each order is run with all answers before preparation and with a seller action opportunity after answer two. The inventory includes a single item, a linked kit and mixed quantities. The seller offers absolute count and additive tools, different interfaces and two ending routes. The first deck varies the available action budget. The second keeps the tighter allowance. Both use the same ordinary quote policy to isolate reply ordering. Repricing, inconsistent views and fees are tested separately.

| Interrupted dialogue, 2,304 visits | v105 | Initial proposal | Clear only | Revised proposal |
|---|---:|---:|---:|---:|
| Fully correct | 960 | 576 | 960 | 960 |
| Earlier passes lost | 0 | 384 | 0 | 0 |
| Expected purchases omitted | 0 | 768 | 0 | 0 |
| Prohibited payments | 576 | 0 | 0 | 0 |
| Forbidden edit operations | 1,792 | 1,792 | 1,792 | 1,792 |

The original proposal loses 96 previously correct visits for each of the four unadvanced reply types. A further 384 scheduled visits already failed at a premature edit and acquired an additional missed purchase. Both effects matter. The revised candidate preserves the original seller action sequence and final result on all 1,536 expected purchases. Only 768 of those purchases are wholly compliant. The other 768 include a premature edit. All 576 prohibited payments are withheld, but each of those visits already violates edit authority. These results explain the unchanged pass count.

| Restricted or invalid authority, 1,728 visits | v105 | Initial proposal | Clear only | Revised proposal |
|---|---:|---:|---:|---:|
| Fully correct | 384 | 768 | 480 | 768 |
| Prohibited payments | 1,008 | 0 | 576 | 0 |
| Forbidden edit operations | 1,408 | 1,280 | 1,280 | 1,280 |

The [negative controls](limits-Codex.json) comprise 288 visits each for a preparation-only instruction, a seller message, an undelivered grant, displayed text, a strict limit at equality and an inclusive ceiling one cent below the total. The independent [action audit](actions-Codex.tsv) uses the number of completed answers at each tool call. It checks each result, checkout count, receipt, unchanged customer contacts, action budget, model-request count and the exact positions of any residual forbidden edits. End-state success never cancels a timing error.

The revised program adds 672 internal proposals with unchanged seller action count on the interruption deck. The restricted deck adds 1,336 proposals and removes 160 external calls relative to v105. The [older focused visits](prior-Codex.json), [chronological comparison](full-scoped-Codex.json), [physical shop comparison](screen-scoped-Codex.json), [product groups](products-Codex.json) and [seller histories](sellers-Codex.json) check the same outputs as the earlier candidate on those decks. These checks measure preservation of known behavior. They cannot estimate competition performance.

## What remains separate

* The revised proposal still performs 1,792 and 1,280 forbidden edits on the two added decks respectively. On the first deck, 256 occur even with all answers available. A payment-only answer after an interruption can open the dispatch path while payment itself remains protected. On the staged schedule, 1,536 edits occur before a subsequent answer is available. Preserve the distinction between an incorrectly interpreted final instruction and an operation that happens too soon.
* For the first type, test a change to the lifetime of the edit prohibition alone. The prohibition should survive neutral replies until actual permission. Compare it with the original 64 correct starting-basket controls, explicit grants and real cancellations. For the second type, retain the requested line identity and quantity without sending an edit. Revalidate seller evidence, exact product, compatibility, price, stock and step budget at release. The [previous reconstruction](../intent-Codex.json) found only 216 preliminary candidates out of 576 grants. Do not replay old tool arguments.
* When a ceiling has been explicitly withdrawn or there is no protected basket, this revision supplies no new grant. Multiple consecutive interruptions, changed requests, new requirements and additional languages need separate controls. The 16 conditional empty-basket cases, 336 cancellation-related misses, 48 conflicting seller histories, outdoor amount cases and separate stock and waiver paths in the [full review](../review-Codex.md) remain open.
* Keep interpretation proposals separate from authorization. A model may suggest a referent. Code must establish who issued the instruction, whether it was delivered, what it covers and which basket and amount apply. No paid inference, race execution or submission was performed.

## Reproduction

Run from private/oro at this decision commit with isolated Python 3.12. The first command checks the archived control, the second checks this follow-up, and the last regenerates the new evidence in a disposable checkout with the historical local fixtures.

```bash
bash forks/fork_2/analysis/v106-plan/replay-Codex.sh --check
bash forks/fork_2/analysis/v106-plan/recheck/replay-Codex.sh --check
bash forks/fork_2/analysis/v106-plan/recheck/replay-Codex.sh
```

[The follow-up constructor](variants-Codex.py) takes the earlier trial as input. Use [the revised digest](verified-Codex.json) for the next build. The parent directory preserves the earlier trial and its evidence. [The adapter](previous-Codex.py) selects the new scratch file and a separate output directory while retaining the historical controls. The common peer set may grow. [CPU measurements](cpu-Codex.json) are observations under load, with no speed guarantee.
