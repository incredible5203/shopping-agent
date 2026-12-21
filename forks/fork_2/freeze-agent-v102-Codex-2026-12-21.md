# fork_2 v102 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v102-Codex.md) · [Frozen source](agent_v102.py) · [Manifest](agent_v102.json) · [Common gate](dist/gate-v102.json) · [Evidence and replay](analysis/v102-build/README.md)

Commit `3332f8e1ce2114ba1069d874dbb73e6c4674ada5` supplies both the source and distribution. The numbered file has the same 899,627 bytes, SHA-256 `a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba`. There are 372 usable bytes under the exclusive 900,000-byte limit.

The agent retains a checkout hold across more buyer corrections, price observations, entrance instructions and a failed first answer. A qualifying explicit waiver can remove a price ceiling while preserving a separate wait for permission.

| Local measure | v101 | v102 |
|---|---:|---:|
| Correct visits / 34,640 | 34,200 | 34,360 |
| Prohibited payments | 384 | 240 |
| Visits with forbidden edits | 48 | 48 |
| Valid purchases | 10,656 | 10,672 |
| Missed purchases | 16 | 0 |
| Correct chronological visits / 10,704 | 8,064 | 8,064 |
| Prohibited payments and edit operations in that panel | 1,008 / 3,008 | 1,008 / 3,008 |
| Correct protected visits / 568 | 520 | 520 |

No lost passes or newly classified errors appeared in the primary or chronological comparison. There are 278 additional internal proposals and no additional external actions on the primary panel. The [checks](analysis/v102-build/validation-Codex.json) include 49 passing current checks, 161 common build comparisons, 179 team entries with worst identity result zero, 470 retained transitions and 1,392 recorded requests. Five older partial suites remain incomplete.

**Evaluation only.** Unauthorized payments and edits remain among the 280 primary failures. The timed tests still find 960 cases in which a favorable final state hides an earlier violation. The panels overlap and do not estimate competition performance. No paid inference or submission took place. The latest user-reported accepted version remains v97.
