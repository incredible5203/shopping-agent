# Amount entry, reply purpose and the boundaries of an order

December 18, 2026 in Berlin · [Study protocol](protocol-Codex.md) · [Frozen source](../../agent_v36.py) · [Plan](../../update-plan-agent-v37-Codex-2026-12-18.md)

## Two separate points of loss

The [stationery study](holdout-results-Codex.md) measured both states around each message. Among its 112 prohibited purchases, 72 lacked the conditional amount before contact and 40 first lost it on a later reply. The order costs 770 cents for a stapler or 1,140 cents with a punch, including a 29-cent fee. The unrestricted 4,300-cent budget permits both. Checking that budget alone cannot enforce a separate, lower checkout ceiling.

1. [read_budget](../../agent_v36.py#L2483) records ordinary spending, resets `pay_term` and attempts an exact order followed by a list of conditional statements. A recognized payment prohibition can make `all(terms)` false. [request_scope](../../agent_v36.py#L3193) can still find a hold, or lose it when a later clause is outside its grammar. Thus a currently blocked purchase can conceal an absent ceiling until a later approval.
2. [note_reply](../../agent_v36.py#L8628) counts the message, normalizes delivery and snapshots `active`. [record_spending](../../agent_v36.py#L2590) can clear the tuple before the answer's purpose is known. The revision path, `limit` and generic affirmative branch then decide which facts survive. A preference, a grant to buy, a withdrawal of a ceiling and a new conditional grant have different effects. A question about payment method or the displayed total proves none of them. A failed delivery consumes a turn and supplies no authority.
3. [payable_amount](../../agent_v36.py#L2812), [spending_hold](../../agent_v36.py#L2895) and [purchase_hold](../../agent_v36.py#L13817) see only the surviving facts and the current quote. The direct and automatic exits can therefore reach the same incorrect result with perfectly correct arithmetic. Replacing the fee calculator, skipping final review or adding another confirmation at the last line would address a different problem.

The [intake change](revision-Codex.py) extracts the narrowly matched veto, wait or sign-off clause, then accounts for recognized preference and gift text only in that context. It still requires a fully matched order of one or more single units, compatible units and a nonempty list of valid conditional terms. It keeps the smallest amount and passes a hold fallback through `read_request`. It never uses this fallback to replace an existing stop. Unknown clauses, cancelled orders, different quantities and edit bans are outside the added grammar.

The [final reply change](final-Codex.py) requires a valid delivered form and active term outside order events. A recognized preference or price-neutral assent keeps the applicable term. A recognized payment veto still holds payment. A replacement with a strict or inclusive condition follows the existing reader. A clear withdrawal of the amount alone cannot remove the prior payment veto. A specific bundled question may permit both in either order. The existing sequence marker advances only when adjacent. The separate stock path handles linked order events. These rules cover the tested vocabulary, not arbitrary conversation.

## What changed during testing

| Actual source comparison | Correct / 4,156 | Previously incorrect paths fixed | Previously clean paths lost |
|---|---:|---:|---:|
| Frozen and layout-only controls | 3,177 | 0 | 0 |
| First intake | 3,189 | 12 | 0 |
| First reply | 3,265 | 96 | 8 |
| First combined | 3,499 | 330 | 8 |
| Broad extraction and permanent amount | 3,323 | 310 | 164 |
| Final intake A | 3,189 | 12 | 0 |
| Final reply B | 3,277 | 100 | 0 |
| A and B, also with S or C or both | 3,519 | 342 | 0 |

[First matrix](matrix-Codex.json) · [First focused tests](probe-Codex.json) · [Revision](second-matrix-Codex.json) · [Final matrix](final-matrix-Codex.json) · [Final focused cases](final-probe-Codex.json)

* **First rejection.** A pattern for a short preference also matched “Unconditionally, please.” Four generic and four property waiver paths lost a valid order. In the independent shop, reversing the order of the two operations in a question also cost four valid purchases. These suites overlap and must be reported separately. Keeping every term also blocks explicit revisions.
* **Second rejection.** Excluding the unconditional grant, handling both clause orders, respecting explicit withdrawals with a hold and reading the recognized gift and sign-off forms reached [216/216](second-holdout-Codex.json) and [700/700](second-probe-Codex.json). The [purpose contrasts](second-pairs-Codex.json) still reached only 84/100. Words such as “limit” inside a label, a negation or an edit question could suppress restoration. The [flask study](holdout-authority-results-Codex.md) reached 34/56. A broad preference path also changed 12 lamp and two kettle observations in the [historical comparison](history-Codex.json). Four were gains and ten changed fields without a gain. No clean public outcome changed, but the code was now acting outside the intended question. We narrowed the predicate and retained the original signature check.
* **Selected trial.** Determine whether a complete question actually requests payment and waiver, waiver alone or a specific monetary override. Limit preference restoration to the relevant contexts. The [final history](final-history-Codex.json) reproduces the 1,434 earlier observations and 104 owner paths. The original amount groups move from 252 to 516 correct out of 516. Added purpose and contrast probes move from 84 to 184 out of 184. The 516 are already in the larger matrix.
* **Joint effect.** Matching case IDs shows that the 12 and 100 single-change gains are disjoint, and another 230 need both. The corresponding independent shop figures are four, 40 and 68. Intake alone leaves the term exposed on the next answer. Reply logic alone cannot reconstruct an amount absent from the initial state.

| Panel | Frozen | A | B | A+B | All four | Correct receipts with all four |
|---|---:|---:|---:|---:|---:|---:|
| [Stationery](final-holdout-Codex.json) | 104 | 108 | 144 | 216 | 216/216 | 68 |
| [Question contrasts](final-pairs-Codex.json) | 36 | 36 | 40 | 96 | 96/100 | 24 |
| [Flask](final-authority-Codex.json) | 24 | 24 | 24 | 36 | 36/56 | 14 |

The remaining four stationery contrast charges follow a bare veto and an affirmative answer about the outer box. There is no active amount to enter B. The repair belongs to question scope for a veto independent of price. Test an otherwise identical order with genuine later checkout permission and an unrelated question after a failed delivery.

## Why the cart problem is separate

The flask costs 1,313 cents including the fee. A plain held order with a 1,312-cent ceiling now retains `[1312, false]` across a checkout confirmation and declines. Adding “Leave my basket alone.” still yields `stop` and no conditional amount. After a pay-only reply the generic branch clears the stop while there is no bound `held_grant`. [Runtime.act](../../agent_v36.py#L2301) then accepts a removal and the finishing logic can restore the same product. The correct receipt hides two forbidden operations. Six locked paths have 12 such writes. Four empty-cart paths have another four prohibited writes. Of the 20 failed paths, 16 charge, ten edit and six do both. The two ordinary edit-only failures began with a valid amount. A parser fix alone cannot distinguish their edit permission from their refusal to pay.

[Interventions](separation-Codex.py) · [Raw histories and results](separation-Codex.json). These interventions modify scratch sources after the selected trial. They use no outcome label at runtime. They are intentionally narrow localization tests and are excluded from the build.

| Intervention on the 56 paths | Clean | Prohibited charge | Prohibited edit paths | Missed authorized order |
|---|---:|---:|---:|---:|
| Selected proposal | 36 | 16 | 10 | 0 |
| Parse the edit ban beside the ceiling | 36 | 6 | 4 | 6 |
| Also retain the amount without explicit lifting | 36 | 6 | 4 | 6 |
| Bind pay-only permission to the held order alone | 40 | 16 | 4 | 0 |
| Interpret the specific edit or refusal alone | 48 | 4 | 6 | 0 |
| Combine the preceding narrow state repairs | 48 | 0 | 0 | 6 |
| Keep every previous stop | 38 | 2 | 0 | 8 |
| Add bespoke treatment for simultaneous grants | 56 | 0 | 0 | 0 |

The combined repairs still retained a stop when an actual grant needed to displace it. The final diagnostic passed all original examples, then scored **4/12** after six changes of phrasing on both exits. It lost four previously correct orders, missed six legitimate payments in total and failed two preparations. The selected proposal scored 6/12, with two prohibited charges and four edit paths. The rewordings were constructed after inspecting the first result. They are counterexamples, not an independent performance estimate.

Keep the held-order grant bound to the verified order, allow changes only when the buyer permitted them and decide the payable ceiling independently. A later approval may cover more than one operation. Unknown purpose cannot release an existing restriction. Test real dispatches before a write, during automatic preparation and immediately before checkout. Require all approved receipts as well as zero prohibited writes, including writes that reverse each other. Do not copy the diagnostic's wording checks into the agent.
