# fork_2 v48 implementation log

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v48-Codex-2026-12-18.md) · [Verification guide](analysis/v48-build/README.md) · [Installed audit](analysis/v48-build/audit-Codex.json)

**U49 implements the selected `btvf` source at plan revision `a3ad1c43e639a6f0ec6fb399f6245dffcfdd2373`.** The working and distributed sources both contain 899,352 bytes, 489 fewer than [v47](agent_v47.py). The strict size limit leaves 647 usable bytes. SHA-256 is `b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86`.

## Implementation

The [scope verification](analysis/v48-build/audit-Codex.py) checks exactly 1,000 reversible spacing changes on simple assignments against v47. Tokens, syntax, nested bytecode, exception tables and executed line numbers agree before the behavior changes. Source columns can shift. All 1,278 signatures and the syntax tree outside `Interview.note_reply` and `Interview.finish_ask` remain unchanged.

| Cumulative bytes | Change |
| ---: | --- |
| 897,841 | Recover 2,000 bytes by the verified layout change. |
| 898,043 | Preserve a prior hold, stop or price term across a short direct attribute value. Exclude payment, assent and amendment language from the added form. |
| 898,349 | Recognize supported buyer role, sender and author forms on a primary nested denial. Limit new outer fields and preserve checks for third parties and failed contacts. |
| 898,607 | Apply a payment hold on direct withdrawal or deferral in an open order exchange. Preserve subsequent genuine authorization. |
| 899,352 | For a complete request that explicitly forbids changes and payment after contact failure, set a stop and retain the turn number. On the same failed optional turn, with no process, no held basket and a distinct refusal tool, use the existing refusal path before further interpretation. |

No change was made to opening parsing, payment calculations, model selection, product eligibility, approval duties, cart revision or restart policy. The [selected plan's fixtures](analysis/v48-plan/README.md) retain both the gains and the known limitations. The [new tests](analysis/v48-build/README.md) independently cover the installed behavior.

## Verification and release

- The [development builder](analysis/v48-build/development-Codex.json) passed 65 comparisons. The [inventory check](analysis/v48-build/corpus-Codex.json) preserves coverage of the planned inputs through immutable copies where another fork's distribution advanced. Maximum unpublished similarities are 0.318493 structurally and 0.760549 for prompts. The [local gates](analysis/v48-build/gates-Codex.json) pass 49 checks with zero uncovered team matches.
- Nineteen reports reproduced exactly. The 25 panel groups cover 800 additions of one component, with no new error or loss of a successful path. The historical matrix gained eight passes, reaching 3,531 of 4,156. Replays retained 252 wins and zero changed model requests, with 362 complete histories out of 370. The remaining eight are incomplete. The 540 product and 292 checkout controls remain unchanged.
- The [independent store](analysis/v48-build/independent-Codex.json) improved from 480 to 804 clean histories out of 924. The [entry paths](analysis/v48-build/entry-Codex.json) improved from 15 to 27 of 33. The [deferral comparison](analysis/v48-build/delay-Codex.json) confirms a stop can be lost on “Not now.” following a failed contact. Other limitations include unknown speakers, unsupported withdrawal or contingency wording and a cancelled order followed by a fresh request.
- **Evaluation only.** No new paid run or public submission was performed. Repeated variants are controlled tests. Their pass rates cannot be interpreted as main-race scores.
