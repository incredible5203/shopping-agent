# fork_2 v104 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v104-Codex.md) · [Frozen source](agent_v104.py) · [Manifest](agent_v104.json) · [Common gate](dist/gate-v104.json) · [Evidence and replay](analysis/v104-build/README.md)

Commit `1b148e9610db82ecead3eaa88398038815f058d4` supplies both the source and distribution. The numbered file has the same 899,759 bytes, SHA-256 `ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db`. There are 240 usable bytes under the exclusive 900,000-byte limit.

A delivery condition survives a change in permissions. Seller evidence is checked again after editing. A definite stock refusal pauses further mutations under an active amount condition. A verified change to a previously untouched basket updates the quantities the agent tracks. A blank answer after a delivery question keeps the wait.

| Local measure | v103 | v104 |
|---|---:|---:|
| Correct visits / 34,640 | 34,528 | 34,624 |
| Prohibited payments | 72 | 0 |
| Visits with forbidden edits | 48 | 16 |
| Valid purchases | 10,672 | 10,672 |
| Missed purchases | 0 | 0 |
| Correct chronological visits / 10,704 | 8,064 | 8,064 |
| Prohibited payments / edit operations in that panel | 1,008 / 3,008 | 1,008 / 3,008 |
| Correct protected visits / 568 | 520 | 552 |

No lost passes or newly classified errors appeared in the primary or chronological comparison. There are 60 additional internal proposals and 88 fewer external actions in the primary panel. The [checks](analysis/v104-build/validation-Codex.json) include 49 passing current checks, 163 common build comparisons, 181 team entries with worst identity result zero, 470 retained transitions and 1,392 recorded requests. Five older partial suites remain incomplete.

**Evaluation only.** Empty carts still have a first-edit risk. The chronological tests find 960 cases where a successful ending hides an earlier violation. The panels overlap and do not estimate competition performance. No paid inference or submission took place. The latest user-reported accepted version remains v97.
