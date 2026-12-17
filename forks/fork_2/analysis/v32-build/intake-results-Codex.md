# Independent v32 payment intake results

December 17, 2026 · [Protocol and pins](intake-protocol-Codex.md) · [Runner](intake-Codex.py) · [Records](intake-Codex.json)

**The installed distribution passed 196 of 196 controlled paths.** Each of 49 scripts ran through direct checkout and normal finish with zero and seven spare steps. The Git v31 control passed 108. All 100 authorized orders and eight correct declines retained identical store traces, contacts, receipts, amounts and step counts. The 88 corrections covered 22 scripts. The new reader prevented 28 payments after refusals and 60 outside conditional limits. All 196 trials retained the replacement writes. No model calls, spend, crashes or unfinished runs occurred. Both step allowances produced matching records on each route.

The provisional fan cost 1,173 cents including a 23-cent fee. The replacement cost 1,506 including that fee. A strict limit of 1,506 rejected the replacement at checkout while the inclusive equivalent allowed it. When a previous question reserved the next reply for an exhibit label, the same refusal and strict limit left payment open. After a color preference the refusal set a hold and the condition set a strict term. A failed release left the hold in force. A successful release allowed checkout.

| Disposable change from installed bytes | Effect across 196 paths |
|---|---|
| Ignore the preceding question | Eight valid label orders lost |
| Treat strict limits as inclusive | 28 unauthorized orders at equality |
| Turn the payment hold into a full stop | 36 authorized cart replacements blocked |

Reproduce from `private/oro` with assertions enabled.

```sh
set -o pipefail
U=forks/fork_2/analysis/v32-build
python3 -IB "$U/intake-Codex.py" | cmp - "$U/intake-Codex.json"
```

Each result key ends with the route and spare step count. The record stores the mandate, amount term, supplemental context flag and delivery failure flag after each answer. The Git control has no supplemental context flag. The panel scripts the brief, contact wording and product switch. It leaves the [plan's unresolved payment cases](../../update-plan-agent-v32-Codex-2026-12-17.md) open and provides no paid performance estimate.
