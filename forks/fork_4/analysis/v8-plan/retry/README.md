# Retry analysis for fork_4 v8

**Select an immediate same-cart veto only on a verified simple sale.** The [comparison](comparison.json) starts at v7 commit `38ad41b07b9bf3d2de76e65afa9e205dc820400f`. The control and its distribution are 899,791 bytes with SHA-256 `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9`. All tests used private disposable candidates and scripted local stores. They establish effects on these contracts only.

The [transform](retry.py) accepts the pinned four-space source. It reuses the v7 proof of a simple sale before [reducing indentation](../capacity.py). The [ticket change](../economy.py) is applied independently after compaction. From the private repository, run `python3 -IB forks/fork_4/analysis/v8-plan/retry/retry.py` to recreate both proposed source hashes in memory. This does not write an agent. The input runners and individual action logs are protected and remain outside Git.

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| Compact only | 825,901 | `ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b` |
| Compact and retry | 828,576 | `c6e2f54c4c982d12ccca00746597a0f5ddb3704a08c058ca71cfec026d8226aa` |
| Compact, retry and ticket guard | 828,657 | `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f` |

## Cause and scope

The [v7 review](../../v7-build/independent/transfer/README.md) found six repeated checkout transmissions on conventional permission. Two followed payment uncertainty, two followed a higher total and two followed withdrawal of the product. The observations do not establish duplicate debits. A single-use exact-price answer on the same store and step budget sent only one checkout. Varying the refusal while retaining ordinary permission also changed the result. A recognized stockout prevented a second attempt. These comparisons isolate both the approval lifetime and the refusal reader.

1. In v7, `message_evidence` stores an order key for an accepted answer. The ordinary `grants` route can leave this key available after payment. Exact-price and limited approvals use `_once`, consumed at dispatch. The order key covers the basket and shopper terms. A pending transfer or text-only rejection need not change it.
2. `Runtime.act` clears the previous `stale_order` when it dispatches an action. Its original refusal reader writes a fresh copy only for a narrow stockout report. The first wrong decision is allowing a second purchase on the same unaltered permission and receipt. A nonterminal response alone cannot establish reusability. The normal loop, forced finish and bare finish all reach the same dispatch check. A local repair to one caller would leave the others exposed.
3. The proposal separates `simple_sale` from the v7 reply classifier. Existing limited grants retain their original price and scope checks. Ordinary grants still decide permission. A separate marker records only a conventional, clean, direct reply on the eligible four-operation store. It requires the single unmodified opening, one matching item and quote, verified edit and current basket, single required contact, distinct parameterless payment and neutral exit, and no inferred terminal arguments. It cannot grant an order.
4. Only the immediately following dispatched purchase can use that marker. On a direct nonterminal receipt, `stale_checkout` recognizes an unresolved payment or explicit retry prohibition, a strictly higher same-currency total on rejection, or a discontinued item. It accepts a limited set of complete statements and refuses unsupported fields or mixed instructions. It writes the existing `stale_order` snapshot. The next immediate order on that basket is blocked. No consent, denial, basket, price, contact allowance or terminal selection is rewritten.
5. The existing dispatch lifetime still clears the snapshot on any intervening action. This permits recovery after a confirmed rejection and correction. It also leaves unverified retries after an unrelated action unresolved. The separate `hold_exit` writer continues to handle recognized dangerous exits on the v7 limited route. Only an already active hold denies new inference tickets. No new exit hold is introduced by this retry proposal.

## Controlled results

Each group was checked against the unchanged v7 source. The compact control is identical across all 1,385 observations. One group reuses the 583 v7 controls. Additional panels were locked with v7 outputs before testing their target revisions. These are development controls once inspected. Different panels vary overlapping situations and should not be pooled as a forecast.

