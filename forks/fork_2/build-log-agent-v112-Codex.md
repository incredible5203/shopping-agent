# fork_2 v112 build review

22 December 2026 in Berlin · [Accepted scope](update-plan-agent-v112-Codex-2026-12-22.md) · [Verification](analysis/v112-build/validation-Codex.json) · [Reproduction and dependency index](analysis/v112-build/README.md)

## Delivered behavior

The source and local distribution match the pinned candidate `f7d0fe75a941c4c773f3e1e5e16bfb79b1d5839c077f362bd7db6e3d60921265`. The strict byte limit leaves 332 usable bytes. Reversing the prefix substitutions reconstructs the original syntax. The remaining differences belong to three methods. No new tool, message, model or permission was added.

| Stage | Bytes | Data path and preservation check |
|---|---:|---|
| v111 | 899,972 | The source, distribution and numbered control matched on entry. |
| Text factoring | 899,314 | `UNSENT` and `DEFER` share 25 and 18 identical literal prefixes. Argument order and suffix interpolation survive the inverse check. These module strings have no per-visit state. |
| Compare then recover | 899,543 | [need_stated](agent_v112.py#L11402) takes one exact key and two bounded decimals. Its local `v` maps captures `i,f,k` to dimension and exact magnitude. `p,q` must agree before the comparison of observed `y` and requested `x`. A rate ending in `/s` cannot satisfy that bound. [read_items](agent_v112.py#L2797) appends only a full matched requirement to the single named owner `m` when the brief omitted it. The exclusion list, wishes, lookups, twin merge, counts and monetary logic are unchanged. |
| Refresh derived evidence | 899,667 | [absorb.walk](agent_v112.py#L3369) compares the previous detail and merged row via `_facts` under the same `ident` before replacing the snapshot. One difference resets both caches to `(-1,None)`. [record_words and unit_sizes](agent_v112.py#L9212) compare nonnegative detail counts before consuming the payload. Additions still invalidate by count. A stale input row or shared nested object mutated before observation remains a separate risk. |

## Results on the shipped bytes

Each freshly generated entry, evidence, graph and binding report matched the approved record. Historical comparison preserved individual observations and orderings, including prior failures. [Current checks](analysis/v112-build/history-Codex.json) passed against 170 structural peers and 188 team comparisons. Independent and transport checks agreed. Current cases passed 49/49 with 67 duty, 56 hold, 21 page and nine resource checks. The legacy groups still passed only 3/4, 1/4, 5/7, 15/25 and 38/42. The last returned exit code 1.

* Final decisions on the [three entry panels](analysis/v112-plan/coverage-Codex.tsv) went from 96, 20 and 72 to 96/96, 28/28 and 128/128. Inappropriate cart edits persisted in 48, 14 and 64 visits. The adverse set used 130 actions and 294 simulated requests, up from 128 and 280. Primary and fresh totals stayed at 424/936 and 552/1,248. Five adverse and 28 fresh visits used more requests.
* [Property checks](analysis/v112-plan/evidence-Codex.json) rose from 2,064 to 2,352/2,352 with 760/760 seller-card comparisons preserved. Warm and fresh reads agreed in 162/162 cases, up from 117. The selected path rebuilt 42 times. At 256 rows the [cost check](analysis/v112-build/cost-Codex.json) counted 120 projections for stable repeats, 2,680 for five changes and 30,840 for constant change. High churn still costs more than unconditional rebuilding.
* The 39,554 store histories, 10,704 chronology cases and 568 protections, three orderings of 8,597 conversations and seller panels kept their recorded outcomes. Revision, approval and compound panels retained 2,976/3,080, 292/376 and 118/152. They still include 40 and 11 unauthorized payments in the first and third panels. Quantity equivalence retained 4,328/4,576.

This is an offline evaluation freeze. Ambiguous values, ownership, vetoes and purchase authority remain open. No external evaluation, paid inference or submission occurred.
