# fork_4 v38 · implementation and freeze evidence

December 19, 2026 · [approved scope](../../update-plan-agent-v38-2026-12-19.md) · [replay](replay.md) · [verified manifest](out/verified.json)

Source commit `94b48b185450ad6ddb77adb2c33759be8ec55ddc` implements only PO from plan `a3d833caae0c98317c1f7105a144416fe93cea94`. Source and distribution match the planned SHA-256 `84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143` at 899,856 bytes, 143 usable below the strict ceiling. All 33 previous archives and their records remain unchanged. The installation checks the complete syntax tree outside [CartGate.same_variant](../../agent.py#L10638).

The old rejection is negative evidence about one line. When the basket has no selected options and both prices are positive finite numbers under the declared `price` key, compare a temporary copy using the old price. Leave the live product, totals, stock, approval identity and payment machinery intact. Any selected option keeps the old comparison. Revert this function to v37 on a new veto against a legitimate item, additional unsupported order, unexplained cost regression or lost legitimate completion.

## Physical checks

Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) has 191 jobs covering 146 families with 18,328 overlapping observations, 34 inherited comparisons and 11 controls. [Source controls](out/controls-source.json) and [distribution controls](out/controls-distribution.json) include separate static checks with zero unexplained matches. The inherited checks retain their original reference exceptions. A matched reference does not mean every old fixture passed its earliest strict snapshot.

| Independent loads on each path | Observations and limits |
| --- | --- |
| [Price and cart](out/extra-source-cross.json), [order](out/extra-source-ORDERS.json), [options](out/extra-source-edge.json), [price types](out/extra-source-TYPES.json) | Reproduced [660 paired cases](../v38-plan/out/cross-PO.json) including 222 retained valid purchases and 36 fewer rejected copies ordered. Across these cases contacts fell by 30 and steps rose by 30. No new purchase. |
| [Catalogue](out/extra-source-GRID.json), [sequential](out/extra-source-CHAIN.json), [repeats](out/extra-source-REPEAT.json) | 58 established correct orders and 12 old errors remain. On the separate 180-case schedule 14 fewer copies, all 60 correct and 46 configured orders preserved. All 72 restorations preserved, 24 residual post-movement repeats ordered. |
| [End pressure](out/extra-source-TAILS.json), [grouped reads](out/extra-source-GROUPS.json), [corrections](out/extra-source-FRESHPO.json) | Each price direction retains 63 valid orders. Of 63 prevented bad orders, 42 end in a decline and 21 remain open under mandatory reply pressure. Never convert delivery alone into an answer. |
| [Allocation](out/extra-source-SPECIFICT.json), [race fixtures](out/extra-source-RACE.json), [shapes](out/extra-source-SHAPES.json), [payments](out/extra-source-FINISH.json), [notices](out/extra-source-NOTICES.json) | Earlier evidence reproduced under the physical hash. Allocation reconstructs all 10,016 pass masks using the original reference. Results overlap and are not estimates of a race score. |

The initial distribution run of the 153-row inherited challenge returned `accbe253f5d3e034ea61758d89cd8e355b9a9e0f497220465ff6ab20028eed0d`. The runner preserved only its digest. An unchanged isolated rerun reproduced the expected `c0283c5931f2393bd8f5510c3770791416227c189522bff3cbcfd3cc77c02e05`. Three additional complete repetitions on [source](out/stability-source.json) and three on [distribution](out/stability-distribution.json) agree on the full record, transmitted actions, model requests and outcomes. No expected data changed. The cause of the one transient mismatch is unresolved. Preserve row-level evidence on any recurrence. This limits confidence in reproducibility under concurrent load.

## Fresh cases

The [source](out/fresh-source.json) and [distribution](out/fresh-distribution.json) runs each contain 570 comparisons against v37. They start from seeded roles and route customer calls through ordinary, translated and opaque names. They test execution after role assignment. They do not measure free-form discovery of tool names. Each run crosses one or three lines including service-labelled items, both price directions, exact and copied variants, three cart option states, cancellation, stale approval, post-gate currency, fee and stock changes, last-step obligations, shared ownership and missing evidence. The ownership and missing-detail cases inject internal state. Action hashes, totals, options and line owners are compared, and the fixture responds independently to each actual call after divergence.

* Twelve ordinary copies stopped, all twelve ordinary requested changes retained. No added purchase or changed configured trace. The stock mutation prevents six more initial copy purchases. In the baseline some temporary stock changes are resolved by fresh detail. Do not equate an injected cache value with permanent unavailability.
* Shared owners (6), missing nested detail (12) and a different declared amount field (12) still let the copies through. Even when the original price comparison is safe, missing ownership or missing facts can make its result inconclusive. The last-step cases remain open. No broadening of the veto was authorized.

## Limits

The [common build](out/gate.json) passed against 454 peers. Highest unpublished structural and prompt similarities were 0.406250 and 0.756477. Simulated cost for 36 cases was 294 requests and USD 0.0441. Source median CPU and elapsed deltas were +0.1528 and +0.5435 ms, distribution −0.0086 and +4.1002 ms. Separate limit medians were −7.9648 and +4.8084 ms. No review flag fired. Timings under load cannot establish a speedup.

A second common build must verify the committed files before freezing. Release remains on hold. No paid run, practice run, registration or submission.
