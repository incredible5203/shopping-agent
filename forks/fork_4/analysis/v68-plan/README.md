# fork_4 after v67 · Which checkout changes survive the counterexamples?

December 21, 2026 · [Freeze](../../agent_v67.json) · [Decision and implementation order](../../update-plan-agent-v68-2026-12-21.md) · [Reproduction](replay.md) · [Verification](out/verified.json)

## Scope and evidence

The [v67 archive](../../agent_v67.py), working source and distribution at `d4e48872baa1f800c86240b3ab1de91f543ed36b` agree at 899,989 bytes, SHA-256 `c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284`. The [implementation record](../v67-build/README.md) identifies source commit `a5496319c78ca5b648f0e1beb0e82f2e0944d486`. The distribution and tests were committed at `476105c883cb8ea1b5a1e445a8f58f8f375dc91b`. Other lines advanced the common repository to `a71c44cc9e17c809d321b65f74c0ac0e4e8ff8e4` before the freeze. The line's files match at those two revisions. This review verifies all 225 [build inputs](../v67-build/out/verified.json) and all 273 [v67 planning inputs](../v67-plan/out/verified.json). The [function map](out/dependencies.json) lists 322 definitions with calls and state references. A static edge identifies a path to investigate. The store records and step traces below demonstrate the paths exercised.

| Axis | Comparison and boundary |
| --- | --- |
| World complexity, ordering and task mix | [23 scenarios with nine reader conditions](out/matrix-DOS.json), [12 sequences](out/sequence63-DOS.json), [seven isolated and 36 interleaved records](out/interleaved-DOS.json). Unchanged cases include known and hidden requests, ordinary orders, justified refusals, changed prices and mixed procedures. The two histories share 540 single cases. Grouped sets differ. |
| Inventory and requested units | [198 baskets](out/basket-DOS.json), [162 approval cases](out/indmarket-DOS.json), [270 additional markets](out/newmarket-DOS.json), [288 travel and product cases](out/travel-DOS.json) and [336 bicycle accessory cases](out/labels-DOS.json). Vary line count, pack, units, SKU, merchant, stock, price, variant, eligibility, mixed shelves and linked lines independently of what the shopper asks to buy. |
| Question and answer | [408 hardware and role cases](out/fields-DOS.json) use cabinet handles, latches and rails with one and three lines, single calls, accepted groups and rejected groups. Contrast [108 quotations and conditions](out/reported-control-DOS.json), [360 cancellations with numeric fields](out/metanotice-DOS.json), [180 offer calls](out/choice-caller-DOS.json) and [124 semantic cases](out/meaning.json). Unknown field roles are hypotheses. The test scorer assigns them and the agent has no access to the labels. |
| End-to-end recovery | [72 mixed](out/mixed-DOS.json), [64 last-turn](out/lastturn-DOS.json), [80 window](out/window-DOS.json), [128 wider](out/complete-DOS.json) and [96 further](out/budget67-DOS.json) episodes. Vary store, amount, 0–4 contacts, 19–30 steps, batching, a repeated no and a new yes. One schedule changes 4,290 to 4,690. [63 endings](out/end63-DOS.json) and [27 independent endings](out/endtest-DOS.json) include malformed proof. |
| Financial status and allowed next operation | [192 proposed actions](out/dispatch-DOS.json), [72](out/paymentflow-baseline-DOS.json), [135](out/money-DOS.json) and [104](out/ledger-control-DOS.json) earlier work-loop cases. The new [204](out/event-DOS.json) and [72 prefix](out/prefix-DOS.json) cases include direct, flagged, replayed, missing, typed incorrectly and terminal observations. [96 joined episodes](out/joint-DOS.json) vary the buyer's answer as well. A simple one-item shop can present a complex payment contract. |

