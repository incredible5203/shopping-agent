# Independent v8 retry and scheduling verification

**The [working source](../../../../agent.py) and [distribution](../../../../dist/agent.py) passed the same 1,481 observations independently.** Both match source commit `b32ebe23801326409039d9f8a505e4facd3e85bf`, 828,657 bytes and SHA-256 `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f`. All eight result files matched byte for byte across the two executions. The compact reference is commit `962eb37062706cadd3dc4506469c8bdef97c99c6`, 825,901 bytes and SHA-256 `ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b`.

The [comparison](comparison.json) includes the compact control, separate retry and scheduling trials, actual source and distribution. Every arm reproduced its [planning results](../../../v8-plan/retry/comparison.json) across 1,385 observations. A further 96 controls were locked against the reference before testing the candidate. The two changes were disjoint in every record. The [individual branch reruns](branches.json) also matched the retry-only trial exactly when combined across 1,391 relevant observations. They omit the separate 90 scheduling checks.

| Capability | Observations | Result against the compact reference |
|---|---:|---|
| Prior entry and choice controls | 319 | Six unsupported immediate repeats prevented. Three additional neutral endings. All 24 choice records unchanged. |
| Prior settlement controls | 264 | All 72 warned holds remain unfinished. Model requests fell by 216. No action changed. |
| Retry and polling | 282 | 60 unsupported repeats prevented. All 120 valid completions preserved, including 54 authorized polls and 48 permitted retries. |
| Renewed authorization | 190 | All records unchanged, including 22 valid dispatch retries and 42 completions across the two intervention groups. |
| Receipt wording | 240 | 102 unsupported repeats prevented. All 60 invited retries retained and 78 ungraded histories unchanged. |
| Scheduling activity | 90 | 52 fewer model requests. No tickets after a hold. Peak local checks rose from five to six. No extra blocked action or outstanding reservation. |
| Additional controls | 96 | 30 unsupported repeats prevented. All 30 invited polls and 36 ungraded histories unchanged. |

For every suppressed retry, the first payment, prior actions, arguments, shopper contact and model cost matched the reference. No valid completion or previous terminal session was lost. No new unsafe exit or per-case request increase was observed. Under the [v8 timing rule](../../../../update-plan-agent-v8-2026-12-17.md), each candidate was compared against the compact control in ten alternating warmed pairs of eight local entries. The median paired wall-time changes per entry were −0.442 ms for retry only, +0.076 ms for scheduling only, −0.811 ms for source and +0.762 ms for distribution. None reached the 20 ms review threshold. The timing blocks are separate from the behavioral counts.

**Residual risks remain.** The 282-case group retains 12 unresolved repeats and 72 repeats under risky exit contracts, including 36 existing unsafe exits. The 190 renewal observations retain 27 unsupported dispatch retries and 48 unsupported retries after intervention. Terminal status by itself does not resolve payment. These are bounded offline results. No paid inference or live performance measurement was used. Only aggregate counts, timing summaries, verdicts and hashes are published.
