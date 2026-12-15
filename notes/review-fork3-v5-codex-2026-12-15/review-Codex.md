# fork_3 v5 review · me v2

15 December 2026 · Codex · [Frozen source](../../forks/fork_3/agent_v5.py) · [Reproduce the evidence](reproduce-Codex.md)

**The first fix should be per-item quantity verification.** The new receipt check refused **1,541 of 5,031** historical mixed-quantity writes whose item IDs and counts matched the store exactly. Reordering the requested items removed every rejection. The same bug can accept a short order. The approval and exclusion changes also leave reproducible paths to buying something the shopper rejected.

These are findings on the [submitted build](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md#L7). Historical counts measure the decision made by the frozen function on earlier store responses. Controlled stores demonstrate the checkout consequences. Neither measures the frequency of v5 failures in race 55.

## P1 · The first item's quantity decides the whole basket

**New regression in A2′.** [`cart_took`](../../forks/fork_3/agent_v5.py#L8790) flattens the write and takes the first positive integer as `want`. [Line 8820](../../forks/fork_3/agent_v5.py#L8820) compares every returned item to that same lower bound. Pairing between IDs and quantities is lost. Both [automatic completion](../../forks/fork_3/agent_v5.py#L8783) and [`place_lines`](../../forks/fork_3/agent_v5.py#L10675) use this answer.

| Controlled whole-cart write | Store contents | v4 | v5 |
|---|---|---|---|
| Finish with 2 bowls, 1 cup | Exactly requested | Orders | Writes twice, declines |
| Place 2 bowls then 1 cup | Exactly requested | Orders | Stops |
| Place 1 cup then 2 bowls | Same contents and receipt | Orders | Orders |
| Place 1 bowl then 2 cups | 1 bowl, **1 cup** | Buys short | **Buys short** |
| Place 2 cups then 1 bowl | Same short receipt | Buys short | Stops |

The false rejection is new. The short order is an inherited failure that A2′ fixes in only one ordering. [Paired checkout traces](out/receipts.jsonl)

### The planned race check fails on the frozen code

I reran the [plan's historical comparison](../../forks/fork_3/update-plan-agent-v5-2026-12-15.md#L82) using the [previous selection rule](../review-fork3-v4-wesley-2026-12-15/scripts/positive_evidence.py) and the same input folders. It selects 40,814 additions, including 40,805 with an ID echo or success flag. V5 rejects **1,542** of those positives. Of nine responses previously identified as refusals, v4 catches five and v5 catches seven. The two remaining cases have malformed ID arguments and no recognized item. [Line 8817](../../forks/fork_3/agent_v5.py#L8817) accepts them after the failure-key filter misses `issue_text` or `problem_text`.

A second, stricter check compares complete item-to-count maps across five store tools. It requires unique IDs, all known from earlier observations, positive quantities and an exact response. This removes ambiguity about what the store took.

| Race and tool | Exact matches | Mixed counts | Wrongly rejected by v5 |
|---|---:|---:|---:|
| 50 · `set_selection` | 1,253 | 576 | 307 |
| 50 · `stashToCart` | 2,392 | 1,320 | 349 |
| 51 · `HoldSelection` | 1,748 | 551 | 338 |
| 51 · `setToCart` | 1,936 | 756 | 293 |
| 53 · `SetToCart` | 2,532 | 1,828 | 254 |
| **Total** | **9,861** | **5,031** | **1,541** |

V4 accepted all 9,861. V5 rejected **30.6%** of exact mixed-count writes. On every exact row the rejection was predicted by the first quantity exceeding the smallest. Sorting only the requests by ascending quantity, while holding each receipt fixed, reduced wrong rejections to zero. The broader count of 1,542 includes one response outside this exact set. [Historical replay](out/history.txt)

**Fix and acceptance test.** Retain each ID with its own operation and target count. For replacement carts compare full maps, including unwanted residual items. For incremental writes compare against the expected result of applying the delta once. Verify both missing and excess units. Require identical outcomes for every permutation of the same request and receipt. Sorting requests is a diagnostic control only.

## P1 · An uncertain addition can be repeated, and a short order passes the build test

**New duplicate-order path.** A synthetic store accepts one cup and replies `{"status":"Cart updated."}`. Without a cart view, [the receipt check](../../forks/fork_3/agent_v5.py#L8808) cannot establish success. [`fill_short_cart`](../../forks/fork_3/agent_v5.py#L8782) leaves the local cup count at zero. [Strict rescue](../../forks/fork_3/agent_v5.py#L11646) adds another cup. The next reply explicitly reports two. The lower-bound check accepts two for a request of one, the local cart records one and v5 buys two. V4 buys one. An empty first response gives the same regression. With a readable cart, v5 checks it and buys exactly one. [Retry controls](out/retry.jsonl#L3)

**The existing quantity case is a false pass.** The [build test](../../forks/fork_3/analysis/v5-build/checks_v5.py#L45) checks only that at least two writes occurred. Its [own recorded trace](../../forks/fork_3/analysis/v5-build/out/probes/cart.jsonl#L15) shows two cups requested, two recorded locally, **one purchased**. I reproduced that output and the reported 69/69. A second explicit short count stops v5. Substitute a generic success flag on the capped retry and it buys one, even with a cart view available. [Matched variants](out/retry.jsonl#L7) · [Fresh check results](out/checks.txt)

**Fix and acceptance test.** Preserve an unresolved write across rescue attempts. Require a readback before another additive call, or decline if reconciliation is impossible. After a partial receipt, demand quantity evidence before trusting a generic flag. Assert the actual purchased map and local state against the request in the fixture. Count an incorrect purchase as a failure even after multiple attempts.

## P1 · A stock check or undecided reply can clear an explicit refusal

**Residual A1′ failure.** V5 now handles a single refusal correctly. I ran the unmodified `agent_main` with a local model and store. The model's work loop only adds the bowl. The gate records the refusal and the cart never changes.

| Shopper and subsequent step | v5 outcome |
|---|---|
| Yes | Orders |
| No | Declines |
| No, then a second no | Declines |
| No, then explicit yes | Orders |
| No, then “I need more time to decide.” | **Orders** |
| No, then a required read-only inventory check | **Orders** |

The final gate in both failures still reports the approval step as incomplete. [`gate`](../../forks/fork_3/agent_v5.py#L8165) sets `approved` from the presence of entries in `said`. [Store results](../../forks/fork_3/agent_v5.py#L8193) and shopper messages both populate that list. Clearing `order_hold` then disables the [last check before sending the buy action](../../forks/fork_3/agent_v5.py#L5399). V4 also buys in both cases. [Native traces](out/approval.jsonl#L8)

**Fix and acceptance test.** Track approval separately from procedure completion. Require an affirmative shopper response after the refusal, tied to the current cart, with the approval step completed. Retain the hold after uncertainty, unrelated tool results and exhausted messages. Test the positive and negative sequences above through the full episode.

## P1 · A hyphen changes whether the agent buys an excluded pack

**New empty-cart failure in B′.** The same request excludes multipacks. I varied only the parsed wording, using in-stock catalogue records. With `excluding multipacks` v5 selects a single for 59. With `excluding multi-packs` it orders a six-piece pack for 18. V4 declines both in the empty-cart path. With a partial cart the hyphenated failure occurs in both versions.

| Excluded pack wording | Literal multipacks accepted | Six-packs accepted | Singles accepted |
|---|---:|---:|---:|
| `excluding multipacks` | 0/41 | 3/3 | 29/29 |
| `excluding multi-packs` | **41/41** | 3/3 | 29/29 |

[`_words`](../../forks/fork_3/agent_v5.py#L4138) splits the hyphen. [`_shuns_ok`](../../forks/fork_3/agent_v5.py#L1107) then removes the field's own words, losing `pack`. The remaining `multi` fails to match `multipack`. [`_v16_fit`](../../forks/fork_3/agent_v5.py#L1092) now allows this decision to bypass the previous plain-value check. In a separate shirt pair, `not short` selects the long sleeve while `excluding short sleeved` buys the short sleeve.

The [catalogue test](../review-fork3-v4-wesley-2026-12-15/scripts/exclusion_wordings.py#L74) uses content-word overlap to decide what is excluded. Its reported 0/755 is limited to that label definition. A six-pack and a multipack need independent semantic labels. The probes fix the parsed requirements and measure downstream behavior only. [Catalogue rows and checkout results](out/exclusions.jsonl)

**Fix and acceptance test.** Normalize joined and split terms before removing field names. Check pack count and pack size together. Use independent labels for equivalent wordings and ambiguous fields. Keep unknown evidence from authorizing automatic completion.

## What the measured results establish

The [submission record](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md#L7) identifies `me` v2 as fork_3 v5. It qualified at 51/60, versus [53/60 for `me` v1](../../notes/submissions/fork3-v0-ridge-hot1-2026-12-14/README.md#L11), which was fork_3 v0. V4 was the development baseline and never submitted. This review uses the frozen v5 hash `e0358796…`, 890,562 bytes. The working and packaged files matched it at review time.

### Fresh checks and paired outcomes

I reran the original fixtures, regenerated the five sets of inputs to the v5 checks and reproduced both saved evaluation reports. V5 passed 42/42 v3 checks, 23/24 v4 checks and 69/69 checks under the v5 assertions. The v4 mismatch is expected because the returned cart still held the supposedly removed line. The v5 result includes the short-order false pass documented above. The earlier knit K4 control still orders when accepted and declines when refused. The experimental question pairing variant remained below the JC2 threshold, with a weighted disclosure gain of 3.20 against 4. [Fresh outputs](out/checks.txt)

| Same seed and task list, separate model runs | v0 · me v1 | v4 | v5 · me v2 |
|---|---:|---:|---:|
| Single passes / 120 | 97 | 94 | 91 |
| Unjudged singles / 120 | 3 | 9 | 9 |
| Complete K2–K3 baskets / 22 | 12 | 10 | 12 |
| Complete K4–K5 baskets / 11 | 1 | 4 | 4 |
| Correct basket goals / 102 | 74 | 76 | 80 |
| **Complete episodes / 153** | **110** | **108** | **107** |

V5 clears its registered floor of 103 with nine gains and ten losses relative to v4. Among the 109 single tasks judged on both v0 and v5, the correct counts are **90 and 89**. This corrects the earlier 89 and 88 comparison. The gap remains one. The total pass counts include every episode with unjudged outcomes counting as non-passes. [Independent recount](out/outcomes.txt)

### Cross-replay isolates the v5 change

Using the saved requests, responses, elapsed model times and local store, I first reproduced each original run. Substituting v5 into **153/153 v4 recordings** and substituting v4 into **153/153 v5 recordings** yielded identical store actions, orders, declines and verdicts. Playback stops before reusing a reply on a different request. This evidence supports no measurable change in decisions on these inputs. It leaves the adverse cases above untested by the main evaluation.

- There were no order or end gate prompts among 1,998 v5 model requests. The successful gate returns include immediate exits.
- V5 executed 241 receipt checks in 145 episodes, all successful. The 241 recorded store writes each updated one item and matched the resulting count. Whole-cart quantity pairing never arose.
- All 758 exclusion helper calls across 15 v5 episodes returned unknown. V5 on the v4 recordings also made no resolved exclusion decision.

[Playback on v4](out/playback-v4.txt) · [Playback on v5](out/playback-v5.txt) · [Recorded opportunities](out/outcomes.txt)

### P2 · The test reports still need two corrections

1. [The registered report](../../forks/fork_3/build-log-agent-v5.md#L65) calls for counts of opportunities and outcomes. [The reader](../../forks/fork_3/analysis/v5-build/judge34_read_v5.py#L139) reports orders after selected failure keys and holds. Add separate counts for attempted, rejected and ambiguous receipts, full-cart tools, genuine approval challenges and resolved exclusions. Include the historical check above before concluding that A2′ meets its plan.
2. [The same reader](../../forks/fork_3/analysis/v5-build/judge34_read_v5.py#L123) compares excess spend with the final bill. The rule uses the estimate at admission. I measured both in playback. K5 `t-6fd2a792df…` spent $0.05199808, about $0.0031425 above the $0.04885556 ceiling. Its last judgment was estimated at $0.0188 and billed at $0.0225006. The outcome passes either way. Persist both values and test the registered one.

### Remaining performance constraint

A real improvement since v0 was retaining a usable question plan in long baskets. Nonempty plans rose from 1/11 to 11/11, with mean call time dropping from 35.96 to 15.48 seconds. **Only 2/14 hidden requirements in K4–K5 were disclosed in each version**, including v4. Across all v5 baskets, goals carrying hidden needs passed 8/26 and other goals passed 72/76. The groups contain different tasks. Of 17 incomplete baskets, 14 missed one goal and 16 had a final model approval matching the IDs and quantities actually ordered.

For the next build, fix the four purchase failures first. Test question selection separately by measuring which answer changed the choice and whether the entire basket passed. Keep the one-seed score, the historical receipt test and the live race readout separate. The submitted source and the registered race protocol were left unchanged.
