# fork_3 v4 review

15 December 2026 · Codex · [Frozen candidate](../../forks/fork_3/agent_v4.py) · [Reproduction and scope](reproduce-Codex.md)

**Recommendation. Keep the demonstrated four-item fix and address three checkout failures before treating v4 as a reliable upgrade.** The new cart check can duplicate an accepted addition. The new exclusion test can admit a forbidden item. The approval fix still lets a refused order through on retry. I reproduced each with controlled inputs. The saved v4 evaluation contains no observed duplicate or post-refusal order from these tests.

The build cleared its registered floor with **108/153** passes against v3's **107/153**. On the same recorded inputs, substituting v3 in all 153 v4 episodes reproduced every store action and verdict. Substituting v4 in the 153 v3 episodes changed one decline to a complete four-item order. That is the clearest evidence of the update's actual reach on these records.

## Findings in priority order

### P1 · A1 still permits an order after the shopper refuses

**Inherited failure with a partial fix.** The [order gate](../../forks/fork_3/agent_v4.py#L8139) interprets the first refusal correctly. The [outer loop](../../forks/fork_3/agent_v4.py#L11685) can call `finish` twice. The second call [resets `go` to true](../../forks/fork_3/agent_v4.py#L11555). Neither the returned message nor the gate's version increment keeps an unresolved refusal in force.

- With three store actions, the agent adds one red bowl, asks for approval and receives “No, do not place the order.” One action remains. [The step check](../../forks/fork_3/agent_v4.py#L11596) skips the gate and spends the last action on the unchanged order. Changing the reply to yes produces the same order.
- With ten actions and one message, a second gate invocation starts with an empty `said`. [The conditional at line 8151](../../forks/fork_3/agent_v4.py#L8151) ignores the repeated hold, then [the no-call branch](../../forks/fork_3/agent_v4.py#L8169) records approval. Even when the model explicitly requests decline twice, [`_v18_complete`](../../forks/fork_3/agent_v4.py#L11364) reaches [`place_lines`](../../forks/fork_3/agent_v4.py#L10674) and orders. The model never requested checkout in this test.
- The narrower control works. Calling the final `finish` in isolation after the shopper is asked there gives a decline on v4 and an order on v3. Asking again and receiving a fresh refusal also yields a decline. Running out of spend after the first refusal still leads to an order.

**Change to test.** Retain the pending approval requirement across loop retries, fallback, rescue and cart completion. Require affirmative evidence for the current cart after a refusal. If the shopper supplied a new requirement, revalidate the cart. A missing model reply or exhausted action budget cannot clear a refusal. Test both yes and no through `agent_main` with one action left and with room for a retry.

[Full entry-point traces](out/gate-native.jsonl) · [Isolated controls and requirement changes](out/gate.jsonl)

### P1 · A2 can add twice after a successful store response

**New regression.** [`cart_took`](../../forks/fork_3/agent_v4.py#L8787) searches the entire serialized response for any known product ID. In an additive store the cart already has bowl `B100`. Adding one cup `C200` succeeds. The reply contains `{"result":{"went_through":true},"notes":["B100 is low on stock."]}`. Changing only “The bowl” in the note to “B100” reverses the decision.

| Successful write | v3 purchase | v4 purchase | v4 local record |
|---|---|---|---|
| Note says “The bowl is low on stock.” | Bowl + 1 cup | Bowl + 1 cup | Bowl + 1 cup |
| Same note with the bowl's ID | Bowl + 1 cup | **Bowl + 2 cups** | Bowl + 1 cup |
| Same ID and only two actions left | Bowl + 1 cup | **Declined a complete cart** | Bowl only |

[`fill_short_cart`](../../forks/fork_3/agent_v4.py#L8782) exits before recording the successful change. [The fallback](../../forks/fork_3/agent_v4.py#L11622) can then add the missing local line again. In the opposite direction, a returned cart containing only the bowl is correctly rejected until `unavailable: C200` appears in metadata. Then the missing cup is treated as present.

**Residual gaps.** The new check stops an explicit `error` in the three targeted code paths. Other paths still let incorrect orders through.

- An acknowledgement of one unit when two were requested leaves two in local state and buys one. A failed removal with an unchanged cart can buy both the old and new cup. The [early returns](../../forks/fork_3/agent_v4.py#L8800) skip confirmation of the resulting state.
- A lone `worked=false` stops checkout. Adding a reason field lets it through. Replaying four other failure shapes found in released store feedback also buys the bowl alone. Those public observations establish that the reply formats exist. The controlled bowl orders are synthetic.
- A [model-directed cart action](../../forks/fork_3/agent_v4.py#L11438) records the intended write even on the explicit error. The subsequent fallback buys the incomplete cart.
- During a cheaper phone-set swap, the final accessory write with an explicit error stops v4. HTTP 422 [returns `None`](../../forks/fork_3/agent_v4.py#L5469). [`cheaper_set`](../../forks/fork_3/agent_v4.py#L8641) breaks out and reports success, so [`run_calls`](../../forks/fork_3/agent_v4.py#L11290) orders only the phone. This also happens on v3.

**Change to test.** Share one receipt check across model and code actions. Compare the item and expected quantity after each operation with the authoritative receipt or cart lines. Treat notes as commentary. Read the cart before retrying an ambiguous additive change. If the final state cannot be established, suppress checkout. Make an interrupted swap return an incomplete result.

[Cart traces and controls](out/cart.jsonl) · [Phone swaps](out/swap.jsonl) · [Saved receipts by source](out/cart-records.txt)

### P1 · B can convert uncertainty or an explicit exclusion into a purchase

**New regression.** [`_shuns_ok`](../../forks/fork_3/agent_v4.py#L1104) considers an exclusion satisfied when no matching field contains **every** token of the excluded phrase. For `material: not cotton or wool`, the forbidden set includes “or”. A cotton-only record lacks two tokens and passes. A nonempty placeholder also counts as material evidence. Both [partial-cart completion](../../forks/fork_3/agent_v4.py#L8758) and [strict selection](../../forks/fork_3/agent_v4.py#L1099) can act on that result.

| Controlled requirement or field | Observed v4 outcome with an empty or partial cart |
|---|---|
| Exclude cotton, choose between two known materials | Correctly selects 100% polyester |
| Exclude both cotton and wool, same two listings | Buys **100% organic cotton** |
| Exclude cotton, add a cheaper listing with material “Not specified” | Selects the unknown material over verified polyester |
| Maximum 200 cm, only a 250 cm cable available | Declines for “no more than 200 cm”, buys for “not to exceed 200 cm” |
| Exclude a 2 pin plug | Declines `2 pin`, buys `2pin` |

V3 declines all five comparisons. The clothing records come from the local catalogue. The shopper requests and parsed requirements were supplied explicitly. This tests selection once a phrase has been extracted. It does not estimate how often the model produces that phrase. The equivalent `excluding cotton` also gives polyester in the partial cart and a decline in the empty one. [The plain-value filter](../../forks/fork_3/agent_v4.py#L264) treats that wording differently.

**Change to test.** Accept only exclusions that the parser can resolve. Separate alternatives, normalize units and number boundaries, reject missing or placeholder evidence, and route limits to numeric evaluation first. An unresolved comparison should remain unknown. Preserve the single-material positive control and the successful four-item replay below.

[All 16 paired cases and field-level decisions](out/exclusions.jsonl)

### P2 · The build checks can pass without exercising the changed paths

The [registered checks](../../forks/fork_3/build-log-agent-v4.md#L129) pass. Their sensitivity is limited.

| Evidence in v4 J3/J4 | Implication |
|---|---|
| 1,965 model calls. All 153 briefs had a parsed process field. The 12 nonempty processes were all `choose`. Zero gate prompts. | No order or end approval challenge. A successful return from the gate includes the no-op path. |
| 235 additions and 21 removals. All 256 receipts matched item and resulting quantity. Zero calls to `cart_took` in native playback. | The trial cannot estimate how A2 handles a refusal or a misleading receipt. |
| `_shuns_ok` ran in two episodes and never returned true on the v4 recordings. | A list of orders on exclusion tasks gives no count of selections changed by B. |

The [reader](../../forks/fork_3/analysis/v4-build/judge34_read_v4.py#L139) checks a limited set of top-level failure keys and parsed holds. It does not validate quantity changes or report how often a required gate was challenged. [Order via](../../forks/fork_3/analysis/v4-build/judge34_read_v4.py#L186) identifies a store operation shared by model and fallback. Record the caller, approval state, receipt delta and branch counts. Report zero opportunities separately from zero failures.

There is also a cost-check mismatch. The [rule](../../forks/fork_3/build-log-agent-v4.md#L136) uses the final call's estimate. The [reader](../../forks/fork_3/analysis/v4-build/judge34_read_v4.py#L123) uses its bill. For v4 K4 `t-9bcd8e8a37…`, spend was $0.050678735 against a $0.048855556 ceiling. The $0.001823179 excess fits both the [pre-call estimate](../../forks/fork_3/agent_v4.py#L4992) of $0.0188 and the actual $0.0215246. The result still passes. Log the estimate at admission to make the check faithful to the rule.

[Gate counts](out/gate-coverage.txt) · [Receipts](out/cart-records.txt) · [Branch and cost observations](out/playback.txt)

## What changed when the inputs were held constant

I replayed both sets of recordings through both forks using the local store and shopper replica. The original agent had to reproduce **every** recorded model request, response count, store call, order, decline and component verdict before I compared the other version. No model response was used for a different request.

| Recordings | Original reproduced | Other version identical | Difference |
|---|---:|---:|---|
| v3 J3/J4 | 153/153 | v4 on 152/153 | One decline became a complete K4 |
| v4 J3/J4 | 153/153 | v3 on 153/153 | None |

For K4 `t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48`, both versions used the same 25 model outputs and agreed through 92 store calls. V3 declined at step 93. V4 accepted the knit listing `p-0ac9addd7253` under “not leather”, added it, reread four listings and ordered at step 98. The replica judged **4/4 correct** at $0.045410. Disabling only `_shuns_ok` in memory restored v3's exact actions and decline. The builder's separate refused-write control still declined at step 94.

The **independent v4 run** on that K4 scored **3/4**. Its Mary Jane line `t-cfa0144fb0` failed `request_not_met`. The related K5 passed 5/5. These outcomes explain why credit for the verified fix should stay with the controlled replay. The 306 recordings reuse tasks and one seed. They cannot establish a live race effect or exclude changes on other requests.

[Strict replay](out/playback.txt) · [Builder controls rerun](out/checks.txt) · [Independent results](../../forks/fork_3/analysis/v4-build/out/judge34_read_v4.out)

## Why the measured score barely moved

The registered minimum was 102/153. Comparing the two independent runs by task and cell gives 12 gains and 11 losses. The table counts only complete successes as passes. Unjudged outcomes contribute zero under the build rule.

| Cell | v3 passes | v4 passes | v4 gains / losses | Correct component goals, v3 → v4 |
|---|---:|---:|---:|---:|
| A–D singles | 92/120 | 94/120 | 8 / 6 | 92 → 94 of 120 |
| K2 | 8/13 | 6/13 | 0 / 2 | 21 → 19 of 26 |
| K3 | 6/9 | 4/9 | 1 / 3 | 23 → 20 of 27 |
| K4 | 0/6 | 2/6 | 2 / 0 | 13 → 18 of 24 |
| K5 | 1/5 | 2/5 | 1 / 0 | 17 → 19 of 25 |
| All baskets | **15/33** | **14/33** | **4 / 5** | **74 → 76 of 102** |
| All episodes | **107/153** | **108/153** | **12 / 11** | **166 → 170 of 222** |

- **Larger baskets gained three completions and smaller baskets lost four.** Fifteen of the 19 incomplete v4 baskets missed by one goal. The final model check approved the same IDs and counts that were ordered in 30 baskets, including **17 of the 19 failures**. A generic extra approval would repeat a decision that already passed in most failures.
- **Single-item movement depends on how unjudged cases are counted.** Among pairs with a verdict on each side, v4 gained seven and lost two. Four prior successes became unjudged, and one prior unjudged case passed. Nine v4 singles were unjudged. The net increase of two is compatible with ordinary variation between the saved runs. The cross-replays found no changed single-item decision.
- **The main gap is identifying the decisive property.** Goals flagged with `hidden_needs` passed 6/26 in baskets. The others passed 70/76. These groups contain different tasks. Of the 26 wrong goals, 16 received `needs_not_found`, nine `request_not_met` and one `not_the_best_option`. All 33 baskets used three messages each. Of the 16 missing-need cases, 14 received a question routed to that goal. Twelve had already exposed a historically accepted listing in detail or comparison, and the other four returned one in search. Exposure alone cannot establish that the agent recognized a fit.
- **Very few replies revealed a decisive value.** The 26 flagged basket goals contained 30 hidden requirements. Only five matched a recorded disclosure in a reply routed to the right goal. All five goals with such a match passed, against one of 21 without a match. Four of the five matches repeat the same task across basket sizes. This small, concentrated sample supports testing question choice and cannot establish the expected benefit.
- **Dining set `t-20fcb00ff0` failed all eight placements.** Only one placement mentioned table base, in a multiple-property question. No reply gave “trestle”. In K4 and K5, the three questions covered router power consumption, cola flavor and seating. The hidden fields concerned download speed and network, pack type and table base. This gives a concrete test for which property to ask about under a fixed message limit.
- **Glasses `t-fc0b16b797` failed all four singles.** The final check approved the ordered line each time. The request asks for support up to ±6.00. Cells B and C selected a listing whose `power_lenses` is `0.1-0.4`. The recorded decline label is correct in 13/13 prior examples. Distinguish evidence that a range reaches the requested endpoints from a value lying inside the range.

[Paired counts and task matrix](out/paired.txt) · [Messages, catalogue evidence and historical labels](out/exposure.txt) · [Earlier v3 analysis](../fork-diagnostics-2026-12-15/fork_3-v3-analysis-Codex.md)

## Build decision and next tests

- The frozen [manifest](../../forks/fork_3/agent_v4.json) matches the [saved gate report](../../forks/fork_3/dist/gate-v4-build.json). At review time the working, packaged and frozen v4 files were identical, **898,325 bytes**, leaving 1,675 bytes to the 900,000 boundary. The frozen file supersedes the older status line at the top of the build log. The review used the frozen copy throughout.
- V4 passed 42/42 v3 fixtures and 24/24 v4 fixtures. V3 passed 9/24 of the latter, which include tests of new helpers. The experimental question-pairing arm passed 29/29 with its extra checks. In [JC](../../forks/fork_3/analysis/v4-build/out/jc_read_v4.out), 112 pairs yielded 67 → 70 held-back values heard, below the required gain of four. Passes fell 68 → 64 overall and 31 → 26 in C+D. Keeping the arm out follows the registered rule. These counts describe the tested shopper variants. The [v5 draft](../../forks/fork_3/update-plan-agent-v5-draft-2026-12-15.md) proposes different pacing conditions.
- Prioritize the three P1 controls, with both positive and negative outcomes, and keep the K4 replay as a regression test. Then measure question choice by whether the answer changes the viable listings and the entire order succeeds. Report K2–K3 and K4–K5 separately. Include multi-item cases when testing interview changes. Keep task IDs and expected values in evaluation data only.

Only offline fixtures, archived records and the local replica were used. No new paid evaluation, release or source change was made. The [race 54 observation](../../forks/fork_3/build-log-agent-v4.md#L222) concerns v0. This review makes no v4 race-performance claim.
