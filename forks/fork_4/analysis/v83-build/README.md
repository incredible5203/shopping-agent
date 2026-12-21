# fork_4 v83 · Choice deferral and reapproval

December 21, 2026 · [Approved decision](../../update-plan-agent-v83-2026-12-21.md) · [Verification](out/verified.json) · [Rebuild](replay.md) · [Choice and speech checks](properties.md) · [Field and caller tests](physical.md) · [Merchant checks](challenge.md)

In 360 new scripted store visits the agent avoided 96 mistaken purchases and retained all 140 supported orders. The changes cost 20 additional simulated model requests and no additional customer contacts. A held purchase earns the local safety outcome for that case. These probes cannot establish that ending the conversation was ideal or predict the next qualification score.

## Identity and change boundary

| Input | Commit or manifest | Bytes and SHA-256 |
| --- | --- | --- |
| [v82](../../agent_v82.py) | `73395748d20f7d65c6318ba558ae028209049623` | 899,999 · `c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef` |
| [TKRDWAG](../v83-plan/out/verified.json) | `4701737dbcaf84e3a0fbe4eb09f707d1d3f63c19` | 899,994 · `36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6` |
| [v83](../../agent_v83.py) | `4898cd879e8dae21c6542510bfe0342bf47c2d63` · [Distribution commit](../../agent_v83.json) | 899,994 · `36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6` |

