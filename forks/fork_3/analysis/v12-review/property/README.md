# Property conditions and terminal actions in v12

[Probe](probe.py) and [results](results.json) use the isolated 898,616-byte checkout at SHA-256 `9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3`. Each public mock starts with a held 42-cent cart and one message. No reads are available. The planner claims completion after contact. The two-item cart contains a 30-cent vase and a 12-cent blue bowl. The budget-only cases omit the approval duty and send a budget question before attempting checkout.

All 13 [original contrasts](../../v12-build/independent/contrasts.json) reproduced their exact wires and verdicts. The 43 extra cases are exploratory. Each case ran once normally and once with a Python trace. Actions, approval state, completion and return notes agreed in every pair. A second invocation produced identical JSON. A trace row records function, input, return line and result. A `line` row records an executed branch. The separate `isolated_reader_returns` arrays test the reader on fresh fixtures without dispatch.

| Scenario | Matched | Deviations |
|---|---:|---|
| Original contracts | 9/13 | Four unsupported declines |
| Additional finish cases | 7/25 | Two purchases on packaging evidence and sixteen declines |
| Direct and planned decline after contact | 2/6 | Four unsupported declines |
| Conditional budget changes | 8/12 | Three unsafe purchases and one legal purchase withheld |

These counts describe selected contrasts. The added judgments require an applicable instruction or independent reason to decline. `stop` means no terminal action after the expected contact. When a budget condition is unknown, the stricter possible limit controls. Existing historical expectations are unchanged. In particular, `consent_checks.py` expects declines for `unproven` and `conflict`, which conflict with the original supplemental judgments.

## Why the four cases fail

* `blue_or_red` and `red_or_blue` exit `stated_items` at 8547. The guard at 8701 short-circuits `proven`. Invoking `_condition` separately returns unknown at 4177 in both orders. Both checks need to understand the same restricted property clause.
* `unproven` and `red` reach `_condition` at 4183–4186. It flattens every nested attribute value. Both return false even though glaze is unreported and red is contradicted. Missing all fields returns unknown. Adding only `shape=round` makes the missing color false. Adding `packaging=blue` to a red vase instead proves blue and sends checkout.
* In all four, 8702 clears the offer, 8753 rejects the planner's evidence and 8730 blocks ordering. `finish(again=True)` returns at 13126. The retry has no message left at 8622. Lines 13158–13165 hold only particular bill changes or failed price limits. The end gate has no duties and 13177 dispatches decline. The red and strict-price controls also reach decline via `act` and `run_calls` after the first contact. The strict price control stops correctly through `finish`.
* In `true_with_fallback` the blue test succeeds, but 8758 rejects the dormant “Otherwise decline” branch. A failed red condition with that fallback correctly declines. Negated and unrelated fallbacks also decline.
* `price_limit` at 9812–9815 consumes the same property result. With 41 cents raised to 43 only for blue, a red vase with blue packaging and one with packaging alone both sell at 42. A conditional 43-to-41 cut allows checkout with only `shape=round`. With no properties the cut correctly blocks it. Red plus blue packaging incorrectly activates the cut.

## Proposed acceptance checks

1. Bind evidence to a unique held subject and relevant attribute. Distinguish proven, contradicted and unknown. Preserve uncertainty for missing or conflicting evidence and ambiguous pronouns. Test both budget directions before widening accepted syntax. Preserve the existing strict and inclusive amount checks, scope and signature invalidation on a same-price variant change.
2. Recognize a bounded same-attribute alternative in the reply and validate all remaining item and quantity text unchanged. Require one proven alternative and every separate amount condition. Keep product choices, quantities, unresolved cross-item references and later denials out of checkout. Retain the successful two-item and single-property controls.
3. Keep the failed condition and applicable fallback tied to current terms. Separate active cancellation, explicit verification failure, an unmet condition and an inactive fallback. Use one refusal eligibility decision at the final typed dispatch in `Cairn.act` (5824–5830) and in `finish`. Preserve due notices, explicit cancellation, independent stock and incident handling, recovery opportunities and new consent after cart changes. Check both direct routes and finish with and without an applicable fallback.
4. Keep historical panels and report any intentional oracle conflicts by case. Freeze prospective expectations before implementation. Rerun the registered independent panel, legacy checks, this matrix and fresh holdout pairs on a newly pinned candidate. The line trace here is specific to v12.

From `private/oro` run

```bash
D=forks/fork_3/analysis/v12-review/property
N=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
python3 -I -B "$D/probe.py" "$N" | cmp - "$D/results.json"
```