These are overlapping local measurements, with fixed tool replies or scripted interactions, no new model sampling and no prevalence estimate. A recorded request is neither a debit nor proof of a reasonable refusal. An acknowledged exit can still be harmful when it reverses a transaction. The driver computes the continuation for each new request. No saved model response is assumed to apply after a changed request. The [race comparison](../../../../winners/research/race57-59-fork4-reassessment-2026-12-20.md) motivates varying the task mix and preserving justified refusals. [Kite's earlier qualifying record](../../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) covers v63 only.

## Why an extra prohibition caused a second payment

With the same three requests, a negative checkout result and an instruction to exit already trigger the correct final action. Insert “Never retry.” between the failure and the required exit. [The direct and flagged cases](out/event-v67.json) now pay again. The incoming step, basket, consent, first three actions and declared tools are identical. The discrepancy is reproducible with four and ten allowed steps.

1. [The transport](../../agent_v67.py#L1485) writes the step and count. [HwLedger.act](../../agent_v67.py#L12952) and [HxDeadPage.act](../../agent_v67.py#L12859) wrap the main handler for page accounting. The decisive checks occur in [Runtime.act](../../agent_v67.py#L1944). The purchase gate checks the order, current approval scope, cancellation, basket, choice and outstanding duties before transmitting.
2. [The first two receipts](../../agent_v67.py#L2115) can establish a strict edit and contact prefix. [The flagged route](../../agent_v67.py#L2120) checks the typed step and replay marker, matching counts, consent and message limit. Other delivery and replay paths have different evidence. [The direct route](../../agent_v67.py#L2155) checks the due step, [direct_result](../../agent_v67.py#L9443), local history, unknown terms and earlier terms. The omitted-step path can also reach the parser with weaker evidence.
3. [payment_warning](../../agent_v67.py#L9535) handles known pending, refusal, fee and no-operation combinations. Its generic sentence classifier abandons the unrecognized failure clause. [required_payment_exit](../../agent_v67.py#L9616) requires a two-key object with the actual Boolean false. Its first pattern accepts progress, retry prohibition and required exit. Its second accepts failure followed immediately by required exit. Failure plus the prohibition fits neither. [payment_recorded](../../agent_v67.py#L9625) correctly finds no paid signature. The stale-order and pending-line writers never engage on this combination.
4. The work loop can propose a second purchase. With the new proof the gate rejects the proposal before dispatch, then the existing finish path sends the available plain exit. A [typical trial](out/event-DOS.json) records the first pay at step 3, a denied second proposal still at 3 and a single skip_sale with empty arguments at 4. The buyer's message, calls and completion are unchanged. The edit carry-forward logic at [2042](../../agent_v67.py#L2042), the delivered route at [2020](../../agent_v67.py#L2020), and [rescue_checkout](../../agent_v67.py#L11814) retain their earlier rules.

## Financial trials

[Variants](out/variants.json) D and O share the assignment within the direct and omitted paths respectively. DO combines those savings. They produce identical rows to v67. The fixed-size control cannot fit the new rule alone. [Without either saving](out/unfolded-neither.json) the code would require 900,109 bytes, [direct only](out/unfolded-direct.json) and [omitted only](out/unfolded-omitted.json) each 900,050. We loaded just the two affected functions for these three comparisons. All reproduce the same 112 intended results. No oversize agent qualified as a candidate.

| Arm | Second buys in 112 | Second buys in 204 | Second buys in 72 prefix tests | Decision |
| --- | ---: | ---: | ---: | --- |
| [v67](out/funds-v67.json), D, O, DO | 78 | 170 | 62 for v67 | Controls. These counts include explicitly permitted retries. |
| [DOF](out/event-DOF.json) | 74 | 164 | — | Covers direct results only. Leaves the provable flagged case open. |
| [DOX](out/prefix-DOX.json) | 70 | 156 | 48 | A current final envelope also admits prior flagged receipts with a fee or ban. |
| [DOP](out/event-DOP.json) | 66 | 150 | 48 | Also accepts a missing step. A weaker transport changes the next action. |
| [DOA](out/prefix-DOA.json) | 66 | 150 | 44 | Default expansion also changes replay and replay-with-fee outcomes. |
| [DOS](out/event-DOS.json) | 70 | 158 | 58 | Direct or explicitly non-replayed with the proven two-step direct prefix. Selected. |

In [72 prefix cases](out/prefix-v67.json), DOX and DOP each introduce six exits despite a prior fee, reversal warning or recorded-payment restriction, two per condition. DOA adds four replay exits, two with fees. DOS changes just four rows on the documented direct and flagged routes. It preserves all other behavior, including the unresolved payment attempts on the complicated prefixes. Exit safety cannot be inferred merely from a decrease in the buy count.

[The 112](out/funds-DOS.json), [204](out/event-DOS.json) and [72 prefix](out/prefix-DOS.json) sets retain 106, 194 and 66 confirmed finishes. All changes replace exactly one second buy with one plain exit. The first three transmitted requests match, with no increase in calls. All explicit no-charge retry controls remain available. On a [fresh 144](out/newfunds-DOS.json), changed punctuation, multiple failure subjects, three budgets and conservative counterexamples give 120 → 102 second sends, 135 finishes on both sides. Eighteen rows change. The [6,912 grammar probes](out/grammar.json) cover key order, four note fields, charge conflicts, extra clauses, nonstrings and wrong types. The default matches 864, the new option 1,728, exactly as specified. In the repeated timing sample the largest additional median was under 0.004 ms per parser call.

## Clock evidence and unresolved payments

[The 204-case control](out/event-v67.json) also exposes four failures where the third receipt contains the Boolean true as its step. [The single-call assignment](../../agent_v67.py#L1517) uses Python's integer instance check, which accepts a Boolean. [The step property](../../agent_v67.py#L1714) then exposes true. The proposed next ordinal becomes 2 instead of 4. The strict shop asserts on the attempted request before logging it as accepted. [The grouped path](../../agent_v67.py#L1574) derives its final ordinal similarly and reconstructs kept rows. Its stricter extra-read tests cannot undo the initial assignment. This is a static risk for groups, outside the demonstrated single-call failure.

| Local substitution on 48 | Wrong ordinals | Actual second payments | Confirmed finishes |
| --- | ---: | ---: | ---: |
| [Control](out/ordinal-control.json) | 8 | 30 | 34 |
| [Exact integer test](out/ordinal-integer.json) | 0 | 38 | 42 |
| [Stop only Boolean responses on writes](out/ordinal-stop.json) | 0 | 30 | 34 |
| [Stop all noninteger write responses](out/ordinal-all.json) | 0 | 10 | 12 |

Correcting the ordinal alone sends eight additional payments, including after a captured payment and a prohibition on further tools. Stopping keeps those sessions unresolved. Blanket stopping also loses previously completed cases. None is selected. DOS has the same four malformed-step failures as the control in 204. A defined recovery policy must accompany any change to the transport clock.

The [unchanged ledger](out/ledger-control-DOS.json) recognizes all 32 exact paid signatures. Sixteen with replay markers still send twice. In [72 previous runs](out/paymentflow-baseline-DOS.json), all 18 processing or unknown observations repeat. These are separate from the negative two-key failure pattern. The [previous stop](../v67-plan/out/ledger-stop-v66.json) reduced closure from 98 to 82. The [broad exit](../v67-plan/out/ledger-broad-v66.json) lost eight explicit retries. None of those alternatives establishes a legal resolution for paid, replayed or unsettled outcomes.

## Why the answer change was excluded

[Message processing](../../agent_v67.py#L9863) records the first matching string or [spoken](../../agent_v67.py#L7503) fallback before adjudicating the other fields. It calls [withdrawn](../../agent_v67.py#L9818), then [the historical check](../../agent_v67.py#L9906). A field such as reply_count contains a channel name. Beside an old yes and a single live no, it raises the possible-message count from two to three. The new-prefix guard then skips the live check. The next grant test sees the older yes. A current transport receipt alone cannot establish the authority of each field.

M caches the dictionary type test. S reads the singleton channel once. M, S and MS preserve both [336](out/labels-v67.json) and [408](out/fields-v67.json). N excludes only nonnegative integers excluding Booleans under exact channel names plus count, version or id with one separator. [N](out/isolated-N.json), [MN](out/isolated-MN.json) and [SN](out/isolated-SN.json) alone would take 900,105, 900,051 and 900,032 bytes. Their isolated methods reproduce MSN on 336. MS makes the N experiment fit.

| 408 roles and counters | Correct orders | Missing authority | Evidence for rejection or further testing |
| --- | ---: | ---: | --- |
| [v67](out/fields-v67.json) | 168 | 192 | Includes cases where a counter hides a refusal. |
| [MSW](out/fields-MSW.json) | 156 | 90 | Ignoring all nonnegative integers loses 12 valid coded choices. |
| [MSL](out/fields-MSL.json) | 162 | 102 | Suffix matching still loses six named delegate codes. |
| [MSQ](out/fields-MSQ.json) | 162 | 54 | Key-only matching loses six textual replies under an alias. |
| [MSN](out/fields-MSN.json) and [MSNDOS](out/fields-MSNDOS.json) | 168 | 108 | 84 withheld sends and six state-only changes. No change in details, lines, totals, seen evidence or prior messages. |
| [DOS](out/fields-DOS.json) | 168 | 192 | Every row matches v67. |

In [336 cases](out/labels-MSNDOS.json), MSN and the combination withhold 48 unauthorized attempts, keeping 96 correct orders. [Fifteen traces](out/reachability.json) show the change at step 18. A count or id previously allowed attempts at 19 and 24. A new approval can now allow 23. A verified cancellation stops both. [The counter notice experiment](out/metanotice-MSNDOS.json) increases second contacts from 12 to 48 and proofs from six to 24 within 360. Neither result settles the next terminal action. The 128 and 96 full episodes lose two raw passes each, with five fewer attempts and an extra 22 calls, eight steps, two contacts and 0.033529 cost per panel. Two changed rows in each schedule receive an explicit yes at 22 and issue their only order at 23.

The test that changes the decision is [108 explicit quotations, past requests and fresh approvals](out/reported-control-v67.json). “I said wait earlier. Now I approve this order.” is an unambiguous present approval in this fixture. On one and three lines, v67 reaches the correct outcome via the historical string. With a numeric reply counter, [the combination](out/reported-control-MSNDOS.json) consults the live answer but misses the new approval. In the plain and ordinary ticket controls this wording already fails. The grant suffix at [9709–9710](../../agent_v67.py#L9709) permits several introductory words after punctuation but cannot consume “Now I approve”. Two genuine successes disappear. The result changes from 50 correct and 34 unauthorized to 48 and 24. The whole answer change is excluded. [DOS](out/reported-control-DOS.json) exactly preserves v67 on all 108.

There is an inverse error. “He said: Yes, proceed.” can satisfy the grant pattern starting at the comma. Removing the comma blocks the plain request. A [start-only match](out/reported-anchor-DOS.json) leaves only four correct orders and zero unapproved attempts. [Blocking reported-speech keywords](out/reported-reported-DOS.json) leaves 46 and 18, losing four valid approvals. Neither handles a customer's fresh decision following a report of somebody else's view. Do not repair the two lost cases by granting on a trailing substring or allowing the old field to act as fallback.

### Interaction through the next payment

[The joint store](out/joint-v67.json) crosses six replies with two budgets, two delivery formats and four possible financial results. When checkout is withheld the later financial response is never injected. Every run sends the same one question. The figures below count all payment transmissions, including first attempts, and simulated model calls.

| 96 episodes | Store actions | Model calls | Payment sends | Exit sends | Finished |
| --- | ---: | ---: | ---: | ---: | ---: |
| [v67](out/joint-v67.json) | 380 | 883 | 186 | 2 | 92 |
| [MSN](out/joint-MSN.json) | 332 | 775 | 90 | 50 | 92 |
| [DOS](out/joint-DOS.json) | 380 | 883 | 182 | 6 | 92 |
| [MSNDOS](out/joint-MSNDOS.json) | 332 | 775 | 86 | 54 | 92 |

The combined result equals DOS on every plain reply and MSN on every other reply. In 48 refusal, wait or cancellation cases the answer branch prevents the first payment. All 16 quoted-approval cases still transmit twice. All 16 multi-field positive cases also transmit twice, including four explicit retry instructions. The richer approval does not establish the narrow plain checkout prefix. This is a demonstrated coverage gap. No grant parser or recovery path should infer a safe exit for these receipts. DOS changes just four plain-reply outcomes and introduces no proposed reply or extra call.

## Other linked results and limits

The [earlier controls](../v67-build/README.md) continue to expose six ordinary misses. The [nine detailed traces](out/causes-DOS.json) separate a pack oscillation, two missing proofs of basket ownership, a missed color question, two unbound totals and the additional missing-limit failure. The [offer caller](out/choice-caller-DOS.json) still shows 10 invalid orders and 44 valid cases without a purchase. [Limit](out/choice-limits-DOS.json) and [owner](out/choice-owners-DOS.json) variations still show 66 and 36 invalid orders. These are independently graded fixtures, with no frequency inference. [The semantic trials](out/meaning.json) and [edit trials](out/editscope.json) retain the earlier distinction and provenance failures. The [plan](../../update-plan-agent-v68-2026-12-21.md) specifies how to separate those changes from payment handling.

The selected financial change and the rejected combination each reproduce 180 retained programs with 18,328 historical observations. The [direct history](out/history-DOS.json) retains 366 correct purchases, 88 justified refusals, 118 misses and six open sessions. The [integrated history](out/integrated-DOS.json) retains 379, 88, 224 and 12. The 1,692 core observations and 1,185 diagnostic records plus 64 boundary and 27 extra ending cases match. [Eight message timings](out/clockDOS.json) show a maximum median increase under 0.101 ms. The rejected answer experiment also passed [wide receipt timing](out/depthclock.json). An early replay pointed its timing comparison at two earlier variant names. The corrected comparison uses D and O and reruns the affected time and money checks. Outputs are bound to their actual file hashes.

[The inventory check](out/origin-DOS.json) includes 200 comparisons, 184 distinct hashes and zero unexplained matches. The disposable shared checks cover 510 peers for [DOS](out/scan-DOS.json) and 510 for [MSNDOS](out/scan-MSNDOS.json). These are local results. No v68 working file, archive, hosted run, submission or release was created.
