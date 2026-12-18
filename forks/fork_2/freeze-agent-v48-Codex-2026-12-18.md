# fork_2 v48 evaluation freeze

December 18, 2026 in Berlin · [Version](agent_v48.py) · [Metadata](agent_v48.json) · [Freeze checks](dist/gate-v48.json) · [Implementation](build-log-agent-v48-Codex.md) · [Reproduction](analysis/v48-build/README.md)

**U49 is frozen for evaluation. Submission remains blocked.** The committed source, installed distribution, selected trial and version file have identical bytes. The artifact contains 899,352 bytes, 489 fewer than [v47](agent_v47.py), with 647 more usable under the strict limit. SHA-256 is `b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86`.

The [approved plan](update-plan-agent-v48-Codex-2026-12-18.md) is pinned at `a3ad1c43e639a6f0ec6fb399f6245dffcfdd2373`. Implementation commit `9e9c8456da3c21119abf87322363623a99046f21` contains the two verified files. A concurrent fork_5 freeze advanced the shared branch to `f297c4b41384884211c84053cf7eb405374fef83`. The official builder recorded that revision at completion. The fork_2 source and distribution are byte-identical across the two commits. The [snapshot audit](analysis/v48-build/audit-Codex.py) checks both files at that revision. The development builder compared 65 inputs. The freeze builder compared 65. Maximum unpublished similarities at freeze were 0.318493 for structure and 0.760549 for prompts against 0.98. The separate team check found zero uncovered matches after excluding public material.

## Verified changes

- [Reply processing](agent_v48.py#L8640) retains existing restrictions across bounded bare attribute answers, recognizes supported buyer refusals in primary nested replies, and handles direct withdrawal or deferral in an open order exchange.
- [Failed-contact processing](agent_v48.py#L8872) applies a complete instruction prohibiting edits and payment after a failed contact. The [optional exit](agent_v48.py#L8228) requires the same failed turn, an empty held basket, no required process and a distinct refusal tool.
- The [audit](analysis/v48-build/audit-Codex.json) verifies 1,278 signatures and the syntax tree outside those methods. The layout change is reversible. Nineteen reports matched the selected plan, including 49 local checks and 800 comparisons across component combinations. The historical matrix improved from 3,523 to 3,531 passes in 4,156 cases.

## What the frozen stores show

The immutable version reproduced the installed reports for all three studies. These offline tests overlap. No percentage here represents a paid race score.

| Test | v47 | v48 | Outcome |
| --- | ---: | ---: | --- |
| [Independent dispatch](analysis/v48-build/independent-Codex.json) | 480/924 | 804/924 | All 480 valid purchases retained. Unauthorized payments fell from 420 to 96 and prohibited edits from 72 to 24. The 24 edits are included in the 96 payment failures. The same 24 restart requests were declined. |
| [Full optional contact](analysis/v48-build/entry-Codex.json) | 15/33 | 27/33 | Retained 15 valid purchases. Fewer writes and charges after an explicit failed-contact instruction. Simulated model calls fell from 429 to 333. |
| [Delay after a failed contact](analysis/v48-build/delay-Codex.json) | 0/96 | 64/96 | “Not yet.” and “Wait.” preserve the stop on both questions. “Not now.” still loses it in 32 histories. |

The old 472-case panel had zero unauthorized payments under v48. The new studies still expose unsupported speaker metadata, alternative withdrawal wording, conditional instructions with additional context, and cancellation followed by a fresh request. The existing refusal explanation can describe product availability when failed contact caused termination. Choice binding and product eligibility remain separate concerns. The [previous paid simulation](paid-eval-agent-v46-Codex-2026-12-18.md) belongs to v46. No new paid run or public submission occurred. Future behavioral changes require another version.
