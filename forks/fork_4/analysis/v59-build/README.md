# fork_4 v59 · Implementation and verification

December 20, 2026 · [Confirmed plan](../../update-plan-agent-v59-2026-12-20.md) · [Reproduction](replay.md) · [Manifest](out/verified.json) · [Local comparison](out/gate.json)

[Source](../../agent.py) at `684961c588f55cb577b23aa61e87839beca6cdbb` implements C, D and V from `eddc096607ef1b589e9710a2db0a6d9110464068`. The [v58 archive](../../agent_v58.py) at `d3f5a0ebadda8da5aca296574ce1a146e2088efa` remains the reference. Both physical files are 898,817 bytes, SHA-256 `d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336`. The pre-freeze targets are the top-level source and its distribution. The freeze record points to the immutable version file.

## What changed

1. C removed 1,509 unprotected blank lines. It left all multiline tokens intact. The [syntax and reachability check](out/reachability.json) removes the two inserted conditionals in memory and reconstructs the complete v58 syntax tree. Two of 1,241 class methods changed. Formatting has no independent functional value.
2. [Interview.fit_ask](../../agent.py#L7229) limits the proposed list to its first explicitly requested label when the task allows just one message, one item is requested, there is no recorded procedure, and none of the other proposed labels occur in the request. The caller still fits and sends the returned labels, so omitted labels are never marked as asked by this change. A longer task with one contact left does not qualify.
3. [CartGate.grants](../../agent.py#L9661) rejects a leading inability or refusal that directly governs a purchase or authorization and is followed by punctuation. This protects against a later action phrase in the same reply. It neither grants new permission nor installs a permanent denial. The actual calls from `agent_main`, including the longer question and a valid unrelated delivery-date qualification, are in the reachability record.

The smaller rollback is to remove just the affected conditional and repeat all checks. Reverting the space recovery alone would exceed the strict size ceiling with both conditionals retained. Restore the frozen v58 bytes for a whole-version rollback.

## Matched outcomes

All stores, shoppers and model replies here are simulated or previously recorded. The [source](out/study-source.json) and [distribution](out/study-distribution.json) reproduced all 559 selected [plan records](../v59-plan/README.md) per file. Each digest includes final arguments, questions, resources and ordered action hashes. The panels overlap. Their denominators must stay separate.

| Panel | v58 | v59 | Preserved or unresolved |
| --- | ---: | ---: | --- |
| Correct model, 23 cases within the nine modes | 16 | 17 | R59-03 buys the IPS LCD phone. Both justified refusals survive. |
| Nine modes, 207 cases | 87 | 90 | Three gains on one task. The naive loop still makes 15 incorrect orders in 23. |
| Store, interface and budget variations, 178 cases | 99 | 116 | No loss. Original 80 interface swaps stay at 57. |
| Five answer variants with four readings and two loop policies | 0/40 | 20/40 | A privileged scripted loop can recover the true need. This cannot measure real model accuracy. |
| Withheld authority, first panel | 10/37 ordered | 0/37 ordered | Same 11 of 21 legitimate wordings succeed. Ten question and 22 delivery controls unchanged. |
| Broader challenge | 12/15 ordered | 7/15 ordered | Five of five unrelated negative qualifiers retain permission. Seven failures remain. |
| Deliberate reader and brief faults, 24 cases | 4 wrong orders | 4 wrong orders | An omitted duty still bypasses the intended permission path. |

### Fresh tests after fixing the source hash

[Baseline](out/fresh-dialogue-v58.json), [source](out/fresh-dialogue-source.json) and [distribution](out/fresh-dialogue-distribution.json) each ran 34 authority and delivery tests, 36 contact variations and seven isolated tasks repeated in forward and reverse order. Every isolated comparison matched, excluding the clock origin. Both new physical files agree.

- Eleven of twelve conflicting replies led to purchase attempts in v58 and none in v59. All eight valid qualifiers retained the same orders. Five of six indirect conflicts outside D still lead to a purchase. No delivery or quote-change decision changed across the eight wire controls. The simulator may give credit for a purchase after a denial based on the quoted amount. We inspect purchase transmissions separately.
- The 36 question cases improve from 17 to 22. Three changes involve explicit wording on the same display request and two involve the same redirected requirement under accepted and rejected batching. No contact increase or lost pass was observed. The variant mentioning a battery option exposes the limit of the guard. It checks other proposed labels, so a second field absent from that list can be overlooked. The fixture did not require a separate battery outcome.
- The eleven newly blocked cases continued through the existing duty recovery instead of stopping at step 19. Each consumed three extra steps and eleven additional model calls before declining. The redirected case took eight additional steps and three extra model calls to reach a valid order. In the retained weak loop the new disclosure triggers value search, rereading and a second check but can still end in the same wrong purchase after ten additional steps. These are explicit costs, with no simulator budget overrun. They motivate separate recovery experiments.

## Historical and resource checks

[Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) each include 146 behavior groups with 18,328 observations, 34 inherited comparisons and 11 audit and resource controls. The inherited harness keeps its own reference names, including the v57 base. Its method index consequently shows two earlier payment edits as well as the two v59 conditionals. The independent v58-to-v59 comparison is the syntax check above. The rerun also covers [68 earlier proposals](out/panels-source.json), [570 store variations](out/fresh-source.json), [request stability](out/repeat-checks.json), the original direct, accepted and rejected batch paths and unchanged payment protections.

[Integrated history](out/integrated-source.json) and [direct history](out/history-source.json) preserve the v58 action, cost and outcome digests in 703 and 578 runs respectively on each file. Integrated single runs remain 331 correct orders, 88 correct declines, 115 missed purchases and six unfinished. The [archived receipt comparison](out/receipts-source.json) checks the full object against [v58](../v58-build/out/receipts-source.json), including 65 of 74 fully reproduced episodes and 1,146 of 1,254 matching requests. Reuse stops at divergence. The nine incomplete episodes provide no later model predictions.

The first unadjusted rerun detected different diagnostic line numbers. [The replay](replay.md#direct-integrated-payment-and-archived-controls) now checks the ordered nonempty lines of `rescue_plan`, `rescue_empty`, `rescue_receipt` and `rescue_checkout` character for character before relocating the old trace coordinates. It validates each stop against its trace and the grant histogram against the 31 measured rows. The route offset is recomputed from `basket_ok`, moving from +41 to −976 relative to v42. The nine internal route comparisons remain mandatory. No branch flags, action hashes, message counts, arguments, grades or costs are exempted. Both physical files must reproduce all 68 records after this adjustment.

[Two rounds of inherited checks](out/timing.json) found no review flag. In two additional paired runs ([first](out/clock-busy.json), [second](out/clock-repeat.json)), each of 12 rotations covers eight decisions on the frozen control and both physical files. Wall-clock medians relative to v58 range from −0.210 to +0.112 ms per decision, CPU medians from −0.218 to +0.110 ms. All action identities agree. The shared 20 ms review threshold is a regression check. These observations cannot predict service latency.

## Limits

Local evidence only. The first public comparison covers 488 peers. A separate public check is required for the freeze. This evidence does not establish server acceptance or a competitive score. No paid calls, submissions or wallet actions. Keep the existing submission hold, including after any later public release until the user directs otherwise.
