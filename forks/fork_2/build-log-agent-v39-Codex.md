# Fork 2 v39 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v39-Codex-2026-12-18.md) · [Verification](analysis/v39-build/README.md) · [Official build](analysis/v39-build/build-Codex.json) · [Evidence audit](analysis/v39-build/audit-Codex.json)

**U40 is for evaluation. Unapproved charges and cart edits block submission.** The fallback remains [frozen v38](agent_v38.py) at `4b695d61b`. No paid run or submission accompanied this build.

## Exact implementation

The [selected trial](analysis/v39-plan/sources-Codex.json) from `5336d4f60`, working source and distribution agree at 898,514 bytes with SHA-256 `d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87`. The strict limit permits 1,485 more bytes. The net saving is 1,225 bytes.

| Stage | Bytes after stage | Change in the working source |
|---|---:|---|
| Layout | 897,405 | Remove 2,334 spaces after comma tokens across 1,167 lines, excluding formatted strings. Confirm token equality, syntax equality, 2,095 executable blocks and byte restoration. |
| V | 897,738 | [Recognize a later direct refusal](agent.py#L8761) on an order or instructions question after a choice. Preserve an active price term. |
| O | 898,284 | [Restore earlier restrictions after a pure choice](agent.py#L8019) of a displayed long color or an additional physical material. Keep the existing unique match, fresh contact, owner and turn checks. |
| T | 898,405 | [Retain a hold or stop on packaging assent](agent.py#L8759) for the additional tested materials and short replies without a live term or order event. |
| E | 898,514 | [Retain a cancelled basket's stop](agent.py#L8760) on a direct uncertain response after a store event. Preserve explicit renewal. |

Only `Interview.note_reply` and `Interview.offer_choices` changed behavior. All 1,282 signatures and the syntax tree outside these bodies match. There are no new tool, inference or persistent state definitions. The broader grant rewrite, interpretation intervention and forced merchant refresh are excluded.

## Verification and release decision

The builder passed 42 comparisons including the [original inputs](analysis/v39-build/corpus-Codex.json). The worst unpublished structural and prompt similarities were 0.321203 and 0.776076. There were no security, identity or explanatory-text findings. This is a local check.

The [earlier stores](analysis/v39-plan/cross-Codex.json) improved from 1,542 to 1,652 of 1,710 with 619 valid orders retained. The [planning challenge](analysis/v39-plan/fresh-Codex.json) improved from 252 to 444 of 496 with 184 valid orders retained. The [required entry panel](analysis/v39-plan/public-Codex.json) reached 69/80 with 32 valid orders while the optional path stayed at 0/80. The historical matrix stayed at 3,519/4,156. The additional [586 store paths](analysis/v39-build/stores-Codex.json) improved from 296 to 491, preserving 195 valid orders. The 32 new adjacent comparisons and 96 planning comparisons found no lost clean outcome or new error type per path.

The additional cases still contain 66 paths with unauthorized charges and 19 with prohibited edits, including 15 with both. Optional interpretation, indirect refusals and unsupported vocabulary remain unresolved. The corrected public exits cost 27 more stub requests over the new study. Live cost and performance are unknown. See the [verification record](analysis/v39-build/README.md) for all limitations and reproduction commands.
