# fork_4 after v68 · What can change without losing a valid purchase?

December 21, 2026 · [Frozen control](../../agent_v68.json) · [Decision and implementation gates](../../update-plan-agent-v69-2026-12-21.md) · [Programs](replay.md) · [Verified reports](out/verified.json)

## Scope and finding

The v68 implementation and distribution at `ed01e71a11fc3ad98094a97da23d147359bf548e` match the 899,991-byte archive, SHA-256 `dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce`. The [build record](../v68-build/README.md) separates reliable changes to the outgoing payment request from the cases whose terminal response remained unconfirmed. This study uses deterministic local readers and mock stores. All test inputs are development data after review. The anonymous product names and properties below are fixtures. The study makes no estimate of the frequency of any error in a live game.

**The first incorrect decision depends on where information was lost.** An answer can already lack the affected bound when the model gives it to the code. A correctly identified bound can then be overwritten by code. A notice can be silently discarded before interpretation. Finally, a perfectly parsed repeat can remove a different active condition. A blanket preference for either the model or the existing rule fails on the controls.

## Buyer answers, notices and repeat decisions

The [independent paired records](out/extra.json) compare v67, v68, the v68 distribution and disposable AC. All produce the same entire record digest. Calls exercise finish_ask with a scripted hear result or the actual notice methods with a scripted note result. Extra judges are disabled so that the first changing writer can be identified. No real model was graded.

