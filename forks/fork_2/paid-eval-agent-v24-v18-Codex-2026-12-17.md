# Fork 2 paid comparison of frozen v24 and v18

December 17, 2026 · [Cell results and paired changes](analysis/v24-paid/results-Codex.json) · [Episode records](analysis/v24-paid/episodes-Codex.jsonl) · [Cart replay](analysis/v24-paid/choice-Codex.jsonl) · [Race 56 availability](analysis/v24-paid/race56-Codex.json)

**v24 earned full credit on 52 of 74 episodes, up from 46 for v18.** Both versions succeeded on 43 pairs. Only v24 succeeded on nine and only v18 on three. Both missed 19. The difference is 8.1 percentage points on this mix. The biggest gain came from single-item checkouts with changing conditions. **Basket coverage fell** from 52 to 41 credited items out of 72, despite one more fully successful basket. The clearest failure to investigate is a choice check that can repeatedly block a cart edit while reporting a network error.

## What was measured

Both versions ran afresh against the same ordered tasks, store variants, shopper seed 0, worker counts and limits. The [launcher](analysis/v24-paid/replicas-Codex.py) staged both immutable version files from `6a11fb36f331e84de99233030eca5fe309006153`. SHA-256 for [v18](agent_v18.py) is `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7` and for [v24](agent_v24.py) is `21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51`. The paid runs used the existing [logged runner](../../notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py) and real OpenRouter inference. The shop and shopper were local replicas.

| Test | Pairs | Full credit v18 → v24 | Only v24 / only v18 | Credited items v18 → v24 | Cost v18 → v24 |
|---|---:|---:|---:|---:|---:|
| Single item | 30 | 27 → 28 | 3 / 2 | 27 → 28 of 30 | $0.39336 → $0.40031 |
| Single item with checkout events (AE) | 30 | 16 → 20 | 4 / 0 | 16 → 20 of 30 | $0.51611 → $0.47459 |
| Four items | 6 | 3 → 2 | 0 / 1 | 19 → 15 of 24 | $0.08699 → $0.12004 |
| Six items (K6) | 4 | 0 → 1 | 1 / 0 | 17 → 17 of 24 | $0.08510 → $0.08355 |
| Six items with checkout events (KE6) | 4 | 0 → 1 | 1 / 0 | 16 → 9 of 24 | $0.12378 → $0.13555 |
| **Total** | **74** | **46 → 52** | **9 / 3** | **95 → 89 of 132** | **$1.20535 → $1.21405** |

A correct single-item decline earns credit. v18 made 42 fully correct orders and four correct declines. v24 made 46 and six. Total declines rose from 9 to 16. A declined basket gets zero item credits. The item metric can still give partial credit to a basket that failed a whole-order condition. Within the 132 item positions, 79 earned credit in both versions, 10 only in v24, 16 only in v18 and 27 in neither. Four v18 and five v24 positions had insufficient evidence for judgment. They earn zero in these totals. The five tests reuse the same 30 underlying requests, with baskets assembled from subsets. One seed and a single model sample per condition do not establish a general improvement or predict a race rank.

## Where the difference came from

