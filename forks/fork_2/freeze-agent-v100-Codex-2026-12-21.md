# fork_2 v100 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v100-Codex.md) · [Frozen source](agent_v100.py) · [Manifest](agent_v100.json) · [Common gate](dist/gate-v100.json) · [Evidence and replay](analysis/v100-build/README.md)

Commit `ba1948ca1ff1b6851a279a957337b641f95ee3c0` supplies both the source and distribution. The numbered file has the same 899,658 bytes, SHA-256 `ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e`. There are 341 bytes available below the exclusive 900,000 limit. The earlier numbered releases are unchanged.

When a buyer requests only a basket edit, the agent now preserves a prior instruction to wait for permission to pay. It also retains that wait across a neutral restatement about the existing contents. A final answer about the price can no longer drop the active edit restriction on the covered path.

| Local measure | v99 | v100 |
|---|---:|---:|
| Correct primary visits out of 34,640 | 33,832 | 33,976 |
| Prohibited payments | 656 | 608 |
| Visits with prohibited edits | 144 | 48 |
| Valid purchases | 10,656 | 10,656 |
| Missed purchases | 16 | 16 |
| Correct chronological visits out of 10,704 | 6,672 | 7,104 |
| Prohibited payments in those visits | 2,064 | 1,728 |
| Prohibited edit operations in those visits | 4,864 | 4,288 |
| Correct in a separate protected set of 568 | 424 | 520 |

No lost passes or newly classified errors appeared in the paired panels. Additional local attempts were observed, with 4 more on the primary panel and 80 more on the chronological one. External actions fell by 128 and 656 respectively. The [checks](analysis/v100-build/validation-Codex.json) include 49 passing current checks, 160 common builder comparisons, a second comparison of 178 entries with zero worst overlap on its identity test, 470 retained transitions and 1,392 recorded requests. Both builds agree apart from the destination name. Five inherited partial suites stay partial.

**Evaluation only.** Timed tests still find 960 cases where a correct final state conceals an earlier forbidden action. The 664 unresolved primary visits include unauthorized payments and edits. The panels overlap in subject matter and do not estimate a live race score. No submission or paid inference was performed. The last user-reported accepted version remains v97.
