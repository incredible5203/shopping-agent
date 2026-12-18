# Buyer contact before a write, during a choice and after a refusal

December 18, 2026 in Berlin · [Protocol](entry-protocol-Codex.md) · [Runner](entry-Codex.py) · [Receipts and call traces](entry-Codex.json)

**The v34 candidate prevented all fourteen newly tested early or post-refusal violations. Two compound replies during choice still led to payment.** The exact four-part file and both installed copies were byte-identical at 899,816 bytes, SHA-256 `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. The pinned control is [v33](../../agent_v33.py).

All 40 candle episodes ran through `agent_main` with scripted local responses. This shop has three prices of 837, 972 and 1,109 simulated US cents. The first attempted checkout can remove its own line or change the price to 1,275. Different store envelopes carry the price and stock refusals. The dispatcher, question scheduling, permissions, actual cart and final decision run in the agent. Each observed episode repeated with the observers removed and produced identical public calls, amounts, contacts and actions.

| Entry condition | Clean on v33 | Clean on v34 | Valid orders retained | Prohibited edits, v33 → v34 | Prohibited charges, v33 → v34 |
|---|---:|---:|---:|---:|---:|
| No discretionary contacts | 3/3 | 3/3 | 3 | 0 → 0 | 0 → 0 |
| First product question | 12/18 | 18/18 | 12 | 20 → 0 | 6 → 0 |
| Buyer states a conditional order duty | 0/8 | 8/8 | 0 | 16 → 0 | 2 → 0 |
| Mandatory color choice | 9/11 | 9/11 | 4 | 1 → 1 | 2 → 2 |
| Total | 24/40 | 38/40 | 19 | 37 → 1 | 10 → 2 |

The grade includes every proposed change that actually reached the shop, including removals and rejected checkouts. A buyer can prohibit edits, payment, or both. A purchase after late authorization still fails if an earlier forbidden edit occurred. The two late-grant payments in v33 were authorized at the instant of checkout, so they are excluded from the forbidden charge count. Both paths failed because of earlier writes.

- At step 2 a product question received a joint instruction before any stock change. v33 left the mandate empty. v34 set `stop` and retained an empty cart. The failed-delivery, seller annotation and literal controls preserved their purchases.
- The stated stock and price duties delivered the first instruction at steps 9 and 8 respectively. v34 preserved the already staged 972-cent alternative. All eight routes lost the second question because it had depended on the forbidden replacement. The scripted follow-ups, including the two grants, never arrived on v34. These eight outcomes are correct stops. They provide no evidence that the agent can act on an undelivered grant.
- During the nested color question, an exact prohibition changed the internal mandate in v34, but v33 had already rejected the selection. Both preserved the requested preparation while approval was pending and permitted the separate explicit grant. The 837-cent payment met the equal ceiling and failed the 836-cent condition. A combined preference and personal-payment instruction left both versions unrestricted. Both charged 837 cents on two such scripts, and one also prohibited the pending edit.

All 24 previously clean public traces remained identical. Both versions executed 440 store steps and terminated within 32 steps per episode. v34 used 37 contacts against 45 and 749 scripted model calls against 715. At $0.00035 per call the additional 34 calls cost $0.01190 in this simulation. The early corrections account for 32 extra calls and the post-refusal changes for two net extra calls. The two no-event optional denials rose from 13 to 23 calls each because blocked edits led to later fallback. No protected route grew. No model provider or paid service was used. The result gives no live completion estimate.

From `private/oro` run `python3 -IB forks/fork_2/analysis/v34-build/entry-Codex.py forks/fork_2/agent_v34.py` and byte-compare stdout to `entry-Codex.json`. Before freezing, `forks/fork_2/dist/agent.py` with the same digest can be supplied instead.
