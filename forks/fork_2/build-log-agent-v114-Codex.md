# Train v114 build review

22 December 2026 in Berlin · [Approved plan](update-plan-agent-v114-Codex-2026-12-22.md) · [Measured results](analysis/v114-build/history-Codex.json) · [Dependency inventory](analysis/v114-build/README.md) · [Validation](analysis/v114-build/validation-Codex.json)

The numbered v113 control was rebuilt through five reversible stages. The installed source and distribution have 899,843 bytes, SHA-256 `218068d8124f95fe1c5d79a0b8bc5c8982dd50353f118f532d207af77f9c49d8` and 156 bytes of usable room. The builder checked 172 peers. All 190 team comparisons reported worst overlap zero. This is a local evaluation candidate. No paid inference or submission occurred.

| Stage | Bytes | Change and rollback |
|---|---:|---|
| Shared strings | 899,547 | Preserve the six fixed messages and four search-page prefixes. The inverse tree is identical. |
| Paired assignments and live checks | 899,276 | [Interview.note_reply](agent_v114.py#L7923) observes the previous turn on every use. The helper for paired writes preserves both term and turn. Undoing it recovers the original tree. |
| Waiver and subsequent grant | 899,547 | [Two message markers](agent_v114.py#L8230) bind a waiver and an actual grant to adjacent turns and one edit revision. A new replacement with a wait installs a hold. Revert both markers and the condition as a unit. |
| Reported speech | 899,687 | [A full-message quotation](agent_v114.py#L8242) during an adjacent held replacement preserves the previous limit and advances the hold. Roll back this branch separately. |
| Literal replies | 899,843 | [Declaration](agent_v114.py#L8232) and [consumption](agent_v114.py#L7964) distinguish a one-to-three-message print request from live instructions. Revert the grant marker with both operations. |

After reverting just the `note_reply` body, each behavioral stage matches the full factored syntax tree. The final binding comparison reconciles all 19,214 prior bindings. It records 64 changed locations or uses and 29 new scope/name pairs. The actual program has 38 classes, 1,290 functions, 620 fields and 19,243 bindings. The [flow map](analysis/v114-build/flow-Codex.json) covers 45,754 compiled loads, including 1,731 joins with multiple possible origins. The [trace check](analysis/v114-build/README.md) explains the only difference in field read counts.

## Repeated results

* The three-order revision workload reproduced 3,040/3,080 correct outcomes, 40 misses and zero prohibited purchases, compared with 2,976/3,080, 64 misses and 40 prohibited purchases in v113. All 64 improvements were retained without any lost success. The 120 overlapping product histories were checked against the approved observations. Eight changed outcomes are already included in the 64.
* The separate foil store reproduced 240/344 correct, 56 prohibited purchases, 32 forbidden cart changes and 16 misses. Cancellation interventions again lost 40 legitimate cases on a blanket pause or produced 40 new charges on early erasure. The scheduled panels retained 118/152 with 11 prohibited charges and 23 misses, and 292/376 with 84 misses.
* All 190 openings, 66 altered cart responses and 22 price probes retained their observations. Eight ordered passes on the 252-item workload agreed, including the 126 unsuitable earlier edits. The isolated unexplained reverse-order assertion from the prior cycle did not recur here. The physical classification retains 16 edit-only failures in 34,640.
* The 39,554 store histories, 10,704 chronological cases and 568 protections, three orders of 8,597 conversations and associated seller records matched the approved evidence. Historical errors remain. Quantity pairs still give 4,328/4,576.
* Independent checks passed 49/49 with separate duty, hold, page and resource checks of 67, 56, 21 and nine. The older checks still give 3/4, 1/4, 5/7, 15/25 and 38/42 with the final exit code 1. This stops a general safety or release claim.
