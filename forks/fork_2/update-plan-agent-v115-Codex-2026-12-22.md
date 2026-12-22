# Train v115 implementation decision

22 December 2026 in Berlin · [Frozen v114](freeze-agent-v114-Codex-2026-12-22.md) · [Failure analysis](analysis/v115-plan/review-Codex.md) · [Experiments and rollback](analysis/v115-plan/design-Codex.md) · [Every focused case](analysis/v115-plan/coverage-Codex.tsv) · [Verification](analysis/v115-plan/README-Codex.md)

**Approve the `letter` trial for the next local build.** The current version remains frozen v114 at commit `a7aec0ba56cad89201057f26e8dfa0e46432e1b2`. The [manifest](analysis/v115-plan/decision-Codex.json) pins the next source at 899,953 bytes, SHA-256 `6e33ce677b328e783128ff6802966fc9556bd0298ca18e69a22a23b1293502da`. The budget permits another 46 bytes. There is no submission or paid evaluation in this decision.

## Approved changes in order

1. Inside [Interview.note_reply](agent_v114.py#L7923), factor the original buyer, prompt and unscheduled-order checks. Preserve actor and delivery checks for the current turn. Verify exact equality on the factoring-only arm.
2. Keep the waiver on the same cart revision for an explicit new replacement that requires waiting. A question about delivery, an interruption or an earlier grant cannot turn a new wait into payment permission. Keep the matching grant and declared-text handling together, including the additional one-reply inscription wording. Preserve the existing one-to-three count, delivered buyer requirement and later genuine cancellation.
3. While a replacement is on hold, recognize a full quoted statement from a supported buyer reply, including punctuation, repeated reports and the tested quotation marks. Preserve the existing price and advance the hold. Do not grant positive authority from a quotation, waiver, inferred intent or cart revision.
4. Materialize the exact [trial](analysis/v115-plan/trials-Codex.py) from the frozen source, reverse the edit and compare the entire syntax tree outside the reply method. Rebuild the [variable inventory](analysis/v115-plan/decision/variables-Codex.tsv.xz) on both the working and distributed source. Reject an unmatched use or unexplained state or call difference. Undo the quote edit separately if needed. Revert the waiver and literal edits as one unit. Repeat all gates after any change.

## Evidence required again on the installed bytes

| Gate | Frozen v114 | Selected local prototype | Required behavior |
|---|---:|---:|---|
| Foil and ceramic stores | 512 / 872 | 736 / 872 | Reproduce 208 prevented payments and 16 recovered buys. Retain all 512 successes. Eight charges, 112 edits and 16 misses remain. |
| Additional ceramic challenge | 152 / 320 | 264 / 320 | Reproduce 104 prevented payments and eight recovered buys. Eight charges, 32 edits and 16 misses remain. |
| Revisions | 3,040 / 3,080 | 3,040 / 3,080 | Match all three orders, including 40 misses. No new charge, changed item or changed seller effect. |
| Scheduled restrictions and approval | 118 / 152 and 292 / 376 | Same | No broader approval rule. Preserve every individual result and resource count. |
| Cart, seller and historical panels | [Frozen evidence](analysis/v114-build/history-Codex.json) | [Trial evidence](analysis/v115-plan/decision/history-Codex.json) | Match openings, partial views, quote probes, seller observations, quantity pairs, chronological protections and ending behavior. Review each old failure. |
| Build and independent checks | 172 peers, 190 team comparisons, 49/49 current | Same | Run the common builder and independent checks again. Require fewer than 900,000 bytes, zero unresolved static findings, unchanged transport, comparable resources and no lost historical success. |

The focused result includes 88 visits with internal state differences alone. Every accepted cart write, cart content, contact, model observation, step and cost on these panels must remain unchanged. Preserve all earlier successes at each world, script and route, even if an aggregate improves. Reject new unauthorized edits, charges, wrong receipts, unfinished visits or unexplained extra calls. The old 3/4, 1/4, 5/7, 15/25 and 38/42 checks remain incomplete. The last returns exit code 1. This is eligibility for an evaluation build only.

## Deferred decisions

* **Protect independent restrictions first.** [The scheduled experiments](analysis/v115-plan/duties-Codex.json) show 22 new unauthorized purchases from treating two payment imperatives as affirmative. Supplying the ceiling still leaves ten new charges. Carry buyer-only payment, delivery evidence, free shipping, strict ceilings and their withdrawal scopes separately through the final vote. Test the acknowledgment only after these conditions survive.
* **Keep cart and payment authority separate.** A broader cancellation pause reaches 832/872 but loses 96 survey-pole preparations, 48 chronological successes and 368 caption cases in distinct panels. These counts can overlap. Require independent actor and literal scope, an operation-specific veto and a separately verified restart. Restoring payment from earlier consent on preparation is unsafe.
* **Investigate the remaining unquoted reports and legitimate restarts independently.** Preserve both direct approval and explicit revocation. Test new actors, nonadjacent reports, fee changes, unknown tools and genuine edits between turns. Never use a product, seller or race identity as a condition.
* **Repair ownership and suitability independently of the reply method.** Stale adoption survives a category change. Recompute ownership against live evidence and test request-line recovery, pack size, seller proof and the first positive write. Require fresh and cached results to agree. Preserve the earlier safe reductions, removals and legitimate purchases.

The [detailed boundaries](analysis/v115-plan/design-Codex.md) give the tests, dependencies and rollback for each deferred proposal. These local verdicts provide no estimate of a live qualifying or main-race score.
