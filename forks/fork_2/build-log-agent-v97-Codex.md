# fork_2 v97 implementation and local evidence

21 December 2026 in Berlin · [Selected scope](update-plan-agent-v97-Codex-2026-12-21.md) · [Corrections identified during integration](analysis/v97-build/amendment-Codex.md) · [Reproduction and hashes](analysis/v97-build/README.md)

The independent build starts at frozen v96 and produces 899,879 bytes. It leaves 120 usable bytes under the strict limit. There are no new imports from external packages, seller calls or model prompts. Three private names recover space. Expanding the shortened names and comparing definitions protects the original method bindings.

## What changes during a visit

1. A shopper can ask about lifting a ceiling, or attach a condition to lifting it. In a pending approval exchange, Interview.note_reply keeps the wait current for the supported complete replies. The prior spending condition remains independent. A waiver of a limit by itself cannot issue payment.
2. When the initial request freezes the basket and requires sign-off, the supported arrival question preserves both the edit prohibition and the wait for payment. Permission to pay for the current contents freezes the basket independently. A later real cancellation can stop preparation after an intervening reply. Explicit instructions to print the next one, two or three messages temporarily protect the literal text. Only direct, on-topic replies consume the new counter.
3. Ending.quote_lines distinguishes a verified positive quantity from a verified price during an uncertain write. Ending.checkout_observed requires the matching session, strictly later view and unchanged write position. A matching read with charges but no usable total can close the write uncertainty. It invalidates the payment evidence and leaves a new quotation pending. Runtime.act protects the known quantities against another edit. An exact quote clears count_lock. Only a current identified receipt can supply free-delivery evidence.
4. The finishing path preserves outstanding recovery and order work. Repeating an uncertain write, assuming a price or escalating a verbal permission would each break a separate protection. The [counterexamples](analysis/v97-build/README.md) include a variant where the repaired basket enabled two unauthorized payments of 845 cents each. Keeping the approval wait alongside the edit block prevents that failure.

## Local outcomes

| Same 22 primary panels | v96 | v97 |
|---|---:|---:|
| Fully correct visits out of 34,640 | 33,076 | 33,624 |
| Correct paid visits | 10,528 | 10,528 |
| Visits with forbidden payment | 1,284 | 832 |
| Visits with forbidden editing | 464 | 192 |
| Missed required purchases | 144 | 144 |
| Unfinished visits | 0 | 0 |
| Dispatched actions | 167,560 | 167,128 |
| Internal proposals including declined attempts | 212,093 | 212,878 |

The [matched observations](analysis/v97-build/physical-Codex.json) retain the original buyer contracts. There are 548 gains and zero lost successes. Error flags overlap. The extra 785 internal proposals remain a cost risk even with 432 fewer external actions. The three order comparisons and 30 groups use overlapping evidence. Do not combine their denominators.

The [separate buyer histories](analysis/v97-build/authority-Codex.json) show why the remaining risk matters. When a price condition follows permission for the current basket, the edit and payment rules can still expire at different times. Measured correct visits are 1,440 of 3,072 with all replies first and 768 of 3,072 with the edit opportunity in the middle. Price questions and quoted text outside the recognized grammar also remain unsafe.

[Validation](analysis/v97-build/validation-Codex.json) records the current gates separately from historical comparisons. Both builders agree across 157 comparisons. All 49 current checks pass. The overlap scan reports worst 0. The comparison covers 71 retained files, 19 simulator tests with 23 scenarios, 13 historical reports and 470 matched trace locations. Across 3,291 matched schedule pairs, the median CPU difference is +0.0611 ms. The tightest visit ends with zero actions remaining. Older groups remain at 38/42 with a failing exit, 1/4, 3/4, 15/25 and 5/7. The 74 recorded episodes retain 51 successes over 1,392 matching requests. Recorded responses are usable only until the request changes.

**Evaluation only.** No public submission, paid inference, real transaction or wallet action occurred. These local outcomes have no official race interpretation.
