# Fork 2 v45 evaluation freeze

December 18, 2026 in Berlin · [Version file](agent_v45.py) · [Metadata](agent_v45.json) · [Builder report](dist/gate-v45.json) · [Implementation](build-log-agent-v45-Codex.md) · [Verification](analysis/v45-build/README.md)

**U46 is frozen for offline evaluation. Submission remains blocked.** The working source, distribution, approved candidate and immutable snapshot contain the same 896,848 bytes. SHA-256 is `123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0`. The reduction from [v44](freeze-agent-v44-Codex-2026-12-18.md) is 1,669 bytes. Strict headroom is 3,151 bytes.

The implementation commit is `a87222cd7abcb9655791c47c22c04a196be65228`. The builder recorded `ba25b487e372a8214c0838ae59dddecc02f5d8c4` after concurrent work advanced the branch. Both revisions contain the identical source and distribution. The development, scratch and freeze gates covered 56, 57 and 58 comparisons respectively. A second scratch run recomputed and reused the repository's per-file fingerprints by content hash and matched the ordinary scratch report exactly. The freeze used the unmodified repository builder. The unpublished maxima were 0.319513 for structure and 0.76979 for prompts against 0.98. The separate team check found no non-public overlap after excluding public code and prompt text.

| Evidence | Observed result |
| --- | --- |
| [Approved controls](analysis/v45-plan/audit-Codex.json) | Reproduced 30 non-builder reports, including all 12 historical store panels and the earlier failures. Of 370 archived episodes, 362 histories completed with 252 wins and zero changed model requests. Eight remain unresolved. |
| [Cart and payment](analysis/v45-plan/fresh-Codex.json) | 432/504 clean. Forty-eight unauthorized payment paths and 48 prohibited edit paths overlap on 24 paths. The different older [strict study](analysis/v45-plan/strict-Codex.json) has eight conflicting flags and no unapproved action. |
| [Populated cart](analysis/v45-plan/continuity-Codex.json) | 152/160 clean, with no unauthorized payment in this study. Eight legitimate orders after restoration are still missed. |
| [Independent actions](analysis/v45-build/independent-Codex.json) | Before preparation 136 → 192/320 clean, still 96 unauthorized purchase paths and 72 prohibited edits. In 120 dual-duty histories, 12 additional buyer contacts led to 12 more valid purchases. A completed cart read resolved the pending flag but failed to recover four valid orders in the separate 36-path study. |
| [Installed checks](analysis/v45-build/audit-Codex.json) | Verified all 1,278 signatures and the single changed method. Reproduced 49 current local checks, 67 duty checks, 56 hold checks and 672 recovery cases. Preserved the failed historical controls. |

These figures cover overlapping synthetic histories. They do not predict a live race result. No new paid evaluation, registration or submission took place. The [verification guide](analysis/v45-build/README.md) includes the refusal check and immutable reproduction commands.