| First point where the intended meaning is lost | Evidence and preserved cases | Consequence |
| --- | --- | --- |
| [wordy_values and loose_lines](../../agent_v68.py#L3348) before the note reader | A four-word list message and a five-word nested message never call the reader. A five-word flat string and a six-word nested control reach it. | Missing intake cannot be fixed by improving a prompt. An unrestricted shorter-text scan would also admit descriptions, old receipts and errors. |
| [finish_ask](../../agent_v68.py#L7133) through [he_drop_map](../../agent_v68.py#L13249) and [hr_take_changes](../../agent_v68.py#L13755) | A property-only proposal loses both width bounds on a request to drop only the minimum or the maximum. A full waiver succeeds. In a separate case a reply explicitly assigns a 30 W maximum to the lamp and leaves the fan unchanged. The incomplete reader result leaves the lamp limit out. | The downstream consumer cannot resolve the omitted scope from the property alone. Preserve the source clause and owner through a proposed change. |
| [check_heard](../../agent_v68.py#L7435) → [_reply_limit](../../agent_v68.py#L864) → _limits_said | The fixed reader supplies a kettle maximum of 2 L and a pitcher minimum of 2 L. Only the pitcher clause contains the recognized firm comparator. The amount and unit match both. The correction writes a kettle minimum. Depth at most 20 cm becomes depth at least 20 cm because width needs a 20 cm minimum. On a lamp, the same correction repairs a bad reading. | The first wrong value is written before normalization and ranking. Correct numerical equivalence cannot identify whose requirement was stated. |
| [change_needs](../../agent_v68.py#L3818) in both [observe](../../agent_v68.py#L3770) and [hr_carry_notes](../../agent_v68.py#L16376) | A second equivalent withdrawal loses a cooler minimum of 21 cm after a replacement. A second washability waiver erases a matte finish. The supplied target is correct. The exact-text repeat control retains the live list. | The exact target is absent from the live set. The first same-property sibling is chosen. A valid completion may now violate an independent need. |

The intended live list is correct on 6/11 question sequences and 4/8 notice sequences. All 19 preserve the expected state of the other product, including three intentional edits and 16 unchanged controls. The 19 include successful and harmful corrections. These counts describe the scripted list after each step.

### A repeated number is insufficient evidence

[Fourteen additional controls](out/limits.json) include one shared direction, independent directions, repeated confirmations, two axes, different units and references. All four source inputs agree per intervention. The analyst fixes both correct and mistaken reader proposals. The target is the complete list, evaluated with the same reader on each arm.

| How a comparator is applied | Earlier 19 | Additional 14 | Gained / lost vs v68 across 33 |
| --- | ---: | ---: | ---: |
| v68 | 10 | 10 | 0 / 0 |
| Suppress the override when an amount and unit appear more than once | 12 | 6 | 3 / 5 |
| Disable the override | 11 | 6 | 4 / 7 |

The first alternative adds 65 bytes and fixes both observed collisions. It loses legitimate repairs when the same bound applies to multiple items or dimensions, including repeated confirmations. One explicit mention can also supply both a minimum and a maximum by reference. Withholding correction loses the lamp repair and a different-unit case. Keep the beneficial repair under review with actor, item, property, direction and evidence span. Neither intervention qualifies.

### Why simple deduplication also fails

[Seven variants](out/probe.json) take 13 retained and 21 additional sequences through both notice routes. A case must preserve the correct live list after **each** event. The two paths are paired observations. Versions, reader calls, queued changes, dropped entries, secondary name and wish handling, budget, cheap-search state and joined proposal traces are inspectable. A, B and C below denote event order only in the four-event example.

| Trial | Bytes | Earlier 13 | Extra 21 | Interpretation |
| --- | ---: | ---: | ---: | --- |
| v68 | 899,991 | 7 | 7 | Current first-sibling fallback |
| clean | 899,947 | 7 | 7 | Remove the unused local set only |
| Z0 / Z | 900,034 / 899,990 | 8 | 7 | Avoid one duplicate write when there are no live requirements and the only dropped entry matches, alone / with clean |
| K | 900,390 | 12 | 16 | Numeric property, direction, number spelling and selected unit aliases |
| P | 900,607 | 12 | 16 | Also normalize decimal zeroes, retain uncertain fallback and report effective drops |
| R | 900,903 | 13 | 15 | Also re-enable some earlier wording after restoration |

**Counterexample.** Withdraw the 12 cm ceiling, then repeat the same withdrawal in different words. The duplicate entry survives one restoration under v68. Z fixes that history and stops the 15 cm proposal on restoration while retaining the 8 cm proposal. A [fourth genuine withdrawal](out/counter.json) using either previous wording receives zero reader calls because the line is in heard. Z now suppresses the valid 15 cm proposal. A new phrasing reaches the reader and restores it. Both routes reproduce this. A delayed copy and a genuine new withdrawal can produce identical observations. A fix that always reopens the prior text enables the opposite error. The two oracle interpretations cannot be inferred from identical evidence.

K loses restorations expressed as 12.0 cm, 0.12 m, 120 mm and aliases. P retains some of these through the older fallback and can still erase an independent clause. A misread lower-bound withdrawal fails under both P and R. The broader variants lose recovered name and wish evidence. A valid 8 cm immediate model-wrapper proposal also disappears. A 3 cm proposal can be stopped while still losing a valid 8 cm one. The joined fixture uses scripted product and permission facts. A buy in its trace is a request at a double, never proof of a successful order. The property-only question route stays at 2/4. These effects block every ledger variant tested.

## Catalog changes, ranking and proof

[The 173 comparisons](out/size.json) verify canonical labels, word splitting, unit handling, recognized listing labels and complete reference text. The generic singularizer changes 65. In [50 additional records](out/band.json), eight singular and plural unit pairs cross one and two owners with scalar, rows-only and full observations. A scalar inside a label fails when the listing needs the exact band. Each state is read twice through ledger, source-scoped ledger and evidence_lines. The rows-only state is injected. The two same-ID replacements use real absorb calls. The deliberately wrong generic helper changes 26/50 including both replacements. A, C and AC preserve all 50.

**A stale negative and a stale positive.** [absorb](../../agent_v68.py#L3028) updates the row, the full details and rows_rev. [he_band_label](../../agent_v68.py#L13398) uses the need and the lengths of those two collections. The lengths do not change when a detail changes from 2 inches to the literal 1–3 inch label. A previous miss remains. The reverse sequence keeps the old assertion that only that label counts. The problem survives in [ref_note](../../agent_v68.py#L13426), [ledger consumers](../../agent_v68.py#L2859) and [he_band_evidence](../../agent_v68.py#L13454). The words cached by [he_store_words](../../agent_v68.py#L13273) likewise retain an old generic word after an in-place replacement. That result feeds he_drop_names, unit matching and property attribution.

[The 32-case freshness study](out/cache.json) crosses one or two requested items, another listing in the same or a different department, four value sequences and warm versus cold lookup. By design, the contract applies label conventions only within a department. All actual ledger and evidence reads run without model calls. Under that explicit oracle, v68 and AC get 20/32. Clearing the band memo on an existing ID update (I, AI, CI and ACI) agrees with fresh lookup but scores only 24/32. Six gains coexist with two new false failures. A new range label on a different department can now mark a 2-inch tray wrong. An unrelated listing can be in the catalog even if the shopper requested only one item. The old stale result hid some of these conflicts. ACI is 899,825 bytes. ACW resets only the generic words and ACIW resets both. The new word replaces the old one in the controlled vocabulary example. No accurate withdrawal or final order follows from that fact alone. Keep both out pending an owner-aware proof. Changing the cache key to rows_rev alone would retain obsolete entries and would not cover every writer.

In the [six retained rank probes](out/field.json), prior visibility and a good title can still leave the decisive listing outside two detail slots. The [full rank record](../v68-race60/out/rank.json) covers one witness in six at two slots. Title promotion still covers one and loses three control witnesses. Combining promotion with a third slot covers four, spends six additional IDs and loses one control. The [question comparison](../v68-race60/out/questions.json) gains two hidden facts and loses two. None of these probes demonstrates a successful transaction. Keep a recall failure, an inspection failure and an incorrect interpretation of already read detail separate.

## Final errors, delivery and payment

[The 78 full checkout runs per arm](out/checkout.json) include repeated sends, earlier fees, changing sellers and stock, quoted totals, explicit permitted retries, replays, malformed clocks and rejected acknowledgements. v68, A, C and AC reproduce all recorded transmissions, shopper messages, terminal status and 750 simulated calls. E, AE, CE and ACE skip the last observation on a directly numbered, unfinished, two-key error result at an exhausted step budget with matching counters. They remove seven model calls and change no visible action here. The nine-step errors still require interpretation. E alone exceeds the cap. ACE fits at 899,989.

[Independent mixed baskets](ending.md) refute that optimization. Across 22 episodes each with a towel and flask, E and ACE skip 11 note reads and lose four internal summaries, two fees and two stock withdrawals. At 26 USD the long error still has the fee in the return string but the 200-character forced-exit trace lacks it. With one spare step the broader alternative sends two purchases for an unavailable flask on separate and shared tools. The resulting two extra reported completions are unsafe. Both the obligation to contact before exiting and the short-budget block are exercised. [Raw summary](out/ending.json). Keep observation active. The payment and acknowledgement policy must account for both what happened and what remains legal.

[The physical v68 failures](../v68-build/README.md#independent-observations-and-release-limits) persist. Repeated Boolean ordinals, malformed receipts, replays, unknown outcomes and unresolved fees require one financial review. [Joint permission and receipt](../v68-build/out/joint-source.json) tests prevent an earlier consent veto from being mislabeled as payment recovery. Actions and finish flags must be evaluated separately. Later answers cannot repair a changed stock, merchant, quantity, eligibility or charge without evidence about the change.

## Scope of the selected candidate

A and C are independent. In addition to the panels above the three candidate hashes reproduce [nine financial and authorization panels](out/verified.json), 1,608 rows per arm and 6,912 grammar decisions. The writer compares each complete object against both v68 paths before saving compact digests. The 108-case policy sets overlap. The discarded B alternative merges earlier payment and stock-loss branches and saves 119 bytes. The local 81 branch cases have zero changes, but a deliberately wrong conjunction changes 54. This experiment isolates predicate order and exceptions. No additional space from that payment path is needed for the selected work.

All studies stop at their stated measurement boundary. Correlated records cannot be added into a success total. A neutral replay of a failed decision measures isolation. It confers no release credit. The [plan](../../update-plan-agent-v69-2026-12-21.md) specifies how to test proposed behavioral repairs before another implementation.
