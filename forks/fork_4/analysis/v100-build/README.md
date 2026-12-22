# fork_4 v100 · Initial order stops and payment state

22 December 2026 · [Decision](../../update-plan-agent-v100-2026-12-22.md) · [Archive](../../agent_v100.py) · [Record](../../agent_v100.json) · [Replay](replay.md) · [Manifest](out/verified.json)

**Local implementation and freeze. Release remains on hold.** The source at `85d05285118c5593d5f510b5decde86a9c570ead` implements the candidate from `f712d77ebca90388bac82826a4b1cc9ff64aab21`. Source, distribution and archive contain 899,989 bytes, SHA-256 `1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf`. Only ten more bytes fit under the strict limit. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed the preliminary comparison against 235 paths and 219 unique peer hashes with zero unexplained matches. The [full build comparison](out/gate.json) covers 545 entries. The worst unpublished structural and prompt comparisons were 0.389766 and 0.719936. The [independent freeze comparison](../../dist/gate-v100.json) rebuilds the peer features.

## Implemented behavior

- [CartGate._state](../../agent_v100.py#L9366) initializes six payment variables and the separate deferred-offer flag, once per Heron. The seven immutable defaults replace 41 fallback reads. [Cart._state](../../agent_v100.py#L11630) performs this initialization. [Runtime.issue](../../agent_v100.py#L1831), [Runtime.act](../../agent_v100.py#L1954), [declared_risk](../../agent_v100.py#L9545), [current_warning](../../agent_v100.py#L9567), [charge_conflict](../../agent_v100.py#L9875) and the offer readers in [HrCore](../../agent_v100.py#L16463) retain the original value tests. Both former None reads of `checkout_step` were compared only to three.
- [hold_payment](../../agent_v100.py#L9579) takes one shallow copy at seven existing sites in act and [payment_warning](../../agent_v100.py#L9581). Both pending fields share the copy. Neither aliases the live cart. Subsequent replacement, stale restoration and step evidence stay separate.
- [Request.read_request](../../agent_v100.py#L2696) checks the entire one-product request against the resolved name. Explicit withdrawal sets `cancelled`. A ban on checkout sets `cart_only=True`. A conditional wait sets it to False. Absence preserves prior policy. [The order boundary](../../agent_v100.py#L1999) applies this state after checking approval scope. The conditional case needs matching consent. A complete withdrawal also reaches the [cart guard](../../agent_v100.py#L2025). The change cannot grant permission or manufacture a confirmation.
- The [nine hundred kilobyte limit and deltas](../v100-plan/out/mapping.json) were checked at each build stage. The [site](../v100-plan/out/IJODP-map-sites.csv.xz), [symbol](../v100-plan/out/IJODP-map-symbols.csv.xz) and [scope](../v100-plan/out/IJODP-map-scopes.csv) joins reproduce 111,012 sites, 32,081 scoped symbols, 2,361 code objects and 1,442 functions. Both files independently reproduce [function links](out/links.csv), [698 fields](out/fields.csv), [318 focused accesses](out/bindings.csv), [1,181 resolution entries](out/mro.csv), [35 roots](out/impact.json) and [11,149 path distances](../v100-plan/out/impact.csv.xz). The new product-name read accounts for 412 → 413 item accesses. Potential call paths are not execution counts.

## Evidence on the actual files

Each file passed [35 jobs](out/physical.json), plus the separate CPU comparison. Every selected arm reads its own file. The physical and pre-implementation [visit results](out/results.json) agree for all 3,128 pairs on each artifact. The original, earlier comparison baseline is retained where a helper suite has its own adverse controls. Three shuffled panels use [explicit ordered keys](out/order.json). The replay compares all values inside each visit, including model inputs, tool arguments, receipts and terminal actions.

| Per-file panel | Frozen v99 → v100 |
| --- | --- |
| 16 local panels | 1,218 supported preserved, 774 → 378 unsupported, 334 unknown preserved, 802 → 1,198 holds. All closed. No messages or new failures. 4,992 → 4,880 edits. |
| Call budget | 21,416 → 21,672 simulated calls. 284 checkout holds add two calls each. Of 112 complete withdrawals, 88 save three calls and 24 save two. The net increase is 256. |
| [Prior 80 search visits](../v100-plan/out/physical-stores.json) | 24 supported, 12 → 0 unsupported, 44 → 56 held, 48 reads, 128 edits and no search exceptions. Calls rise from 664 to 688. |
| [New 192 visits](out/fresh-stops.csv.xz) | Rubber gaskets, storage sleeves, pivot bolts and bike lights, including a changed seller, mixed service, two-step limit and model restriction. 72 supported, 108 → 36 unsupported, 12 unknown, 0 → 72 held, 192 → 156 edits and 896 → 872 calls. Each branch closed all 192 visits without contact. All unchanged cases match in full. |
| [New 76 bounded checks](out/limits.json) | 28 mandatory notice and delivery outcomes, 16 reordered or repeated snapshot histories, eight conditional schemas, twelve multi-owner instructions and twelve exhausted or closed dispatch attempts match. Forced notice eligibility and injected permanent losses isolate local state. Exactly zero calls in exhausted, finished and held conditions. All eight conditional schemas still yielded a partial template. Multi-owner instructions remain outside the single-product rule. |
| [History](out/rLhist98.json) and [residuals](out/rLkeepresid97.json) | Twelve historical groups and the earlier language, owner, cache and unit records matched. The first historical comparison stopped on a stale v99 identity in the nested loader. Binding it to the v100 size, hash and peer report allowed both replays to pass without changing any behavioral expectation. |
| Other controls | Preserve 90 search-hint, 98 active-line, 384 schema, 144 numeric and 192 ranked-list cases, 384 payment-state comparisons, 1,296 dispatch probes, 1,440 shared-role tests, 816 reply checks and 888 withdrawal probes. The latter counts include diagnostic and adverse branches. Existing failures are still visible. |

## Timing and limits

[Source](out/timing-source.json) and [distribution](out/timing-distribution.json) measurements alternate both agents on one CPU, with one same-code control and three rounds per file. The three amount shapes pool 216 samples per arm. The three catalog shapes pool 108 each. All outputs match. Times are median thread CPU milliseconds.

| Rows | Source v99 → v100 | Distribution v99 → v100 |
| --- | ---: | ---: |
| 24 | 8.851 → 8.788 | 8.919 → 8.832 |
| 80 | 60.492 → 59.898 | 56.912 → 58.067 |
| 240 | 176.873 → 179.016 | 175.006 → 177.051 |

**The first source round exceeded 6 ms at 240 rows by 0.281 ms.** The prescribed pooled increases are 2.143 and 2.045 ms. All six pooled shapes on both files meet the unchanged 10% limit and the full-list 6 ms limit. No round was dropped. Large-list allocation peaks fell on both files. Real-world latency, the missing confirmation prompt, late revocation, unrecognized stops, seller identity, approval drift and uncertain settlement are unresolved. These local runs establish behavior under controlled observations. No paid evaluation, qualification, staging or submission took place.
