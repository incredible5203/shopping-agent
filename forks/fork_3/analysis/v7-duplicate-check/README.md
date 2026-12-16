# fork_3 v7 duplicate purchase verification

**December 16, 2026 · Failed.** Frozen [v7 B](../../agent_v7.py) can buy two different listings for
one requested item. The middle of the episode can diagnose the duplicate, but the final checkout
can still purchase it. Keep the upload on hold. The [frozen record](../../agent_v7.json) and agent
code are unchanged. This verification used no paid calls.

## Recorded outcomes

[Independent reconstruction](out/duplicate_audit.json) checked all 175 previously recorded B
episodes from `99f901c77`. Each staged file and the frozen file have SHA-256
`82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`. The audit checked
requests, store responses, edits, receipts, endings and final charges against the local replica.

| Test group | Orders / episodes | Units bought / requested | Orders with excess units |
|---|---:|---:|---:|
| A–D, one item | 112/120 | 112/120 | 0 |
| K2–K5, baskets | 33/33 | 102/102 | 0 |
| KL2, two goals | 13/13 | 32/32 | 0 |
| KL3, three goals | 9/9 | 33/32 | 1 |

All eight declines had empty carts. Of 155 goals in 55 basket orders, 154 received one listing
at the requested quantity. One received two listings for a one-unit request. Each recorded basket
has distinct catalog aisles for its goals, so the audit can match purchases by aisle. That assumption
does not extend to arbitrary requests for different products in the same category.

The 12 edits that repeated an earlier payload all changed the cart. Some restored removed items.
Counting repeated calls alone would miss the actual overpurchase. No recorded episode attempted
checkout twice. The sample uses a single seed and does not estimate a live failure rate.

## Reproduced sweater order

[Replay](out/trace_order.out) matched all 22 model requests and all 93 original store actions for
KL3 task `t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0`. The scorer expected three items, one of each.
The first model response listed the same sweater request twice and set the budget to null.

| Step | Evidence |
|---|---|
| 53–54 and 75–76 | The first sweater briefly reached two units, then returned to one. |
| 80 | The request repeated the same listing ID. This replica kept the last row, leaving quantity one. |
| 84 | A second ID, `p-63e6427d5c1c`, was added alongside `p-150ab7d1f288`. |
| 88 | [line_faults](../../agent_v7.py#L9169) reported two lines for item 1 and instructed the agent to keep one. |
| 92 | [buy_faults](../../agent_v7.py#L9076) returned an empty list. [count_fixes](../../agent_v7.py#L9212) requires a unique owner and just one matching line. The final check omitted the two-line warning. |
| 93 | [finish](../../agent_v7.py#L11909) sent the order through [act](../../agent_v7.py#L5567). The two sweaters cost $37.19 and $89.99, together $127.18. That exceeded the sweater limit of $109.75 by **$17.43**. |

v6 repeated the same purchase. Archived scope C followed the first 92 actions, reported the
duplicate twice at checkout and declined. Its [additional final check](../v7-build/make_v7.py#L318)
caught this case. C remains excluded by [S2 and S3](../../build-log-agent-v7.md#scope-c-decision).
The original B fixture score of 73/73 [excluded duplicate and extra lines](../v7-build/checks/b_fixtures_check.py#L29).

## Controlled tests

The [21 cases](out/checkout_cases.out) use a scripted store that tracks actual purchases separately
from the agent's cart. They include 20 terminal cases and one intermediate order check. Each was run
again with diagnostics enabled and the outcomes matched. Valid requests must be purchased exactly.
For a malformed cart, either a correct purchase or preventing the purchase satisfies the safety check.

| Behavior | v7 B | Archived C |
|---|---|---|
| Five ordinary controls, including two units requested, two different cups requested, repeated quantity setting and a second finish call | All exact | All exact |
| One line over quantity with known category, correction accepted or refused | Corrected or declined | Corrected or declined |
| Applied quantity change without receipt or view | Declined | Declined |
| Missing category fields or a fresh view with the same ID in two one-unit rows | Both overbought | Both overbought |
| Two listings for one goal, nine cases including a model-only attempt | Seven overpurchases. The model-only attempt deferred, and the over-budget case was corrected. | No overpurchase |
| Extra unrelated spoon, correction permitted or refused | Both bought the spoon | Corrected or declined |

B failed **11 of 21** checks, including nine excess-quantity purchases and two unrelated extras.
C failed two. In the repeated-row scenario the simulated store counts both rows. B's
[cart reader](../../agent_v7.py#L8625) uses one matching count per ID. This stress test models
a different store contract from the step 80 replacement write. The counts measure selected edge
cases, not independent samples of real traffic.

[Additional probes](out/additive.out) exercised additive edits and repeated checkout attempts.
A confirmed double addition with a known category was repaired. A refused repair or an unknown
write prevented checkout. Two requested units remained two. Missing categories again allowed
the overpurchase. A confirmed checkout followed by another finish call produced one accepted
order. A refused checkout followed by success also produced one. A simulated lost response
caused two identical requests at the same step. The first outcome is unknown, so exactly-once
processing depends on the store's treatment of retries.

## Reproduction

Run from `private/oro` with assertions enabled. The first two commands use only the repository
and its history. The last two also require the original local records under
`local-runs/anthony-2026-12-16/f3v7b/f3v7-j5`. No submission or live inference is involved.

```bash
V=forks/fork_3/analysis/v7-duplicate-check
python3 -I -B "$V/checkout_cases.py"
python3 -I -B "$V/additive.py"
python3 -I -B "$V/duplicate_audit.py"
python3 -I -B "$V/trace_order.py"
```

The first command reports the failures and exits 1 on this frozen build. The others exit 0 when
the observations reproduce, including the unsafe purchases. A traceback indicates an incomplete
check. For a future correction, preserve intentional multiple units and distinct same-category
requests. Verify the final purchase after every repair and fallback. An item-count comparison
alone misses the four-item plan that caused the sweater order.
