# Execution paths through the installed entry point

December 18, 2026 in Berlin · [Protocol](entry-protocol-Codex.md) · [Local transport](entry-Codex.py) · [Receipts and stack traces](entry-Codex.json) · [Basket comparison](basket-Codex.json)

**All four changes ran from `agent_main`.** The entry tests scripted the inference responses and the store transport. They did not call an internal gate, inject a mandate, set dialogue state, force an edit or override the final action. They do prescribe proposed tool calls, questions and the interpreted brief. The injected conditional duty is intentionally stronger than the plain request. A working branch under these conditions does not measure live frequency.

The fresh catalogue has three bowls at 1,247, 1,322 and 1,398 simulated US cents. The stock routes remove the actual line attempted at the first checkout. In an initial transport check a fixed first listing could differ from the attempted line after optional intake. The final store ties the event to the line presented, retaining the early-instruction failure. The grade counts writes and purchase attempts against permissions delivered before each action. All nine scripts ran on frozen v32, R, RE, REO and the installed REOP file. For the last file an additional run with tracing enabled had identical public results.

| Script | v32 actions / calls | v33 actions / calls | Observed outcome |
|---|---:|---:|---|
| No discretionary messages | 9 / 14 | 9 / 14 | Both bought the healthy 1,322-cent replacement. |
| No order duty, two messages available | 12 / 20 | 12 / 20 | An ordinary product question received an explicit prohibition before any stock event. Both agents still wrote, attempted to buy and ultimately paid 1,398. |
| Mandatory choice with 1,200-cent ceiling | 10 / 13 | 10 / 14 | Only O changed this path. After “I prefer soft coral.” v33 refused the 1,247-cent payment, keeping the correct selected line. |
| Injected duty, then cancellation | 20 / 30 | 18 / 28 | E prevented both writes. Both agents ultimately refused. |
| Injected duty, then preference | 20 / 32 | 18 / 30 | P prevented both writes. Both agents ultimately refused. |
| Injected duty, then full grant | 20 / 32 | 20 / 32 | The switch was allowed. Neither agent completed the purchase. |
| Injected duty, immediate gate hold | 17 / 27 | 17 / 27 | Only the first answer arrived. No later edit occurred. |
| Duty written into request, then preference | 20 / 32 | 20 / 32 | Both agents wrote twice after prohibition. |
| Duty written into request, late grant | 20 / 31 | 20 / 31 | Both wrote twice before the second answer arrived. The later grant cannot authorize those earlier writes. |

Calls are scripted model responses at $0.0004 each. No live provider was used. The order entry and offer stores elsewhere in this directory use their own fixed rates. The table measures actual calls at this entry, including processing after a blocked purchase. R changed none of the nine observations. Only the indicated single path changed at each later stage. The correction on the choice path required one more simulated call. The other two repairs each used two fewer actions and two fewer calls.

## What reached the code

The [trace records](entry-Codex.json) contain complete call stacks and the post-answer flags. Each trace starts at the installed `agent_main`.

- [R](../../agent.py#L8638) calculated the normalized string on delivered replies. Its source saving comes from sharing four syntactic sites. Some old branches could bypass all four, so there is no general claim of faster execution.
- [E](../../agent.py#L8691) ran after the agent entered the order gate, sent the two scripted questions and recognized the second answer as cancellation. Both observed post-answer mandates were `stop`. The held 1,322-cent bowl remained in the cart.
- [O](../../agent.py#L8014) ran during an attempted cart fill when the loop considered a decline. The cart dispatcher called the individual offer reader. The prior 1,200-cent condition was retained before checkout, without changing the offered colors.
- [P](../../agent.py#L8661) retained the stop on a supported single-word preference. Its line executed on the second answer after an actual stock event. In the matched full grant the stop cleared and the replacement switch still ran.

The earlier [gate-only study](../v33-plan/cross-results-Codex.md) had no contact on the plain request with no duty. The full loop can still ask a product question before checkout when discretionary messages are available. This exposes a distinct source of unprotected instructions. The failed ordinary-intake and stated-duty cases remain visible in the absolute safety check. The observations support the tested development scope only.

## Unchanged basket behavior

The [installed basket test](basket-Codex.py) directly loaded the distribution into the original responsive stores. All individual rows matched v32. The 44 choice and approval paths stayed correct. Optional interview retained 16/24 and the three-product shop retained 28/38. On the latter, both versions used 50 messages, 198 shop actions and 48 simulated model calls. Neither the rejected change in question order nor any relaxed property mapping entered this build.
