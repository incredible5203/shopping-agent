# fork_2 v70 implementation record

December 20, 2026 in Berlin · [Decision](update-plan-agent-v70-Codex-2026-12-19.md) · [Study](analysis/v70-plan/README.md) · [Independent results](analysis/v70-build/README.md)

## Reproduction and change boundary

The [decision](analysis/v70-plan/audit-Codex.json) at `29b17d0d0ae0fab4535470381d66c278df0d8a7c` pins the unchanged v69 source. The [generator](analysis/v70-plan/trials-Codex.py) reproduced the approved `cgqvprdt` program. It has 899,826 UTF-8 bytes and SHA-256 `96027452b922df32c61cd25b8a23a86acdc390f8b454da5007aad6cef24acb5b`, leaving 173 bytes under the strict ceiling. The [layout proof](analysis/v70-plan/layout-Codex.json) preserves token values, line numbers, the syntax tree and 2,114 executable code objects across 867 edited lines. Only the implementation of `Interview.note_reply` then changes. All 1,281 function signatures agree. The shared delivery expression saves another 151 bytes. Eight checks use 1,143 bytes, giving a net reduction of 105.

## Operative changes

1. A direct first cancellation in answer to a standard product question can establish the live stop after an event. A scoped single-word preference can also preserve an incoming payment hold. The original quotation and print exclusions stay in place.
2. A direct short grant under the opening hold can retain the earlier checkout ceiling when an event has occurred. The amount, including strictness, comes from the incoming state. A complete delivery inquiry can follow one prior delivery inquiry under a hold or after a protected cancellation. A direct payment delay following the cancellation keeps the cart closed.
3. At the final sign-off, the handler reads the actual shop reply in a two-field object, checks a narrow sibling veto through one additional clean layer and recognizes complete dated delays. It keeps existing code exceptions and does not change general sender traversal, the model interface, store calls, spending parser or product ranking.

## Verification

The local builder ran twice against the installed source. Both outputs agree with the approved bytes. The [build report](analysis/v70-build/development-Codex.json) records 110 peer comparisons, and the [independent team report](analysis/v70-build/team-Codex.txt) checks 354 public references. Current checks pass 49/49. The [technical results](analysis/v70-build/gates-Codex.json) retain historical partial results of 38/42, 1/4, 3/4, 15/25 and 5/7. [The build audit](analysis/v70-build/validation-Codex.json) verifies 46 decision files and 25 regenerated reports. Current peer comparisons are checked separately from historical inputs.

The 5,605-visit result is 4,612 correct with 1,659 valid purchases, 503 prohibited purchases and 259 misses. The 2,480 fixed orders include 176 payments and 60 edits without permission. The [independent store](analysis/v70-build/optics-Codex.json) preserves 118 valid purchases and avoids 96 prohibited ones. Its 68 remaining charges include time, attribution, offer and product failures. The [longer conversations](analysis/v70-build/orders-Codex.json) show 128 unauthorized payments and 36 unauthorized edits, including a third inquiry that removes an earlier stop. Release remains blocked. No paid inference or submission occurred.
