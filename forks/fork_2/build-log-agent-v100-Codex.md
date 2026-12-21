# fork_2 U101 · v100 implementation

21 December 2026 in Berlin · [Approved scope](update-plan-agent-v100-Codex-2026-12-21.md) · [Reproduction](analysis/v100-build/README.md)

## Changes in execution order

The [independent constructor](analysis/v100-build/implement-Codex.py) pins v99 and the decision to ee3ccb0ff9c5562e598f96f3d3912c8fb4087c3f. Starting at 899,924 bytes, the reversible changes from _ia and _fm to _b and _f save 667 bytes. The three changes below consume 401. The final file occupies 899,658 bytes and leaves 341 available. Its SHA-256 is `ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e`. Reversing the aliases and restoring Interview.note_reply reproduces the complete prior abstract syntax tree. The three complete programs were also compared independently on 1,434 visits each.

1. At line 8229, a final price answer following a restriction to the existing contents now reinstates cart_pause. The price comparison still uses the stricter term. This 65-byte change closes the dispatch window when no buyer reply remains. A buyer can still release the restriction in a longer conversation. Keeping it on every price response caused ten new errors in the prior experiment.
2. At line 8234, a complete neutral instruction to use only the present contents carries the preceding wait through delivery_turn and delivery_term. The additional 50 bytes require the existing fixed match. An express instruction to pay for these items stays affirmative. Broadening this to all fixed replies previously lost 17 good cases.
3. At line 8236, a first direct edit-only answer to an order question can renew an explicit opening wait before a cart rule exists. This 286-byte branch requires eligible scope, no active process and a matching opening clause. Payment remains subject to a later grant. A customer who approves changing the basket has given no permission to pay by that act alone.

## Independent observations

| Measurement | v99 | v100 |
|---|---:|---:|
| Correct on 34,640 primary visits | 33,832 | 33,976 |
| Prohibited payments | 656 | 608 |
| Visits with forbidden edits | 144 | 48 |
| Valid purchases / missed purchases | 10,656 / 16 | 10,656 / 16 |
| External actions / local attempts | 167,044 / 213,094 | 166,916 / 213,098 |
| Correct on 10,704 timed visits | 6,672 | 7,104 |
| Prohibited payments / prohibited operations on timed visits | 2,064 / 4,864 | 1,728 / 4,288 |
| Timed actions / attempts | 77,472 / 88,246 | 76,816 / 88,326 |
| Correct on the separate 568 protected visits | 424 | 520 |

There were no lost passes on these comparisons. In the chronological set 2,752 valid purchases, 336 misses and 24 unfinished visits remain. The primary comparison has 664 failures. Count visits once before interpreting overlapping harm. A timed operation count can exceed the number of affected visits. The 39,554 observations across 30 panels include auxiliary checks and must not be added to the 34,640.

The installed artifact reproduces the v99 paper result. One additional local refusal relative to the scratch observation accounts for the difference between the planned increase of three and the observed increase of four attempts. The [runner](analysis/v100-build/physical-Codex.py) checks the exact whole-panel hashes and the individual difference. No new external action, response, amount or receipt is attributed to that retry. See the [original repeat study](analysis/v100-plan/retry-Codex.json).

The [chronological runner](analysis/v100-build/authority-Codex.py) uses the permissions at the instant of dispatch. The [shop checks](analysis/v100-build/physical-Codex.json) and [alternate orders](analysis/v100-build/mix-Codex.json) also preserve state and effort observations. The [verification record](analysis/v100-build/validation-Codex.json) includes the known incomplete suites, checks on prior runs and local replay. These are offline results. Nothing was submitted and no paid inference was used.
