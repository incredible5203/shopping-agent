# fork_2 v101 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v101-Codex.md) · [Frozen source](agent_v101.py) · [Manifest](agent_v101.json) · [Common gate](dist/gate-v101.json) · [Evidence and replay](analysis/v101-build/README.md)

Commit `83be9631e5155dc1cf09992cac34115ba53e264b` supplies both the source and distribution. The numbered file has the same 899,564 bytes, SHA-256 `0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831`. There are 435 bytes available below the exclusive 900,000 limit. The earlier numbered releases are unchanged.

A product correction that repeats the requirement to wait for approval now preserves both the payment hold and the price condition. A neutral answer about the basket or a failed follow-up can retain the adjacent edit restriction without cancelling an already valid permission to pay.

| Local measure | v100 | v101 |
|---|---:|---:|
| Correct primary visits out of 34,640 | 33,976 | 34,200 |
| Prohibited payments | 608 | 384 |
| Visits with prohibited edits | 48 | 48 |
| Valid purchases | 10,656 | 10,656 |
| Missed purchases | 16 | 16 |
| Correct chronological visits out of 10,704 | 7,104 | 8,064 |
| Prohibited payments in those visits | 1,728 | 1,008 |
| Prohibited edit operations in those visits | 4,288 | 3,008 |
| Correct in a separate protected set of 568 | 520 | 520 |

No lost passes or newly classified errors appeared in the paired panels. Primary visits used 448 additional internal proposals and the same number of external actions. Chronological visits used 200 fewer proposals and 1,800 fewer actions. The [checks](analysis/v101-build/validation-Codex.json) include 49 passing current checks, 160 common builder comparisons, a second comparison of 178 entries with zero worst overlap on its identity test, 470 retained transitions and 1,392 recorded requests. Both builds agree apart from the destination name. Five inherited partial suites stay partial.

**Evaluation only.** Timed tests still find 960 cases where a correct final state conceals an earlier forbidden action. The 440 unresolved primary visits include unauthorized payments and edits. The panels overlap in subject matter and do not estimate a live race score. No submission or paid inference was performed. The last user-reported accepted version remains v97.
