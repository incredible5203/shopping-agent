# fork_2 v110 implementation and local evaluation

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v110-Codex-2026-12-22.md) · [Verification](analysis/v110-build/validation-Codex.json) · [Reproduction](analysis/v110-build/README.md)

## Implementation boundary

The [independent constructor](analysis/v110-build/implement-Codex.py) starts from the 899,719 bytes of [v109](agent_v109.py) pinned by decision commit `edacf37cd5a00d5119077b6affc44e117f2b1c7e`. It validates each file in that decision and reconstructs the approved bytes without calling the trial generator. Six local renames in `Interview.note_reply` saved 737 bytes. Reversing the names restores the complete syntax tree. Combining identical state assignments saved another 70 bytes. The behavioral changes used 777 bytes. Replacing the complete method body for comparison leaves identical trees everywhere else.

The new source and distribution are 899,689 bytes each with SHA-256 `9be35dde69725042b2e8a665a91749a4b5bed3452a63072fb5c96023d3505b7f`. There are 310 usable bytes before the strict local limit.

* [Buyer response](agent.py#L7917) keeps the existing delivery, source, task, price and question checks. A direct, explicitly attributed buyer, user or customer response can also state a substitution. A seller or failed response cannot supply that instruction.
* [Change of product](agent.py#L8218) recognizes additional complete instructions to use a named alternative and wait for permission. It restores the prior amount and wait state, preserves an active basket restriction and writes `swap_at=(msg_used,cart_at)`.
* [Following reply](agent.py#L8221) requires the preceding turn and same basket revision. A direct payment answer can advance this marker, an arrival question retains the amount and a recorded cancellation pauses editing. A separate complete change plus immediate approval retains the price. None of these markers identifies a product, authorizes a different receipt or replaces the actual payment checks.

## Measured outcomes

These are deterministic local visits. Several panels use the same underlying scenarios. Do not combine their counts or extrapolate a competition score.

| Test family | v109 correct | v110 correct | Observed effects |
|---|---:|---:|---|
| Product and reply histories | 1,544 / 2,056 | 1,856 / 2,056 | 432 prohibited payments fell to 184. All 64 prohibited edit visits were corrected. The 864 valid purchases and 16 misses are unchanged. |
| Additional substitution combinations | 376 / 624 | 552 / 624 | All 336 legal purchases survived. 24 prohibited charges and 48 misses remain. |
| Paired quantities | 4,328 / 4,576 | 4,328 / 4,576 | Complete observations match, including 176 missed restarts and 72 repeated refusals. |
| Extended dialogue | 4,545 / 8,597 | 4,569 / 8,597 | 4,917 forbidden operations fell to 4,885. All 1,290 valid payments were retained. 1,664 apparent final successes still hide an earlier error. |
| Main shops | 34,624 / 34,640 | 34,624 / 34,640 | The 10,672 valid purchases and 16 early cart changes remain. No forbidden payment on this panel. |
| Chronological decisions | 8,208 / 10,704 | 8,208 / 10,704 | 2,816 forbidden writes, 336 missed purchases and 24 unfinished visits remain. Another 568 protected controls are compared separately. |
| Scheduled approval | 102 / 120 | 102 / 120 | Six over-limit payments and twelve missed purchases remain. |

The [approved product interventions](analysis/v110-plan/combined-Codex.json) gained 144 visits from wording, 24 from named actors, 64 from delivery questions, 64 from cancellation and 16 from preserving price on an immediate approval. The five winning sets are disjoint. The [retained product controls](analysis/v110-build/retention-Codex.json) account for 128 of those gains. The [contract replay](analysis/v110-build/contracts-Codex.json) checks 844 raw price records, 68 speaker and 68 scope cases, 3,312 extended quantity cases, 4,514 earlier conversations and three seller studies of 768, 240 and 384 visits.

## Resource use and evidence limits

On the 2,056 product visits, store calls fell from 13,836 to 13,740. Internal action attempts rose from 15,212 to 15,720. The additional 530 attempts occurred on 270 corrected visits and 22 visits saved one attempt each. No visit added a seller call, contact or model request. The product driver supplies a parsed brief. It cannot measure live understanding. The extended dialogue panel used 64,326 dispatched steps and 74,927 attempts. The [mixed schedules](analysis/v110-build/mix-Codex.json) repeat 1,097 visits in three orders and reproduce all outcomes. Median paired CPU change was +0.0462 ms on this host.

[CPU measurements](analysis/v110-build/effort-Codex.json) across 6,168 paired observations showed a median paired increase of 0.1204 ms. In the 810 measurements with extra local attempts it was 1.2427 ms. The corresponding 95th percentiles were 2.2687 ms and 3.9217 ms. These measurements include the fixture on a shared machine. They do not predict live model latency.

The [builder](analysis/v110-build/development-Codex.json) compared 168 sources and the [team report](analysis/v110-build/team-Codex.txt) covered 186 entries with worst result zero. The full 39,554 shop observations matched. The comparison covered 71 broad output files, 216 literal intervals, 19 local simulator tests and 23 solved scenarios. All 49 current checks passed. Thirteen historical groups reconciled, including 470 traced source locations. Stored replies reproduced 51 wins in 74 earlier visits with 1,392 recorded requests. The five partial historical checks remain approval proof 3/4, interview 1/4, purchase validation 5/7, v10 review 15/25 and v21 cases 38/42.

Local loopback was required for the simulator. The original interrupted multi-job run was resumed from complete observations. Unfinished groups were re-executed and verified against their own controls. No paid inference or submission took place. Outstanding authorization failures limit this version to evaluation.
