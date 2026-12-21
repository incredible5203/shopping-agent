# fork_2 v99 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v99-Codex.md) · [Frozen source](agent_v99.py) · [Manifest](agent_v99.json) · [Common gate](dist/gate-v99.json) · [Evidence and replay](analysis/v99-build/README.md)

Commit `5697e0668924e84c9ae448b0d81586988482d4a8` contains the working and distribution files. Both match the numbered file at 899,924 bytes and SHA-256 `8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a`. The strict size limit leaves 75 bytes. Preserve the numbered file and manifest.

The agent carries the tighter price through an adjacent reply about a protected basket. It recognizes repeated restrictions on the existing contents. It can distinguish a cancellation printed on a product from a separate instruction to pay in the last available answer. Additional tests ruled out broader versions that newly charged a buyer after a price increase, an explicit wait or a basket restriction. The [implementation record](build-log-agent-v99-Codex.md) explains why the final scope is narrower than the initial plan.

| Local measure | v98 | v99 |
|---|---:|---:|
| Correct primary visits out of 34,640 | 33,624 | 33,832 |
| Valid purchases | 10,528 | 10,656 |
| Prohibited payments | 832 | 656 |
| Visits with forbidden edits | 192 | 144 |
| Missed purchases | 144 | 16 |
| Correct chronological visits out of 10,704 | 6,432 | 6,672 |
| Prohibited payments in those visits | 2,256 | 2,064 |
| Prohibited write operations in those visits | 5,184 | 4,864 |

The [validation record](analysis/v99-build/validation-Codex.json) shows no lost successes on either panel. Primary attempts rise by 216 and external actions fall by 84. Chronological attempts rise by four and external actions fall by 424. Neither test represents a measured race score. Both builders agree on 159 comparisons. All 49 current local checks pass. Five inherited partial suites stay partial.

**Evaluation only.** Unauthorized payments and edits remain. No submission, wallet operation or paid run. The user's accepted v97 remains the latest reported submission.
