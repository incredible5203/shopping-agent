# fork_2 `agent_v7.py`: build log

Kept by Kevin's session under the [agent_v7 plan](update-plan-agent-v7-2026-12-11.md) (R1 and R2 from Wesley's v6
review). The working source `agent.py` starts from v6's bytes (`2b0bde15…`). v6 stays the race-51 candidate.

**Spend.** D-F2-1 ($7.50) had $0.3986 left, and the paid smoke (one replica run, about $0.43, and one basket run,
about $0.11) needed more. The user approved a raise at about 12:55 UTC ("The budget raise is approved. Run the paid
checks.", translated). It is recorded as +$0.50 to $8.00, the step of the earlier raises, leaving $0.8986 at the start.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|


## Build (December 11, 12:30-12:50 UTC)

| Plan rule | State | Where |
|---|---|---|
| R1: a hold or refusal at approval is remembered for its basket (cart contents and requirements in force) | Built: `refused_baskets`, keyed by `basket_sig()`; recorded by `code_gate` and by the gate's model path on a hold; cleared when a later ask at the order stage passes | `gate`, `code_gate`, `basket_sig`, `refusal_stands` |
| R1: while it stands and no ask can be made, the gate says "no" with the reason | Built (`refusal_stands` trace) | `gate` |
| R1: `finish` buys only on "go"; with too few steps to ask, not a basket whose refusal stands | Built; the path then goes on to the proven-basket order (which asks again if it can) or ends without a purchase | `finish` |
| R1: the loop's checkout with too few steps to ask is held when the refusal stands | Built (no step used) | `call_reply` |
| R2: the late review names only fits that strictly prove every requirement of their item | Built (`fit_proven`, `late_unproven` trace) | `late_review` |
| R2: the review purchase buys only lines that strictly prove every requirement of their item, except the listing the shopper confirmed | Built (`review_unproven` trace), checked after the lines' records are filled and before the check model | `complete_cart` |

## Checks on the working source
