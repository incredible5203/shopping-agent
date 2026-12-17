# Generic choice questions in the v7 plan

**Defer the choice change.** The most restrictive sequence check recovered two of four lost valid purchases. It still changed 33 of 51 adverse action histories, including two new cart edits before unconfirmed cart receipts. Those edits followed a valid answer. No payment followed either receipt. Requests increased from 486 to 515 on the adverse controls. The original correct withholding on an unclear answer now has different customer-facing questions. Keeping v6 on this path is the smallest rollback.

## First wrong decision

The [v6 distribution](../../../dist/agent.py) and [source](../../../agent.py) at commit `adece856652369a72edc26d601be88638ed59f14` both have SHA-256 `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The control and historical inputs are pinned by [trials.py](../trials.py). On the [29 scripted choice cases](../../v3-plan/choice/probe.py) v0 scored 8 and v6 scored 20. Sixteen cases improved and four legitimate purchases were lost. All four losses share a general instruction to ask the shopper what is needed. The replay observes calls through the offline proxy, including the last call that v0 did not count in its terminal report.

1. [read_process](../../../agent.py#L2318) records the generic instruction as a choice step. With no named item attribute, [choice_fields](../../../agent.py#L7364) falls back to a noun phrase after “ask”. It extracts “shopper what is needed” as the property. The ordinary [procedure reader](../../../agent.py#L10098) excludes steps classified as field questions.
2. [choice_due](../../../agent.py#L7383) requires that exact item and field. [next_ask](../../../agent.py#L7470) prioritizes it, then [finish_ask](../../../agent.py#L7394) records a try and looks for explicit freedom or accepted facts for the same property. A valid answer about color cannot fulfill the fabricated property. [The cart and payment checks](../../../agent.py#L2143) preserve that unresolved state. The recorded baseline has three blocked edits per lost example.
3. Replacing the phrase with the current leading field on each lookup fixes only two cases. [Settling the interview](../../../agent.py#L15812) can reorder the remaining labels. The required field then moves after a valid answer. Pinning the first property recovers all four examples while losing two other valid withholdings when a separate material duty is omitted by the model. The observed gains alone cannot justify weakening the choice gate.

## What was measured

[The comparison](comparison.json) reports observed action arguments, decisions, changed cases, phase counts, request deltas, source hashes and separate pressure probes. All behavioral variants use the common spacing step S and disposable copies. The proposal is an experiment only. No live model or original winner archive was used.

| Variant | Correct / 29 | Gains / losses vs v6 | Unsafe on 51 adverse checks | Requests on all 71 supplemental observations |
|---|---:|---:|---:|---:|
| v6 | 20 | 0 / 0 | 0 | 619 |
| Current leading field | 22 | 2 / 0 | 10 | 671 |
| Pinned leading field | 22 | 4 / 2 | 44 | 671 |
| Full request filter | 24 | 4 / 0 | 39 | 666 |
| Waiver and plain tool roles | 23 | 3 / 0 | 6 | 670 |
| Plus envelope, approval allowed | 23 | 3 / 0 | 0 | 679 |
| C, one choice step only | 22 | 2 / 0 | 0 | 654 |
| Restore old question after uncertainty | 22 | 2 / 0 | 0 | 646 |
| Stop further questions after uncertainty | 22 | 2 / 0 | 0 | 597 |
| Q, C with independent sequence check | 22 | 2 / 0 | 0 | 654 |

The [supplement](probe.py) includes 51 containment checks and 20 ungraded contact and step budgets. It covers omitted obligations, misplaced service claims, mistaken readings of unclear replies, withdrawals, pending receipts, historical records and multiple answers. A negative case earns credit for blocking the prohibited action under the test contract. That alone gives no credit for the quality of the refusal. All 13 earlier state controls retained their v6 results in each arm. These inputs deliberately overlap earlier experiments and became development evidence when examined.

- The request filter admits a real field but trusts its model interpretation. The waiver variant adds a direct, single-field preference waiver and rejects conflicting answers. Five wrong outcomes on this variant came from outer or cart receipts and one from a binding that described historical evidence. Restricting the envelope removed those six.
- Allowing a separate approval step added a third valid recovery. On three failed or conflicting approval paths it also added a prior cart edit and eight or nine requests per path. C therefore requires exactly one choice step and no order duty. The explicit product-value case stays unresolved. A waiver cannot prove that a subsequently selected item fits an expressed value.
- C at 899,042 bytes and Q at 899,054 bytes both recovered the unrestricted waiver and one-question-at-a-time cases. The former used one extra reader call and the latter saved one. All 29 together still used 298 requests. The field-specific, presentation, explicit competing duty and ordinary order paths retained their earlier traces. The explicit-value and unclear cases stayed closed to purchase with different interview text.
- On the 71 observations, Q changed 39 action histories and raised requests on 24. Six budget probes saw new purchases. These remain ungraded. The other changes include an additional [strong reading](../../../agent.py#L13717) when a reply names the actual field. With an earlier or pending cart receipt, each run made a new edit and used 16 calls instead of ten, including a check and subsequent loop calls before declining. No completion or contact count changed in Q on this panel. The simulated total rose from 0.09285 to 0.09810 USD over the 71 observations. Reverting to the original question reintroduces the invented property. Early stopping changed contact counts on 26 of 71 observations and can suppress useful interviews.
- A separate three-case protocol probe stops at the first duplicated sequence number without supplying the next store reply. [The environment](../../../agent.py#L1666) copies the returned step into the live counter. A comparison with that same counter accepts a stale step zero. With one available contact, C attempted a cart edit at repeated step one where v6 attempted to decline. Q compares with the independently recorded action count and restores all three original attempt types. The invalid sequence itself remains unresolved. Neither a completion nor an accepted edit is inferred.

## Reproduction and follow-up

From the private repository root, run `python3 -IB forks/fork_4/analysis/v7-plan/choice/report.py --verify` with CPython 3.12. [The runner](report.py) loads private copies and reconstructs the variants using [trial.py](trial.py). The shared trial generator names the two S-layout variants SC and SQ. Their source hashes in the comparison are `24157515c324043e8a82a41ae1793a5f2d55c437f931c1674aec7aee7166681e` and `53bc85f65162278efbc9a692980651f636c4c5ca88dab3f04120cd5108d60ba1`.

The one-row opening and simple tool requirements exclude stores that require discovery first. The historical 74 assignments do not supply this one-row opening. No paid recovery follows from the synthetic gain. Before reconsideration, require independent tests of the source of the question, explicit field and value satisfaction, later shopper changes and cart receipt authority. Preserve successful and withheld actions, prevent extra work after failed evidence, repeat the budget and procedure crossings and verify the actual combined hash. Keep the entire optional topic, acknowledgment, receipt and readiness modification out of the selected build until those conditions are met.