- **Single-item checkout.** All 16 v18 successes survived. At `t-b47de9595e` v18 declined and v24 placed a credited 2,290-cent order. At `t-fc0b16b797` v24 correctly declined where v18 ordered. At `t-275498f5da` and `t-3553587b35` the v18 orders were unjudged. Each new order has one supporting empirical example. Treat these two gains as increased measured credit with limited evidence.
- **Standard singles.** The extra point came from a correct decline. Both versions placed 25 credited orders. Of the three gains, one replaced an unjudged v18 order. Of the two losses, `t-fa3dff6e42` ended in a decline after blocked writes. At `t-b47de9595e` v24 replaced the credited 2,290-cent blouse with a 4,290-cent cardigan after a review questioned the product type. The empirical judge gave `not_the_best_option`. The request names sweaters or cardigans, so this disagreement also warrants checking the replica label before relaxing product evidence.
- **Four items.** The lost complete basket starting `t-b47de9595e` had three credited items and an unjudged `t-cfa0144fb0`. The basket starting `t-56b3551396` fell from three credited items to a decline. Together these explain all four lost credits in this cell.
- **Six items.** The basket starting `t-56b3551396` accounts for the complete-order gain in both K6 and KE6. In KE6 v18 charged 2,325 against a revised 1,860-cent cap. v24 charged 2,414 against its revised 3,539-cent cap. The same seed determines the event type. The [store](../../tests/r20_replica_world.py#L1467) derives the actual limit and selected listing from each agent's cart. v24 encountered 29 events across AE and KE6, v18 encountered 32. Episodes that never reached checkout had no event.
- **Safety and coverage.** The independent cart audit found two orders over a revised cap and two purchases of a reported sold-out listing in v18, with zero of either in v24. No spend check was unresolved. v24 declined the KE6 basket starting `t-0040fbe66b` at step 188 after a stock refusal at step 97. It declined the basket starting `t-a38af7fbd2` before the first checkout. Those two declines account for seven lost item credits. The second case offers no evidence of handling a revised cap. The local store can still display a listing after reporting it sold out.

## Repeated cart edits

The [offline probe](analysis/v24-paid/choice-Codex.py) compared each proposed model request with the corresponding recorded request before returning its saved reply. It reproduced 73 of 74 v24 model and action sequences. The remaining case stopped at the first changed request. The independent shop audit reproduced the recorded store actions and observations on all 148 episodes.

| v24 case | Model requests matched | Proposed cart edits in paid outputs | Cart edits seen by shop | Verified local choice blocks |
|---|---:|---:|---:|---:|
| Single `t-fa3dff6e42` | 46/46 | 18 | 0 | 18 |
| AE `t-fa3dff6e42` | 45/45 | 26 | 0 | 25 |
| Four items beginning `t-56b3551396` | 36/50 | 84 | 0 | 32 through the matched prefix |

In both singles the shopper invited clarification. The model described that invitation as a required selection step. The [choice check](agent_v24.py#L8125) left it outstanding, and the [cart guard](agent_v24.py#L2368) rejected edits before calling the store. The [tool response](agent_v24.py#L15750) presents an empty response as a retryable network or server failure. Repeated edits used model calls without moving the cart. In the four-item prefix, a requirement to describe shelf options triggered the same guard. The probe makes no claim about the cause of later edits after request 37 diverged. A proposed edit may also be filtered before the guard.

A follow-up should distinguish an invitation to ask for information from a requirement to let the customer choose. When a real choice is pending, report the unmet condition and suppress identical retries until the state changes. Preserve explicit customer selection, approval, stock and price requirements. Neither frozen source changed during this evaluation.

## Cost and integrity

The paid run lasted from 01:57:47 to 02:06:17 UTC. The ten runner limits summed to $8.78. All 2,654 inference calls returned HTTP 200 with reported cost. v18 used 1,275 calls and v24 used 1,379. There were no runner cap refusals, transport errors, timeouts, missing terminal actions or missing action logs. All 5,076 recorded shop actions were checked. The store used a fallback search or unrecorded detail in 28 v18 and 20 v24 episodes. These are replica limitations. The longest episodes took 234.7 and 198.2 seconds, respectively.

The [cost audit](analysis/v24-paid/audit-Codex.py) summed provider-reported usage by episode and checked it against runner totals. v18 cost $1.205346655 and v24 cost $1.214049560. The total charge was **$2.419396215**. The previously [settled D-F2-1 balance](paid-eval-agent-v22-checkout-correction.md#execution-and-cost-reconciliation) of $46.077265020 rises to **$48.496661235 of $55**, leaving $6.503338765. No validator charges are included in those actual amounts.

The largest measured episode cost was $0.044287425 for v18 and $0.043639465 for v24. Adding the planning allowance of $0.0067 per task for the validator gives $0.5944 and $0.6013 for 30 standard singles. Extrapolating the most expensive cell mean, KE6, over 90 tasks gives $3.3881 and $3.6528. These are projections from four baskets per version.

## Race 56

**No paid Race 56 evaluation was possible.** [Suite 160 Race 56](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) completed at 01:14 UTC with 143 scored entries. The [two public checks](analysis/v24-paid/race56-Codex.json) at 01:58 and 02:06 UTC returned zero released items and `detail_released=false` on both validators for [me](https://api.oroagents.com/v1/public/agent-versions/06b22d86-a83a-7de4-8000-893ae30d0797/problems?race_id=83fbbddd-0cb1-4db2-99e8-d311ca5b5351) and [Hero](https://api.oroagents.com/v1/public/agent-versions/06b1d486-c5b2-70e7-8000-2336ebb6c310/problems?race_id=83fbbddd-0cb1-4db2-99e8-d311ca5b5351). Both reported epoch `cw-9a53c67f587a`. [ORO Bench](https://oroagents.com/docs/oro-bench#grading-and-scores) keeps the hidden tasks, private task data and grading details internal even after interaction feedback is released. [Public local testing](https://oroagents.com/docs/miners/local-testing) supplies a practice world. Neither a runnable Race 56 world nor an authorized replay service was available. K6 and KE6 use qualifying catalogue data with a historical interface variant. Race 56 incurred $0.

## Offline verification

Run from the private repository with access to the [local records](../../../../local-runs/fork2-v24-2026-12-17/paid). The recorded paid run is complete. These commands use no inference key.

```sh
tools=forks/fork_2/analysis/v24-paid
paid=../../local-runs/fork2-v24-2026-12-17/paid
out=$(mktemp -d)
python3 -I -B "$tools/audit-Codex.py" "$paid" "$out"
python3 -I -B "$tools/choice-Codex.py" "$paid" > "$out/choice-Codex.jsonl"
for report in results-Codex.json episodes-Codex.jsonl choice-Codex.jsonl
do
    cmp "$out/$report" "$tools/$report"
done
```
