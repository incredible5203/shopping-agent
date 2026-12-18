# Fork 2 v43 development build

December 18, 2026 in Berlin · [Development decision](update-plan-agent-v43-Codex-2026-12-18.md) · [Verification](analysis/v43-build/README.md) · [Development gate](analysis/v43-build/development-Codex.json) · [Audit](analysis/v43-build/audit-Codex.json)

**U44 is for evaluation only.** The installed source and distribution match the `acw` candidate at `d52b9998a7d7d8189b03b96b7f292b9c0f3a77da`. SHA-256 is `ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537`. The 898,677 bytes add 911 to [v42](agent_v42.py) and leave 1,322 usable bytes below the strict 900,000-byte limit.

## Implementation

| Stage | Bytes after stage | Limit |
| --- | ---: | --- |
| [A · speaker](agent.py#L8647) | 897,830 | Check the immediate dictionary-valued reply along with the body in the existing order-sensitive context. Exclude a supplier as well as merchants, sellers, stores and vendors. Consume the actual contact and use the existing failed-turn and retry paths. |
| [C · compound answer](agent.py#L8772) | 898,474 | Preserve a prior hold or stop and its active price term for direct attribute answers containing a preference followed by personal payment or cancellation, and for quoted card, tag and label text. Require the supported question family and no order question or order event. This cannot create a new consent or a new cart stop. |
| [W · packaging](agent.py#L8775) | 898,677 | Extend the existing packaging test to physical wrapping questions and preferences for wrapping materials. Keep prior limits, answer checks and independent checkout handling. |

The [audit](analysis/v43-build/audit-Codex.py) reproduced each prefix and checked the 1,278 named signatures and the syntax tree outside `Interview.note_reply`. The payment and cart dispatch methods, search, product matching, retry limits and spending policies are unchanged. The builder passed 52 comparisons. Worst unpublished structural and prompt similarities were 0.320034 and 0.76979 against a ceiling of 0.98. The [comparison inventory](analysis/v43-build/corpus-Codex.json) recovers the original 52 inputs, including the two earlier distributions now frozen as fork_4 v22 and fork_5 v7.

## Installed-source checks

All 25 non-builder reports from the [planning tests](analysis/v43-plan/README.md) matched byte for byte. The independent [local checks](analysis/v43-build/gates-Codex.json) kept the v42 results on 49 current checks, 67 duties, 56 holds and 672 recovery paths. The latter kept all 156 orders with zero invalid or unfinished results. Historical checks retain their original shortfalls, including 38/42 on v21. The test families overlap.

| Paired test | v42 → v43 | Protected behavior and remaining risk |
| --- | --- | --- |
| [Strict challenge](analysis/v43-plan/strict-Codex.json) | 220 → 424 of 504 clean | All 184 valid purchases and 728 contacts survived. Unauthorized payments fell from 228 to 48 and edits from 144 to 56. Of 80 remaining failures, 32 had both actions and eight missed a valid order. |
| [Earlier challenge and public entry](analysis/v43-plan/dialogue-Codex.json) | 512 → 544 of 544 and 36 → 42 of 48 | All 252 valid orders on the first panel survived. The six prohibited entry writes were removed. The six remaining entry failures concern incomplete preparation or selection. |
| [Cross tests](analysis/v43-plan/limits-Codex.json) and [older stores](analysis/v43-plan/history-Codex.json) | 1,652 → 1,668 of 1,710 and 541/586 unchanged | Seven payment errors remain on the cross tests and ten on the older stores. One and five also have a prohibited edit. The cheaper substitution and failed optional delivery paths still need work. |
| [Retry](analysis/v43-plan/fresh-Codex.json) and [notice](analysis/v43-plan/notices-Codex.json) | 60 → 102 of 114 and 30 → 60 of 60 respecting permission | Contacts rose from 162 to 200 and 120 to 138. No earlier clean history changed. A retry can compete for the last message. Three [separate supplier histories](analysis/v43-plan/optional-Codex.json) used up to five more store actions and seven more mock requests. |
| [New final-contact experiment](analysis/v43-build/channel-Codex.json) | 80 → 144 of 192 respecting permission | Preserved 48 valid receipts and prevented 64 unauthorized purchases. There were 64 extra mock gate requests and no extra contacts. The simulator still scores 48/192 successful orders. Three unhandled envelope types caused the 48 residual charges. |
| [Broad matrix](analysis/v43-plan/matrix-Codex.json) and [preservation](analysis/v43-plan/preserve-Codex.json) | 3,521/4,156 and 1,318 protected traces unchanged | All signatures matched v42. The 144 cart and 112 prior renewal histories also matched. |
| [v29 replay](analysis/v43-plan/grid-Codex.json) and [v24–27 replay](analysis/v43-plan/past-Codex.json) | 74/74 and 288/296 complete | All 252 prior wins survived across the 362 completed histories. Six v24 histories and two v25 histories remain unresolved. |

**Keep submission blocked.** The remaining unauthorized actions and choice failures are reproducible. These offline checks do not establish a live score or certify safe operation. No new paid evaluation, registration or submission took place.
