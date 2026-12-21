# fork_2 U102 · v101 implementation

21 December 2026 in Berlin · [Approved scope](update-plan-agent-v101-Codex-2026-12-21.md) · [Evidence and reproduction](analysis/v101-build/README.md)

## Delivered changes

[The constructor](analysis/v101-build/implement-Codex.py) pins commit e00ae959a4a459e35bc33a124f072e53527c39f8. The 899,658-byte v100 control becomes 898,932 bytes by shortening the private list-of-strings alias _Strs to _L at 242 Python name tokens. The byte transformation is reversible. Reversing it and replacing only Interview.note_reply with the control body restores the original syntax tree. Three insertions add 632 bytes. The exact artifact is 899,564 bytes, SHA-256 `0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831`. There are 435 bytes available under the exclusive limit.

1. Line 8215 restores the active price and strictness and renews the payment wait when a direct buyer answer to an order question changes the requested item and explicitly asks for approval. The 230-byte branch excludes active processes and transaction events. It cannot grant a substitution or a purchase. Keeping only the wait lost the price after repeated corrections in the prior experiment.
2. Line 8228 restores the edit pause and amount on a recognized neutral answer after a conditional price on the protected basket. The 266-byte branch requires a previous answer and an adjacent protected rule. It preserves a valid payment grant for an already complete basket. The alternative blanket payment wait lost nine correct purchases.
3. Line 8252 reasserts the edit pause when an adjacent reply failed and the basket was protected. The 136-byte branch reads only values available on failure and excludes process and event flows. It does not interpret the failed text or create a grant.

## Evidence on the rebuilt program

| Measure | v100 | v101 |
|---|---:|---:|
| Correct primary visits / 34,640 | 33,976 | 34,200 |
| Prohibited payments | 608 | 384 |
| Visits with forbidden edits | 48 | 48 |
| Valid purchases / missed purchases | 10,656 / 16 | 10,656 / 16 |
| External actions / proposals | 166,916 / 213,098 | 166,916 / 213,546 |
| Correct chronological visits / 10,704 | 7,104 | 8,064 |
| Prohibited payments / write operations in that panel | 1,728 / 4,288 | 1,008 / 3,008 |
| Timed external actions / proposals | 76,816 / 88,326 | 75,016 / 88,126 |
| Correct protected visits / 568 | 520 | 520 |

There were no lost passes or newly classified errors on the comparisons. The [primary observations](analysis/v101-build/physical-Codex.json) match the approved complete hashes. Gains are confined to 224 one-line product revisions, 112 on each proposal route. The [timed results](analysis/v101-build/authority-Codex.json) gain 960 when replies precede action. They leave 960 misleading final states when edits occur between answers, 336 missed sales and 24 unfinished visits. These counts overlap.

The [five additional historical groups](analysis/v101-build/retention-Codex.json) contain 6,040 visits, with 1,432 changed observations and 640 additional correct outcomes. Reapplying the original expectations showed 56 gains in continuations, 144 in fresh revisions, 264 in lighting, 40 in the museum and 136 in equivalence pairs. Retain the original group denominators. Do not combine them with primary or timed scores.

The [focused run](analysis/v101-build/effort-Codex.json) took 11.68 CPU seconds for v101 and 11.56 for v100 over 1,262 visits each. Median elapsed time per visit was 15.87 versus 15.62 ms. The [mixed run](analysis/v101-build/mix-Codex.json) had a paired median CPU difference of +0.0206 ms. These are shared-host observations. There are 448 more locally refused payment proposals in the primary panel. No external actions were added there. The additional internal work and remaining failures preclude a claim of universal improvement.

The [verification record](analysis/v101-build/validation-Codex.json) covers the common gate, 160 comparison targets, a separate 178-entry identity comparison, 49 current checks, retained transitions and recorded requests. The five partial historical suites remain visible. No paid inference or submission was performed.
