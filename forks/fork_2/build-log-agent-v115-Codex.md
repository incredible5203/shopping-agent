# Train v115 build review

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v115-Codex-2026-12-22.md) · [Manifest](analysis/v115-build/validation-Codex.json) · [Reproduction and dependencies](analysis/v115-build/README.md)

The [four reversible stages](analysis/v115-build/patch-Codex.json) start from the numbered v114 and match the pinned `letter` trial. The working and distribution files both contain 899,953 bytes. SHA-256 is `6e33ce677b328e783128ff6802966fc9556bd0298ca18e69a22a23b1293502da`. Usable room is 46 bytes. No external inference or submission occurred.

| Stage | Bytes | Preserved behavior and rollback |
|---|---:|---|
| Eligibility | 899,874 | Factor the existing actor, question, delivery and schedule restrictions. The original expression can be substituted directly. |
| Waiver and literal scope | 899,814 | [Retain a negative wait](agent_v115.py#L8230) on the current edit revision and bind declared text to its adjacent grant. Remove the intermediate grant field. Revert the pair together. |
| Attributed speech | 899,900 | [Keep an existing wait](agent_v115.py#L8240) on a full quotation, including punctuation and mixed double delimiters. Restore the original adjacent test to roll back. |
| Additional declaration | 899,953 | Recognize one upcoming inscription or wording message and retain the original one-to-three count. Restore with the grant and copy scope if a live instruction is swallowed. |

After restoring `Interview.note_reply` the entire syntax tree matches the control after every change. The [binding comparison](analysis/v115-build/bindings-Codex.json) reconciles 19,243 prior scope and name pairs. It records 19,219 with identical mapped uses, 24 with changed uses or positions and three new locals. [The installed inventory](analysis/v115-build/graph-Codex.json) covers 38 classes, 1,290 functions, 619 fields and 19,246 bindings. [The flow map](analysis/v115-build/flow-Codex.json) covers 45,752 loads, 48,212 arcs and 1,731 joins with multiple possible origins.

## Verified behavior

* [The focused replay](analysis/v115-build/focus-Codex.json) matches the [case table](analysis/v115-plan/coverage-Codex.tsv) on the working and distribution files in both orders. Of 1,192 cases, 1,000 are correct versus 664 on v114. There are 312 prevented payments, 24 restored purchases and 88 state-only changes. No previously correct result was lost. All observed contacts, model results, accepted writes, cart contents, costs and step counts are preserved. The foil store gives 304/344, ceramics 432/528 and the extra dialogue challenge 264/320.
* The 3,080 revisions reproduce 3,040 correct and 40 misses across three orders. The 376 scheduled approvals reproduce 292 correct. The 152 compound restrictions reproduce 118 correct, 11 unauthorized payments and 23 misses. The focused panel still has 16 unauthorized payments, 144 edit failures and 32 missed orders.
* [The historical replay](analysis/v115-build/history-Codex.json) preserves 39,554 store histories, 10,704 chronological cases with 24 unfinished, 568 protections and 8,597 conversations in three orders. The 190 openings, 66 altered cart responses, 22 price checks and eight ordered passes on 252 product histories also agree. Earlier limitations include 126 unsuitable preliminary edits and 4,328/4,576 exact quantity pairs. These sets overlap.
* The [working and distribution profiles](analysis/v115-build/history-Codex.json) match the approved observations. The only varying sites are the three reads in [owner_of](agent_v115.py#L3660), down 1,206 on the working source and 605 on the distribution relative to the plan. [Two fixed seeds](analysis/v115-build/owners-Codex.json) locate the differing caller in the short-circuited generator in [adopt_labels](agent_v115.py#L7713). Every instrumented visit still meets its original observation. The separate stale-owner risk remains.
* The builder checked 173 peers and the team comparison checked 191, with worst overlap zero. Independent checks passed 49/49 plus 67 duties, 56 holds, 21 page and nine resource checks. The older checks still give 3/4, 1/4, 5/7, 15/25 and 38/42 with the last exit code 1. This is a local evaluation candidate. Outstanding failures preclude a general release claim.