| Panel | n | Effect of the selected retry guard |
|---|---:|---|
| Previous entry, choice, authority, settlement and wording | 583 | Six immediate repeat transmissions prevented. Three additional sessions end through a neutral exit. All other records unchanged. |
| New entry and competing contract evidence | 282 | 42 of 54 unresolved repeats and 18 of 18 invalid price or product repeats prevented. 120 successful orders or authorized polls retained. |
| Cart replacement and renewed authorization through actual dispatch | 100 | All records unchanged, including 16 permitted replacement purchases and six permitted retries on the existing cart. |
| Intervening action through the entry point | 45 | 21 valid completions retained. The other 24 unverified retries persist. |
| The same intervention forced at dispatch | 45 | The same 21 valid completions retained and 24 unverified retries remain. |
| Additional receipt wording | 240 | 60 repeated attempts under uncertainty or a prohibition and 42 stale price or product attempts prevented. All 60 invited retries succeed. All 78 ungraded histories unchanged. |
| Ticket activity under long and constrained budgets | 90 | No effect from retry. The ticket guard affects 12 existing holds only. |

For every changed retry record, the first three actions through the initial payment, their arguments, customer text, total model requests and simulated cost are unchanged. The next actual operation is the contract's parameterless neutral exit. A terminal session under unresolved payment receives no purchase credit. No valid completion was lost. The receipt branches operated independently on 1,295 paired observations.

| Branch alone | Previous 583 | New 282 | Renewal 190 | Wording 240 |
|---|---:|---:|---:|---:|
| N, pending or explicitly prohibited | 2 | 42 | 0 | 60 |
| P, higher price | 2 | 12 | 0 | 18 |
| D, withdrawn product | 2 | 6 | 0 | 24 |

Each cell counts suppressed transmissions. The selected retry output equals the disjoint union of these branches. The combined output also equals the disjoint union of the retry and ticket experiments on all 1,385 observations. Of the original 583 cases, the existing 72 warned exits remain unfinished. The ticket guard removes 216 requests on those cases, 36 savings of one call and 36 savings of five calls, or 32,400 simulated microdollars. No behavior changes there. The additional 90 scheduling checks span four through 45 steps and ordinary, exhausted and disabled inference. They show 734 → 682 total model requests, 52 → 0 tickets after a hold and 118 → 130 local scheduling checks after a hold. The maximum is six local checks per session, up from five. There is no new dispatched or blocked action, unpriced work or outstanding reservation. The tests do not establish a wall-clock benefit.

## Rejected options and residual risks

- A blanket stop after a nonterminal payment (`all`) loses 102 valid completions on the new 282 cases and aborts a separate required cart replacement. Treating every approval as single-use (`once`) also loses 102 there, adds 132 requests and exposes 36 additional financial exits. A pending flag alone (`loose`) loses 84 and exposes 36 additional financial exits.
- A narrower early proposal (`pending`) still loses 30 authorized poll actions and adds 15 financial exits because the opening item, prior cart receipt or shopper envelope can declare different semantics. The full contract check prevents those changes. An immediate stale marker alone without that proof (`stale`) also loses 54 and adds 33 financial exits.
- The strict persistent vetoes (`plain` and `both`) preserve the original approvals but lose three successful post-correction retries at entry and three corresponding forced checks. A later receipt can confirm that no charge occurred and explicitly restore the original price and stock. The adjacent versions retain these successes. The intermediate `broad` version protects only 48 of the new entry cases and ten additional wording cases. The final named classifier protects 60 and 102 respectively.
- Residual risk is substantial. Twelve unsupported or mixed state reports and all 72 risky-exit entry cases still repeat in the new panel. Of the latter, 36 already expose a financial exit on v7. All 27 unverified seeded reattempts and the intervening-action failures also persist. No empirical frequency follows from these selected stress cases. Interpreting a new charge state, a poll operation or a changed contract requires further evidence.

The JSON maps candidates to summaries by result digest. `repeat_or_poll` includes permitted second calls. `unsupported_repeat` is limited to the cases with an explicit adverse oracle. `successful_purchases` counts fixture-confirmed purchases or completions after an authorized poll, and excludes ungraded transmissions. Each arm lists its actual coverage. No missing panel is credited as a pass.

Rollback can remove one receipt branch without affecting either of the others on the measured panels. A shared proof failure requires dropping the retry transform entirely, retaining only the verified size and separately accepted ticket changes. A ticket regression can independently revert to the retry-only arm. Repeat these controls on actual source and distribution before accepting a build. No live evaluation, freeze or submission is authorized by this experiment.
