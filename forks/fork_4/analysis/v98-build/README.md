# fork_4 v98 · Shared unit matching in linked product lists

22 December 2026 · [Decision](../../update-plan-agent-v98-2026-12-22.md) · [Frozen source](../../agent_v98.py) · [Record](../../agent_v98.json) · [Reproduction](replay.md) · [Verified inventory](out/verified.json)

**Local freeze only.** Source, distribution and archive are 899,838 bytes with SHA-256 `8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909`. The v97 reference at `a78bfd592f2f392ac26430feefdbfb281cb0c182` has 899,975 bytes and SHA-256 `55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2`. The decision at `43fdb299a4875fd76fe7ae182a13b8b453cbdcf9` and the implementation at `a16937758a9ec4e123b1353828ceb657178f8df4` match on the selected bytes. The change recovers 137 bytes and leaves 161 usable under the 900,000-byte ceiling.

## Mechanism and dependencies

[Chains.same_amounts](../../agent_v98.py#L8219) now supplies one serialized row to [other_forms](../../agent_v98.py#L8059) per amount in the request. The inner comparison has one owner. It still skips an identical spelling, checks `_same_amount`, preserves prefix and unit compatibility including the unknown branch, and appends ordered duplicates. The higher-level `link_spellings` adds expansions and deduplicates query strings in its own list. `link_order` and `rows_block` consume the pairs for sorting and display. `rows_note` still has its original exception fallback. No new caching, cart write, message, cancellation or order permission is introduced.

- [Physical execution](out/physical.json) covers 28 groups on each of the two paths. The selected arm reopens the requested file. An earlier historical harness tried to validate v97 as the working source. We rebound its version, bytes, original scan and artifact pins and reran all twelve historical groups on each path. The manifest contains the successful reruns. The model, tools and merchants are controlled local fixtures.
- [Complete inventory](out/graph.json), [function index](out/links.csv), [effective dispatch](out/dispatch.csv), [local calls](out/lexical.csv), [owner-qualified state](out/fields.csv), [other possible owners](out/other-receivers.csv) and [focused references](out/state.csv.xz) match across both files. The 80 classes, 1,441 named definitions and 2,360 code objects are accounted for. The 111,070 expression sites and 32,051 symbol records reconcile with the [planned mapping](../v98-plan/out/mapping.json). The direct references to `got, _same_amount, _prefix_apart, unit_kin` leave the caller and `other_forms` appears. The helper owns the comparison. The map includes all 697 fields, 7,457 focused references and 2,253 possible other-receiver expressions. Static reachability and runtime observations are distinct.
- [New call graph](out/L-selected-paths.csv) and [bidirectional distances](out/L-impact.csv) preserve 27 possible upstream functions for `same_amounts`. The number for `other_forms` increases from 25 to 30. The unchanged `needs_now` still has 20 direct callers and 423 possible upstream functions. [Source](out/events-source.json) and [distribution](out/events-distribution.json) agree with the 24 traced permission scenarios including typed zero and unknown values.
- The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) static checks each cover 233 paths with 217 distinct peer hashes, one more of each than during planning. The [build](out/gate.json) and [freeze](../../dist/gate-v98.json) use separate full comparisons. The first process ended before its verdict after generating 544 checkpoints. The continuation verified file and feature digests and completed the same sweep. Neither the old verdict nor the first sweep’s features were used for the freeze comparison.

## Preservation and adverse results

| Scope per physical file | Measured result |
| --- | --- |
| [Eleven shopping panels](../v98-plan/out/transitions.csv) | All 2,256 visits preserve the frozen control. The counts are 870 supported, 446 unsupported, 298 ungraded orders and 642 holds, 3,884 cart changes, no contacts, 16,238 simulated model calls and all visits closed. The retained failures still block release. |
| [Link comparisons](../v98-plan/out/link-behavior.csv.xz) | 144 preserved match lists, alternative spellings, ranking, prompt lines and unit calls. Emptying the shared helper changes 64 cases. |
| [Independent link checks](out/paths.csv.xz) | 192 cases across 16 expressions and twelve catalog shapes. Empty, malformed, repeated and nested quantities, leading zeros, unit conflicts, reordered stores, revisions, an opened page, dead links, two text budgets and a forced sorting exception preserve the direct and guarded behavior. |
| [Independent visits](out/journeys.csv.xz) | Four new products, currencies and action schemas, twelve tasks and three order or budget settings. All 144 visits match including intermediate needs, proposed actions, edits, observations, prompts and text. Of these 84 have supported orders, 48 end without purchase and 12 transmit an unsupported order. There are 240 edits and 1,056 calls. Each visit closes without contact. All twelve missed stops contain “Do not check out or pay.” A prior negative flag turning false also leaves twelve corrected listings held. |
| [Historical results](../v98-plan/out/L-retained-L.json) and [preservation](../v98-plan/out/L-checks-preserve.json) | Twelve groups plus 40 ownership, 684 acquisition, 344 pair and 632 budget records, earlier merchant and recovery cases, interpretation, attribution, aliases, measurements and cache comparisons match their expected records. These partially overlap and are excluded from the visit totals. |

A hold is an observation about transmission. Its justification requires separate evidence. Neither a modeled order nor an exit establishes merchant settlement or an official score.

## Cost guard

[Source samples](out/timing-source.json) · [Distribution samples](out/timing-distribution.json)

Alternating control and candidate on one host, we measured thread CPU medians over 72 batches of short, multiple and dense expressions and 36 repetitions of each ranking plus rendering operation. We measured three additional passes for traced peak allocations, separately from timing.

| Catalog | Source v97 → v98 | Distribution v97 → v98 |
| --- | ---: | ---: |
| 24 rows | 9.06 → 9.29 ms | 9.39 → 9.59 ms |
| 80 rows | 60.64 → 62.13 ms | 60.73 → 62.83 ms |
| 240 rows | 180.96 → 184.72 ms | 184.94 → 190.30 ms |

Each measured increase is below 10% and the full-pass increases are below 6 ms. Additional method dispatch and construction of the singleton and helper lists have a real cost. The largest observed peak for three wide passes is 113,441 → 111,087 bytes on source and 113,206 → 112,497 on distribution. Some small shapes have slightly higher peaks. These are Python allocation samples under local load. Real deadline slack remains unknown.

Restore the v97 return expression if order, visible text, cart, communication, budget, ranking or authorization regresses. No live run, paid evaluation, qualification or submission was performed.
