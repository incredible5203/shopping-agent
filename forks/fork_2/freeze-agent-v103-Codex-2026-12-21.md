# fork_2 v103 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v103-Codex.md) · [Frozen source](agent_v103.py) · [Manifest](agent_v103.json) · [Common gate](dist/gate-v103.json) · [Evidence and replay](analysis/v103-build/README.md)

Commit `2efbc9f0dcc8c41e8ac7cbd80c80fa9c1843c200` supplies both the source and distribution. The numbered file has the same 898,869 bytes, SHA-256 `84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47`. There are 1,130 usable bytes under the exclusive 900,000-byte limit.

The reply handler distinguishes a qualifying grant from a report, question, speaker label or blank first answer. It treats a price waiver, a replacement ceiling and a change of basket permission independently.

| Local measure | v102 | v103 |
|---|---:|---:|
| Correct visits / 34,640 | 34,360 | 34,528 |
| Prohibited payments | 240 | 72 |
| Visits with forbidden edits | 48 | 48 |
| Valid purchases | 10,672 | 10,672 |
| Missed purchases | 0 | 0 |
| Correct chronological visits / 10,704 | 8,064 | 8,064 |
| Prohibited payments and edit operations in that panel | 1,008 / 3,008 | 1,008 / 3,008 |
| Correct protected visits / 568 | 520 | 520 |

No lost passes or newly classified errors appeared in the primary or chronological comparison. There are 372 additional internal proposals and no additional external actions on the primary panel. The [checks](analysis/v103-build/validation-Codex.json) include 49 passing current checks, 162 common build comparisons, 180 team entries with worst identity result zero, 470 retained transitions and 1,392 recorded requests. Five older partial suites remain incomplete.

**Evaluation only.** Unauthorized payments and edits remain among the 112 primary failures. The timed tests still find 960 cases in which a favorable final state hides an earlier violation. The panels overlap and do not estimate competition performance. No paid inference or submission took place. The latest user-reported accepted version remains v97.