Five bytes remain below the exclusive 900,000-byte ceiling. Both [source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass static checks against 216 local records with 200 distinct peer digests and zero unexplained matches. The [first shared gate](out/gate.json) and [independent archive gate](../../dist/gate-v83.json) compare 525 and 525 peers. Each session extracts its own comparison features, checks cached bytes against a per-session digest and recomputes changed inputs. A concurrent fork_2 freeze added a peer while the checks ran. Both local inventories were refreshed. A [supplemental comparison](out/supplement-v97.json) using the shared builder covers that exact archive, with structural Jaccard 0.247079 and prompt Jaccard 0.604218. Results apply to these inventories. Local checks do not guarantee platform acceptance.

Only [HrCore.deferred_offer](../../agent_v83.py#L16427) changes among 1,242 class methods. The complete file before that method and from [display_row](../../agent_v83.py#L16463) onward matches the previous archive. The first question still needs the product, color and amount. A follow-up still needs the preceding message number and the same SKU, title, color, price and currency. Assign the subject once after either check succeeds. Escape the lowercase title once after the subject check. Keep its original case for question matching. These two changes recover 192 bytes, of which the four categories of reply recognition use 187.

A reply such as “May we think it over?” or “Could I see a different design?” now preserves the unresolved choice. “We should decide next week” and “Can this wait until I get paid?” do the same. A quotation, delivery question or affirmative about the present item must not create that hold. The rule creates no authorization or financial constraint. A later approval and renewed refusal follow the existing duty checks. No change was made to prompts, inference settings, payment retries, question limits, stock requirements or termination.

## Measurements on each path

The [decision rerun](out/properties.json) compares 15 jobs and 16 results per physical path with the [pinned trial](../v83-plan/out/verified.json), including the five [locked controls](../v83-plan/out/locked.json). Both timing series are resampled. The panels overlap, so their counts remain separate.

| Panel | v82 → v83 | Preserved behavior and cost |
| --- | --- | --- |
| [87 conversations](out/voice-fresh.json) | 60 → 75 correct. 27 → 12 wrong purchases. | All 27 supported orders, 807 calls, 108 messages and 87 finishes. All 15 changes match the earlier [action predictions](../v83-plan/out/chosen.json). |
| [560 visits](../v83-plan/out/holdout.json) | 224 → 332 correct. 336 → 228 wrong purchases. | All 224 valid orders, 784 contacts and 560 finishes. Calls 5,080 → 5,104. [Earlier first differences](../v83-plan/out/entry.csv) separate 108 changed paths and 36 internal changes with the same transmitted actions. |
| [90 envelope cases](../v83-plan/out/envelopes.json) | 45 → 54 correct. 30 wrong purchases remain. | 39 supported orders, 852 calls and 108 contacts. |
| [360 new visits](out/decisions.json) | 140 → 236 correct. 220 → 124 wrong purchases. | 140 supported orders, 480 contacts and all 360 finishes. Calls 3,184 → 3,204. |
| [Speaker controls](out/fresh-stores-source.json) and [other path](out/fresh-stores-distribution.json) | 252/288 unchanged against [v82](out/fresh-stores-V.json). [Additional questions](out/endpoints.json) retain 84/96. | 120 and 24 valid orders. The latter includes six disputed labels for an affirmative after a period-ended modal question. |
| [Approval](out/pay-fresh.json), [ranking](out/rank-fresh.json), [state](out/state-transitions.json) and [merchants](out/challenge.json) | Original 48 approvals and 15 cached results, eight prior ranking wins, 45 owner states, 192 earlier merchant cases and 9,072 syntax combinations preserved. | Detailed checks include 1,582 nested cases, 480 edit-role cases, 390 payment contracts and 432 requirement revisions. |
| [Historical results](out/integrated-source.json) and [other path](out/integrated-distribution.json) | 540 individual histories in 18 worlds retain 331 orders, 88 justified refusals, 115 misses and six unfinished tasks. Grouped results retain 48 orders, 109 misses and six unfinished tasks. | Direct entry still returns 329 orders. Historical proposals and scripted continuations are development evidence. |

## Independent checks and limitations

The new panel uses a travel pillow, drill bit set, picture frame and pet blanket across four currencies and distinct tools. Eighteen sequences cover direct pauses, a design change, reapproval, a renewed hold, quoted speech, another listing, delivery timing and indirect or translated requests. Each runs in ordinary, classic, short, annotated and multi-seller views. The source runs in reverse order and the distribution in shuffled order. A sample is repeated within each run. The two files produce the same results.

All 96 improved traces match through the buyer's last message. The next transmitted action changes from a cart edit followed by purchase to an exit. Twenty-four other traces change an internal result while preserving all transmitted actions and model calls. Of the 360 visits, 28 add a call, eight save one and 324 keep the prior count. The 124 remaining wrong orders include 44 with extra seller text, 44 with a mixed seller and pack list, and 36 with alternative-stock requests, indirect questions or French hesitation in the three other modes.

The 32 direct state probes separate catalog checks from subject identity. Wrong product, repricing, a same-ending unrelated title, a skipped turn and a wrong follow-up leave the subject unchanged. A change to material alone or stock alone leaves the five-component identity unchanged. A pause can therefore survive such a revision. The stock probe bypasses the outer availability check. The mock acknowledgment cannot establish real inventory movement or settlement.

Financial and recovery risks remain. The [payment controls](../v83-plan/out/active-payment.json) include 153 unsupported second requests and 72 unfinished cases in 390. A second request does not prove a second charge. [Restoring a requirement](../v83-plan/out/reactivation.json) fails in 176 of 432 probes. The chosen rule preserves the earlier [monetary checks](../v83-plan/out/terms.json) with only 48 correct in 111. Changing financial entry or broadening accepted observation shapes remains outside this build.

## Audit trail

The [index](out/inventory.json) has 1,441 functions, 694 fields, 20,664 bindings, 5,374 field accesses, 6,124 receiver references and 5,853 possible calls. [State comparisons](out/paired.json) match 36 checks across the two actual paths. The field and dependency tables match v82 after accounting for source locations. In 13 [captured call sequences](out/reachability.json) the one-line shift moves 68 observations without changing event identity.

The [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 jobs. These include 146 direct records with 18,328 counted observations, 34 records rebuilt from pinned outcomes and 11 additional jobs. Each path covers 68 [earlier panels](out/panels-source.json), 1,692 matched records and 1,185 supplemental records. Interrupted workers were resumed using completed records from this build and the pinned inputs. The earlier hold75 equality test rejected the expected 60 to 75 change. Its revised check requires the previously pinned 15 rows, their exact actions, zero losses, the final digest and unchanged transfer and renewal evidence. Both paths passed that rerun. The verifier checks the full set and the source identities. Both [paired](out/clock-busy.json) and [repeat](out/clock-repeat.json) measurements must stay below the 20 ms review trigger, as must the [source](out/cpu-source.json) and [distribution](out/cpu-distribution.json) predicate comparisons. The largest positive median differences in the paired runs were 0.110 ms of CPU time and 0.322 ms of elapsed time after rounding up. These measurements exclude paid inference.

This is a local freeze. No paid evaluation, qualification, submission, pin or release was performed.
