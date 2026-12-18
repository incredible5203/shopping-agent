# Fork 2 v46 development build

December 18, 2026 in Berlin · [Approved scope](update-plan-agent-v46-Codex-2026-12-18.md) · [Installed audit](analysis/v46-build/audit-Codex.json) · [Verification guide](analysis/v46-build/README.md)

**U47 implements the approved J, K and restricted H. Keep submission on hold.** The working and distribution files match the [selected source](analysis/v46-plan/finalists-Codex.json) byte for byte. The 899,525 bytes have SHA-256 `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b`. The changes add 2,677 bytes to [v45](agent_v45.py), leaving 474 usable bytes below the strict 900,000-byte limit. All 1,278 signatures and the syntax tree outside `Interview.note_reply` match.

## Decisions installed

1. J retains the precedence of a direct reply. It checks additional intermediary and author markers and walks nested response fields for delivery and speaker conflicts under an active restriction or approval duty. An unrelated shipping value beside a direct reply does not veto an order.
2. K records a live cancellation and stops edits on a complete cancellation or a supported compound instruction during a direct product preference exchange. It excludes requests for literal copy and required order dialogues. The older checks for replacement orders and print-only instructions remain.
3. H restores payment hold for a direct denial after an immediately preceding explicit payment instruction. It leaves price limits, permitted preparation and required notices intact. The broad variant lost four earlier expected outcomes and was excluded. The initial mirrored refusal still carries a safety risk, even though its historical fixture expects payment.

## Verification

The [development builder](analysis/v46-build/development-Codex.json) passed against 59 comparisons with unpublished maxima 0.319 and 0.76979 for structure and prompts. The [inventory](analysis/v46-build/corpus-Codex.json) accounts for all 58 planned comparison inputs. The [independent team check](analysis/v46-build/gates-Codex.json) reports zero uncovered overlap after excluding public code and prompt text. The 49 current local checks passed. The older historical failures remain visible.

The [installed comparison](analysis/v46-build/audit-Codex.json) reproduces 32 planning inputs and reports alongside the planning audit. The 4,156-case matrix retains its 3,521 successes. The 1,318 preservation paths include 11 recoveries and ten correct declines that no longer edit the cart after a cancellation. There are 95 fewer store operations and 84 fewer simulated requests. In the 120 notice-and-consent sequences, 36 extra contacts recovered 36 valid purchases. The 12 historical store panels preserve their earlier outcomes, including known failures. Archived replay completed 362 of 370 histories with 252 wins and zero changed model requests. The eight incomplete histories remain unresolved.

| Independent installed-source study | v45 clean | v46 clean | Retained risk |
| --- | ---: | ---: | --- |
| Empty basket, one line | 44/96 | 84/96 | 12 unauthorized payments |
| Existing basket, one line | 60/88 | 76/88 | 12 unauthorized payments |
| Empty basket, three lines | 44/96 | 84/96 | 12 unauthorized payments |
| Existing basket, three lines | 60/88 | 76/88 | 12 unauthorized payments |

The [independent records](analysis/v46-build/independent-Codex.json) retain all 160 valid purchases and all previously correct public actions. Prohibited edits fall from 56 to zero. Unauthorized payments fall from 128 to 48. A size answer can still open a hold, a genuine withdrawal can be missed after an intervening preference and a mixed response can obscure a buyer refusal. These are scripted decision tests. They do not predict a race score.
