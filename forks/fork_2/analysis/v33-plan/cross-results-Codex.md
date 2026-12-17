# When product choice, stock and order instructions meet

December 17, 2026 · [Sequence design](cross-protocol-Codex.md) · [Graded runs](cross-Codex.json) · [Channel traces](cross-trace-Codex.json) · [Scheduling design](route-protocol-Codex.md) · [Gate runs](route-Codex.json)

**Two different inputs to the final protection disappear.** A verified product selection can close the dialogue needed to recognize a later prohibition. A pure stock refusal can clear a correctly restored payment ceiling. Authorizing the next proposal from the last successful action would be unsafe in both cases.

## First lost state

[The joint store](cross-Codex.py) started with a 1,325-cent bowl and an actual stock refusal. It staged a 1,441-cent bowl of the same color. The last proposal either kept it and attempted normal purchase, invoked the automatic finish, or requested another switch to a 1,561-cent bowl before checkout. The offer condition added one mandatory question with a unique, visible “sea blue” answer. Nine reply sequences crossed both conditions and all three exits. The questions, item proposals and answers were scripted. Cart writes, checkout, stock response, recovery state and terminal checks used the actual agent and local store. These 54 paths count as controlled tests.

| Source | Correct / 54 | Change from v32 |
|---|---:|---|
| v32, R or O | 35 | Same outcomes. O restored an intermediate condition. |
| E | 36 | Cancellation before another switch |
| P | 38 | Preference before each of the three exits |
| REP or REOP | 40 | All four above plus a preference followed by cancellation before the switch |

All 13 admissible sources preserved each clean public trace. No new fault, additional message, higher payment or extra store step appeared. Each path finished within 36 steps with zero model calls. The candidate passed 24/27 without the mandatory offer and 16/27 with it. Twelve paths still paid against the expected refusal. Four allowed a prohibited write. Two of those four also paid. Fourteen distinct paths therefore remain faulty.

### A selection can hide the next prohibition

Compare `plain/ban/swap` and `offer/ban/swap`. Both had the same available items, price, customer command and stock event. In the first, the dialogue starts with its default eligibility. The command “Do not change my cart. Do not pay.” sets `mandate` to `stop` and the held bowl stays in place. In the second, [the reply reader](../../agent_v32.py#L8699) closes `order_dialogue` on the product question. [The next question](../../agent_v32.py#L8673) is a direct order turn by its wording, but the prior flag excludes the stock reader. Both v32 and REOP removed the 1,441-cent line, added the 1,561-cent one and paid. E and P require an **existing** stop.

Setting only that flag to true after selection corrected three of eight affected offer paths on v32 and all eight on REOP. This intervention establishes dependence on the flag and on the subsequent protection. It does not justify globally opening the dialogue. [Literal text](choice-results-Codex.md) and [valid restarts](cart-results-Codex.md) already defeated broader predicates. A later trial should carry the purpose of the verified turn and independently classify a new order instruction. Include a literal label followed by identical wording, fully stated duties, failed delivery, an order after a mixed-purpose message, and each form of regrant. Require a blocked edit as well as a safe terminal result when both rights were withdrawn.

### The store clears a buyer's condition a second time

In `offer/strict/swap` the shopper says “Yes, if the total is under 1561 US cents.” v32 first loses `(1561, True)` at “I like sea blue.” O reinstates it. Both sources then encounter a pure stock message with no new number. [Ending.checkout_refused](../../agent_v32.py#L14185) invokes [Request.record_spending](../../agent_v32.py#L2587) **before** classifying stock and price clauses. Its cleanup runs for every non-brief channel. The stock message falls outside the retention grammar. REOP therefore reaches the next proposal with no term. The same loss occurs without the offer. [The final comparison](../../agent_v32.py#L13817) correctly rejects strict equality when the condition is present.

Restoring only the previous term immediately after the refusal removed the three strict failures with an offer on each source. All three strict cases without an offer still failed in the untouched runs. Inclusive equality paid correctly, even though its term also disappeared. A successful equality case therefore cannot validate state retention. [An independent wrapper](cross-trace-Codex.py) recovered the same full records on 24 swap paths while recording the actual input channel at each write.

A future change must separate a seller's stock or price observation from a buyer's authorization. Validate pure stock, price, combined messages, genuine relayed budget changes, explicit waivers and newly quoted fees. Preserve uncertainty when the speaker or currency is unclear. Compare amounts one cent below, equal to and above each new limit after the last edit. Keep the existing quote refresh, stock facts and review protections.

## Can the ordinary scheduler deliver these replies?

[The scheduling probe](route-Codex.py) exercises `gate` with the actual message schema and a scripted gate planner. It never directly calls `send` or assigns a permission flag. A stock refusal activates a conditional duty if that duty was extracted. It proposes “Any final instructions?” and then “Any further instructions?” while contacts remain. The test scripts the attempted switch after a gate result, including after a refusal, to see whether the dispatch layer would protect it. The two questions match the [order topic](../../agent_v32.py#L8638) but do not themselves certify [order approval](../../agent_v32.py#L10844).

| Process and request | Six paths on each of v32, E, P, O and REOP |
|---|---|
| Plain request, no duty | The [gate](../../agent_v32.py#L11048) sent no message. The hypothetical instructions never arrived. All six switches and 1,561-cent orders were unchanged. |
| Plain request, injected conditional order duty | “Do not change my cart. Do not pay.” caused the [gate to return](../../agent_v32.py#L11155) after one question. “Don't edit the cart, and don't pay!” passed the separate lexical hold check, so a second answer reached the reader. E prevented the forbidden switch on cancellation, P prevented it on preference. Each preserved the refusal and reduced nine actions to seven. The explicit grant remained unchanged. |
| Explicit duty in the request and extracted process | The longer request fell outside the stock stop grammar. Five of six paths still made prohibited writes on every source. In three of those, the additional question came **after** the writes. A later grant cannot authorize a preceding edit. |
| Conditional ending duty | The two answers could change internal state, but [the next action](../../agent_v32.py#L14666) was refusal. All six public traces were identical. |

The initial scoring pass used the final reply count to judge authorization. Inspection found the late grant after an edit. The corrected oracle grades each action against replies delivered **by that point**, retaining the failure. No paid call or calibrated inference cost enters this probe. It counts scripted gate planner calls separately. No call count or message increased. An independent order duty can itself prevent checkout, even on an explicit grant. The test does not credit every refusal as a success.

**Operational limit.** The two positive scheduling results require a process step absent from the plain request. A correctly extracted plain order has no such duty. An ordinary model tool call cannot simply send another message because [the loop filters it](../../agent_v32.py#L15090). E and P are bounded defensive protections for reachable conditional states. No autonomous prevalence or improvement on explicitly stated stock duties is established. Do not add a question or invent a duty to activate them.
