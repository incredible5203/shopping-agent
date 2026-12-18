# Fork 2 v41 development build

December 18, 2026 in Berlin · [Development decision](update-plan-agent-v41-Codex-2026-12-18.md) · [Verification and reproduction](analysis/v41-build/README.md) · [Builder](analysis/v41-build/build-Codex.json) · [Evidence audit](analysis/v41-build/audit-Codex.json)

**U42 is for evaluation only.** The installed source and distribution match the approved `rwdpc` artifact from `16e6c8e45`. SHA-256 is `64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b`. The 898,918 bytes include 469 added since [v40](agent_v40.py) and leave 1,081 usable bytes below the strict 900,000-byte limit. The earlier snapshot remains intact.

## Changes and limits

| Change | Cumulative bytes | Boundary |
| --- | ---: | --- |
| [Cart approval](agent.py#L11816) | 898,514 | In `CartLines.note_cart`, clear `checkout_permission` before assigning a changed target on an accepted write. A subsequent restoration of identical items and quantities cannot revive the old approval. Keep the existing rejection and uncertainty handling, no-op behavior, negative decisions and separate held-goods grant. |
| [Packaging](agent.py#L8765) | 898,625 | In `Interview.note_reply`, keep an existing hold or stop on assent to a physical packaging question with a one- to three-part descriptor. Retain the narrow card rule. |
| [Deferral](agent.py#L8766) | 898,697 | Preserve the prior stop when a buyer is still deciding after a cancellation and an order event. A later real authorization can take effect. |
| [Personal payment](agent.py#L8767) | 898,715 | On a direct order turn after selection, with no existing limit or order event, treat an offer such as “I can pay the bill myself” conservatively. Hold payment while leaving preparation available. This interpretation can delay a purchase when the buyer only meant to express ability. |
| [Cancellation](agent.py#L8696) | 898,918 | Keep a pre-existing stop on a complete direct cancellation, including an answer to an optional question. Payment denial alone cannot authorize an edit. |

The [source check](analysis/v41-build/audit-Codex.py) reconstructs all five prefixes from v40. All 1,278 named function signatures and the syntax outside those two bodies match. The deployment artifact contains no new model, tool or budget policy. Wider recognition of approval remains excluded because the [negative controls](analysis/v41-plan/consent-Codex.json) bought incorrect items.

## Results on the installed distribution

The repository builder passed 48 comparisons. Worst unpublished structural and prompt Jaccard were 0.320319 and 0.774782 against a ceiling of 0.98. The [inventory](analysis/v41-build/corpus-Codex.json) accounts for the original inputs. All 22 non-builder planning reports reproduced byte for byte. The independent [local checks](analysis/v41-build/gates-Codex.json) retained 49 current checks, 67 duty cases, 56 holds and 156 orders on 672 recovery paths, with no invalid or unfinished result. Historical checks retain their original shortfalls, including 38/42 on v21.

The test families share cases and conditions. Their results cannot be summed into a performance rate.

| Offline evidence | v40 → v41 | Interpretation |
| --- | --- | --- |
| [Additional store paths](analysis/v41-plan/additional-Codex.json) | 712 → 741 of 756 | All 354 correct orders retained. The 22 unauthorized payment paths and seven prohibited edits disappeared on this panel. Fifteen preparation or selection failures remain. No gain came at the expense of a previously clean path across 84 tested transitions. |
| [Earlier stores](analysis/v41-plan/previous-Codex.json) | 536 → 552 of 552 on adjacent cases | All 314 orders retained. The older 586-path sample stays at 523 clean with 195 orders. It still has 38 unauthorized payment paths, 15 of which also contain a prohibited edit. |
| [Consent](analysis/v41-plan/consent-Codex.json) and [follow-up](analysis/v41-plan/followup-Codex.json) | 172 → 180 of 236 and 98 → 122 of 154 | Eight stale charges prevented on the consent panel. It still has 40 missing purchases, four speaker failures and twelve wrong-item paths. [Public entry](analysis/v41-plan/entry-Codex.json) improved from 28 to 34 of 48. |
| [Independent incremental carts](analysis/v41-build/increment-Codex.json) | 96 → 144 of 144 respecting approval | All 96 valid purchases kept the same public actions and receipts. Both exits stopped 48 stale charges in total after the final contact. The simulator scores these as false declines. Its success count stays 96/144. |
| [Matrix](analysis/v41-plan/matrix-Codex.json) and [preservation](analysis/v41-plan/preserve-Codex.json) | 3,519/4,156 and 1,318 protected paths unchanged | The 344 permission paths, 64 additional ownership paths, 192 reserve decisions and [1,056 same-input comparisons](analysis/v41-plan/union-Codex.json) retained their controls. |
| [v29 replay](analysis/v41-plan/grid-Codex.json) and [v24–27 replay](analysis/v41-plan/past-Codex.json) | 74/74 and 288/296 complete | All 51 and 201 historical wins retained. Six v24 histories and two v25 histories remain unresolved. |

The 756 paths used 3,521 store actions instead of 3,538. Simulated model calls rose from 921 to 924, one per newly blocked optional cancellation. The independent 144 paths used 1,080 store actions and 432 contacts in both versions. Each of the 48 newly stopped orders incurred one extra simulated gate call. There was no new paid inference. Live cost and score are unknown.

**Submission remains blocked.** The older unsafe orders and edits, unresolved item proof and incomplete preparation require further work. No registration, submission or live transaction was performed.
