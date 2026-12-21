# fork_2 v96 implementation record

21 December 2026 in Berlin · [Decision](update-plan-agent-v96-Codex-2026-12-21.md) · [Verification](analysis/v96-build/README.md) · [Results](analysis/v96-build/validation-Codex.json)

The independent build matches `terms96` at 899,480 bytes with 519 usable bytes left. Aliasing 570 built-in calls recovers 3,975 bytes before adding the behavior. Existing decorators remain on the same methods.

* `Interview.note_reply` keeps a request for the total, free delivery and the applicable spending limit separate. A later approval does not prove that the correct amount was communicated. A delivered, exact message binds the request to `approval_context()`. An explicit waiver releases only its named obligation.
* `Ending.checkout_observed` binds delivery evidence to a verified read. `purchase_hold` requires current matching receipt identity or a revalidated raw view and one supported integer zero. An address or a zero handling fee cannot prove free shipment. Other charges remain in the total.
* `condition_hold` and `finish` limit early refusal to the current blocked action after contacts are exhausted and pending work is checked. `Runtime.act`, `turns`, `block_reason` and `quiet` forward a matching current veto to the existing single-proposal recovery path.

| Local study | v95 correct | v96 correct | What still fails |
|---|---:|---:|---|
| 22 primary panels | 32,724 / 34,640 | 33,076 / 34,640 | 1,284 prohibited payments, 464 prohibited edits and 144 missed purchases. Flags overlap. |
| Conditional shipping and disclosure | 296 / 576 | 552 / 576 | 24 tracking discrepancies including 12 unfinished |
| New phrasings and changing amounts | 488 / 1,216 | 1,192 / 1,216 | 24 tracking discrepancies including 12 unfinished |
| Further paraphrases and legitimate releases | 384 / 512 | 512 / 512 | Complete on these contracts |
| Thresholds and actors | 320 / 768 | 768 / 768 | Complete on these contracts |
| Fee identity and waivers | 320 / 704 | 704 / 704 | Complete on these contracts |
| Trail lighting | 792 / 848 | 792 / 848 | 48 missed withdrawals and eight changed-stock cases |
| Outdoor | 216 / 256 | 216 / 256 | Eight charges, 32 misses. Six fewer requests and ten fewer misleading reasons |
| Cards | 33 / 34 | 33 / 34 | One miss. Three fewer requests and three fewer misleading reasons |

The 352 primary gains are 112 each in `between` and `conditions`, 64 each in `replies` and `nursery`. All 10,528 correct sales remain correct. No primary row loses a correct outcome, adds an error, a store step, a model request or a contact. Internal proposals increase from 212,037 to 212,093 with 167,560 physical steps in both versions. The five conditional groups contain no prohibited payment under the supplied contracts. Inputs overlap between studies.

Three schedules of 1,097 visits each gave identical observations. Median paired CPU increased by 0.121 ms. Local wall p95 moved from 74.254 to 75.921 ms under concurrent load. The 49 current checks, 23 simulator scenarios, 71 comparisons, 13 historical results and 470 matched trace events passed their respective comparisons. Playback preserves 51 successful episodes in 74 with 1,392 matching requests. Five older groups remain at 38/42 with a failing exit, 1/4, 3/4, 15/25 and 5/7.

**Evaluation only.** Cart authority, quantity reconciliation, unrecognized language and recoverable stock changes remain open. No live purchase, submission or paid model call was made.
