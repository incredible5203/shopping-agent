# Fork 2 v38 development build

December 18, 2026 in Berlin · [Accepted plan](update-plan-agent-v38-Codex-2026-12-18.md) · [Verification](analysis/v38-build/README.md) · [Official build](analysis/v38-build/build-Codex.json) · [Audit](analysis/v38-build/audit-Codex.json)

**Built for evaluation. Submission remains blocked by reproducible unauthorized payment and edit paths.** The fallback is [v37](agent_v37.py) at `8207e80ba`. No new paid evaluation, registration or submission was run.

The working source, distribution and `qemw` trial generated from the [approved manifest](analysis/v38-plan/sources-Codex.json) at `8a20886e4` match byte for byte. SHA-256 is `add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1`. The 799-byte increase brings v38 to 899,739 bytes. The strict limit permits 260 more. The syntax tree outside the two named method bodies and all 1,282 signatures are unchanged.

## Changes in the working source

| Change | Location | Boundary |
|---|---|---|
| Q, +560 bytes | [Interview.note_reply](agent.py#L8759) | Preserve the prior hold or stop on a supported packaging attribute question and short affirmative without a live term or order event. A question asking to charge the buyer's card stays eligible for a real grant. |
| E, +182 bytes | [Interview.note_reply](agent.py#L8760) | After an order event and cancellation, keep the existing edit stop on a delivered direct short affirmative to the order topic. Keep the prior full renewal and payment-only checks. |
| M, +57 bytes | [Interview.offer_choices](agent.py#L8020) | Extend the existing physical material test by eight wood names. Preserve the fresh displayed match, owner, prior mandate, price term and applicable evidence turn. |
| W, zero bytes | [Interview.note_reply](agent.py#L8734) | Extend the preference prefix to eight words before the existing personal payment clause. Retain the delivery, scope, edit restriction and outstanding choice conditions. |

The broad packaging matcher, unconditional retention, automatic adoption of a changed cart and combined permission experiment were excluded. No new tool operation, model call site, persistent state or price computation was added.

## Results

The local builder passed 40 comparisons. Its report matched the isolated run apart from the output path. The two manifests and remaining 32 reports reproduced the plan. The 4,156-path comparison remains 3,519 correct with the same 637 failures as v37. On the five original stores, results improved from 564 to 598 correct out of 598. On the additional planning cases, results improved from 321 to 459 out of 558. Prior recordings completed 74/74 for v29 and 288/296 for v24–v27 with the same eight mismatches.

The [new store checks](analysis/v38-build/stores-Codex.json) improved from 283 to 425 out of 484. The [consecutive questions](analysis/v38-build/sequence-Codex.json) improved from 30 to 60 out of 70. All 160 and 26 previously correct orders were retained respectively. Six corrected public replies used 18 extra scripted model requests in total. Previously correct public traces and contact histories remained unchanged across all tested combinations.

In the 484 cases, 47 paths charged without authorization and seven had prohibited edits. Three did both. In the 70 consecutive questions, ten charged without authorization, including two with prohibited edits. These are separate local comparisons. They include repeated routes and do not estimate live safety, cost or performance.
