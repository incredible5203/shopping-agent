# fork_2 v55 implementation

December 19, 2026 in Berlin · [Approved scope](update-plan-agent-v55-Codex-2026-12-19.md) · [Verification](analysis/v55-build/README.md) · [Installation audit](analysis/v55-build/audit-Codex.json)

U56 implements the selected `ustnr` comparison from the v55 decision. The working and distributed sources are 899,449 bytes each, with SHA-256 `d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f`. This leaves 550 bytes under the exclusive 900,000-byte limit. All 1,279 existing function signatures and syntax outside the three selected bodies are preserved.

* [`Runtime.opening_block`](agent.py#L2301) recognizes explicit self-payment by settling or covering the bill, a delimited future time phrase, and separate gift or present statements. The complete ordered list and the remaining clauses must match. A previous customer exchange, order event or grant still excludes the rule.
* [`Runtime.act`](agent.py#L2319) checks for both restrictions at a distinct cart action before sending a write. The existing cancellation, preview and pending-write checks keep their priority. The change leaves a permitted checkout of an already correct cart available.
* [`Ending.quiet`](agent.py#L14083) uses “No order placed.” for the tested ordinary reason on a separate refusal tool when the opening restriction explains the hold. Shared, constrained and unrelated fields keep their former handling. Store display remains unknown.

[The builder](analysis/v55-build/development-Codex.json) passed 83 comparisons. [Current checks](analysis/v55-build/gates-Codex.json) passed 49 of 49 and the separate [team comparison](analysis/v55-build/team-Codex.txt) found zero uncovered matches across 354 public sources. The fifteen original comparison reports matched byte for byte. The independent workshop retained all 106 valid purchases and improved from 118 to 226 correct transactions out of 300.

The earlier 3,531 passes in 4,156 cases, 1,318 preserved histories and 252 wins in 362 complete archived runs out of 370 remained intact. The eight pre-existing divergences and the historical failed tests remain explicit. The authority panel still reports 156 prohibited charges, 24 forbidden edits and twelve overlaps in 672 histories. A separate recovery panel retained 156 valid orders. The release check stops on residual unsafe transactions. No new paid run or submission was made.
