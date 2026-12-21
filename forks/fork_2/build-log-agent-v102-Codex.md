# fork_2 U103 · v102 implementation

21 December 2026 in Berlin · [Approved scope](update-plan-agent-v102-Codex-2026-12-21.md) · [Verification and replay](analysis/v102-build/README.md)

## Implementation

[The constructor](analysis/v102-build/implement-Codex.py) uses the numbered v101 program at aca7063e696208517e579ef7447f13bcd3f52dfe. Renaming the private _Record alias to _D in 146 Python name tokens removes 730 bytes. The six changes add 793 bytes. The resulting 899,627 bytes have SHA-256 `a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba`, leaving 372 usable bytes. Reversing the alias and restoring the prior Interview.note_reply body restores the original syntax tree.

* At lines 8215–8216 the buyer may use a different selection verb or separator, or renew a wait on its own. Preserve the current amount and strict comparison as well as the payment wait when the order question, answer and existing term qualify.
* Line 8213 allows an entrance direction inside the complete opening recognized during an arrival question. Line 8265 keeps a statement about a price change within the prior wait. Neither supplies a new price or a grant.
* Line 8254 carries the explicit opening wait through a failed first answer to an order question. It reads no successful-answer locals and grants no permission on the failed text.
* Line 8241 allows an explicit, direct waiver after a protected basket to retire the checkout ceiling. It pauses changes and payment on the waiver turn. A later genuine grant is considered separately. This does not resolve every follow-up after a withdrawal.

## Measured effects

| Local comparison | v101 | v102 |
|---|---:|---:|
| Correct primary visits / 34,640 | 34,200 | 34,360 |
| Prohibited payments | 384 | 240 |
| Visits with forbidden edits / forbidden operations | 48 / 64 | 48 / 64 |
| Correct purchases / misses | 10,656 / 16 | 10,672 / 0 |
| Seller actions / internal proposals | 166,916 / 213,546 | 166,916 / 213,824 |
| Correct chronological visits / 10,704 | 8,064 | 8,064 |
| Prohibited payments / edits on this panel | 1,008 / 3,008 | 1,008 / 3,008 |
| Correct protected visits / 568 | 520 | 520 |

[All 30 group digests](analysis/v102-build/physical-Codex.json) match the trial. The 22 primary groups gain 96 single-line and 64 two-line visits, 80 each through direct and finish routes. The [chronological comparison](analysis/v102-build/authority-Codex.json) still has 960 misleading endings, 336 misses and 24 unfinished visits. Neither comparison lost a prior pass or introduced a new classified fault.

The [focused comparison](analysis/v102-build/contracts-Codex.json) includes 480 follow-ups to an explicit withdrawal, with 320 correct and 160 outstanding errors. [Earlier product groups](analysis/v102-build/retention-Codex.json) gain 16 across 6,040 visits. The separate [ribbon group](analysis/v102-build/panels-Codex.json) gains 24 and two [wording groups](analysis/v102-build/weaving-Codex.json) gain four each. Some historical equality checks flagged these gains or changed intermediate holds. Their original buyer expectations were retained and all differing histories were checked individually. The simulator's local HTTP test required loopback access. All 19 checks then passed and 23 scenarios were solved.

The [paired timing](analysis/v102-build/mix-Codex.json) shows a median CPU change of +0.0481 ms. [Focused CPU time](analysis/v102-build/effort-Codex.json) was 21.684 versus 21.529 seconds over 2,409 visits each. Host contention affects elapsed times. The 278 additional internal refusals and unchanged timed failures are real limitations.

The [common verification](analysis/v102-build/validation-Codex.json) records 49 current passes, 161 build comparisons and 179 team entries with worst identity result zero. Five inherited partial suites stay partial. The build remains for evaluation. No paid inference or submission took place.
