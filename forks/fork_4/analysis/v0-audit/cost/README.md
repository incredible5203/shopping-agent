# P0 · Hero v1 inference spending

**The episode ceiling is absent at dispatch.** The main loop looks at accumulated spending before an iteration. The approval path can still send model requests after that loop stops. Missing usage can also leave the balance unchanged. All amounts below describe an in-memory simulation in USD.

## Evidence and limits

The [repository rule](../../../../../AGENTS.md#L1611) gives a rounded per-episode target of $0.0489 and requires a pre-call allowance and actual-cost reconciliation. Its inputs yield $5 / 90 − $0.0067 = $0.04885555… for a race. Rounding up to $0.0489 would exceed the stated $5 scenario by $0.004 over 90 episodes if every episode used that amount. This audit uses the stated, more permissive threshold when counting calls that start at or beyond it. The failure reproduces on both sides of the unrounded boundary.

[Feedback field inventory](public.json) covers all 720 released race 52–55 Hero records, their problem index rows and shop events. None exposed inference usage, billable tokens or model cost. The checks and reward summaries were empty. The only two values of `paid_reward` were 0 (526) and 1 (194), matching fail and pass counts. There were 719 normal endings and one `agent_stopped`. The cause of that stop and the actual incidence and size of overspend remain unknown. Synthetic rates below cannot be extrapolated to race frequency.

## Full entry point, starting at zero

[measure.py](measure.py) passes a one-item request through `agent_main`, including the real request parser, parallel startup, loop, end and gate. The fake model handles tool selection, adds the mug, then idles. The shop requires explicit approval. The proxy supplies the same numeric usage for every inference in each row, or token counts without cost in the final row. Demand, prices and model fees are scripted. No counter is initialized above zero in these episodes.

| Usage per call | Shopper | Step limit | Proxy model requests | Started at or above $0.0489 | Final recorded cost |
| --- | --- | ---: | ---: | ---: | ---: |
| $0.00050 | Yes | 3 | 8 | 0 | $0.00400 |
| $0.00815 | Yes | 3 | 8 | 2 | $0.06520 |
| $0.00900 | Yes | 3 | 8 | 2 | $0.07200 |
| $0.01200 | Yes | 3 | 8 | 3 | $0.09600 |
| $0.01500 | Yes | 3 | 7 | 3 | $0.10500 |
| $0.00900 | No | 10 | 10 | 4 | $0.09000 |
| Tokens only | Yes | 3 | 8 | Unknown | $0.00000 |

Of 49 requests in the six known-cost stress cases, 14 started after recorded cost had reached or exceeded $0.0489. This count excludes a call that merely crosses the threshold. Only the two startup requests can overlap in these fixtures. Neither can reach the limit. The remaining requests are sequential, and both startup results have been accounted for by then. Six calls at $0.00815 reach $0.04890. The two approval calls take the counter to $0.06520. In the refusal case, two more loop calls started after the first eight had reached $0.072. All seven episodes sent checkout, including the refusal.

The agent's internal call count was one lower than proxy model requests in all seven cases. [start_forbid](../../../agent_v0.py#L2107) sends a startup request outside `think`. Its numeric cost is accounted for later. The count gap alone does not establish a missing charge.

## Paired boundary tests

Each route was invoked at the same 20 balances, including one microdollar below and above the rounded fork ceiling, the source soft and hard limits and the recovery boundary. These 60 component cases use a fixed $0.0005 per successful call. The [raw observations](observed.json) store the balance immediately before each dispatch in millionths of a dollar. For the 14 starting balances at or above $0.0489 the results were as follows.

| Route | Cases admitting calls | Requests sent | Explanation |
| --- | ---: | ---: | --- |
| One ordinary `turns` iteration | 9/14 | 9 | Compares current cost with $0.072. |
| One recovery `turns` iteration | 12/14 | 12 | Uses $0.072 + $0.010. |
| `finish` with required approval | 14/14 | 28 | Always asks and reads the reply, even above $0.082 in this fixture. |

At $0.048400, one $0.000500 call fits exactly. At $0.048401, one call exceeds the rounded target by $0.000001. The ordinary loop issued both. At exactly $0.072 it stopped, while the gate still sent two calls. Lowering the loop threshold alone cannot fix this.

## Causal checks

1. [Limits](../../../agent_v0.py#L1346) set $0.055 soft and $0.072 hard. [judges](../../../agent_v0.py#L1782) applies a model preference and limited heavy-call estimate. The [ordinary loop](../../../agent_v0.py#L11667) and [recovery path](../../../agent_v0.py#L11682) pass different limits to [turns](../../../agent_v0.py#L11714). Its guard ignores the cost of the next request.
2. [think and call_model](../../../agent_v0.py#L1792) enforce call-count and time checks. The corresponding exhausted controls both sent zero requests. No check compares actual plus expected spend to a uniform ceiling at either send site. The [gate](../../../agent_v0.py#L16190) supplies explicit models and bypasses `judges`. Its two requests account for the $0.04890 → $0.04990 seeded reproduction. A cached prompt needed no additional call.
3. [Accounting](../../../agent_v0.py#L1824) accumulates a numeric `usage.cost` on a response with choices. A $0.000500 charge was counted once. A missing usage object, token counts only, null or string cost produced no increment. A malformed completion charged at $0.0005 caused the [fallback](../../../agent_v0.py#L1869) to issue another request at $0.04930 after starting at $0.04880. It ended at $0.04980.
4. [Retry logic](../../../agent_v0.py#L1801) increments the counter once before the retry loop. With a fresh wait allowance, each persistent HTTP 402 type tested (insufficient credits, affordability down to 250 tokens, in-flight reservation) sent four requests of 6,000 maximum tokens and set `no_credit`. The scheduled waits summed to 34 seconds before random jitter. Repeated 429 and 500 errors also sent four requests, leaving the flag clear. A 403 key-limit response left the flag clear and allowed a second model on the default loop route. A direct `think` call with `no_credit` already set also issued a request. Failed fake calls carry no reported costs, so the retry counts establish extra attempts only.

A later version should guard both dispatch sites, account for outstanding requests during startup, reserve enough for required approval, cover retries and fallbacks, and reconcile actual usage or a conservative allowance. If required approval cannot be established within the allowance, spending exhaustion must not imply consent. Preserve the low-cost positive control and prompt reuse. A change to v0 was outside this audit.

## Reproduction

Run from `private/oro`. Python assertions must be enabled.

```sh
d=forks/fork_4/analysis/v0-audit/cost
python3 -IB "$d/measure.py" | diff -u "$d/observed.json" -
python3 -IB "$d/measure.py" --wall | python3 -IB -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))["entry"]' "$d/observed.json"
python3 -IB "$d/public.py" | diff -u "$d/public.json" -
```

The [pinned harness](../../v0/probes/check.py) verifies the copy and installs an in-memory transport before loading it. The full matrix uses a virtual clock and midpoint jitter in the isolated module. The second command replays all seven entry episodes with the original clock and thread pacing. Its output matched the virtual run. The third command needs the four local public race archives defined in [races.py](../../v0/races.py). No credentials, original winner execution, external models, live purchases or paid runs are involved.
