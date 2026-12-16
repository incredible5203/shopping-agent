# fork_3 v8 checkout repair

December 16, 2026 · [Review](../../notes/review-fork3-v8-codex-2026-12-16/review-Codex.md) · [Plan](update-plan-agent-v8-2026-12-16.md) · [Paid build](build-log-agent-v8.md) · [Reproduction](analysis/v8-repair/README.md)

**Keep v8 on hold.** Commit `4de23a356` addresses the checkout defects in the review.
The prior KL ledgers still produce 11 correct baskets in 22 attempts at a minimum of 12.
The repair has no new paid result. Frozen [v7 B](agent_v7.py) is unchanged. No version
was frozen, staged or uploaded.

## Build and verification

[Working source](agent.py) and [distribution copy](dist/agent.py) both contain 898,028
UTF-8 bytes with SHA-256 `65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2`.
The [builder](analysis/v8-repair/build.py) reads the original paid source at
`24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d` and verifies its digest. Six methods with matching
syntax and bindings now share definitions, saving 5,541 bytes. This earns no originality
credit. The [size record](analysis/v8-repair/out/build.txt) shows each increment.
The final artifact has 1,971 bytes of room under the strict limit.

The [public check](analysis/v8-repair/out/gate.json) passed 390 comparisons. Maximum
structural and prompt Jaccard against unpublished versions were 0.073871 and 0.379897.
The [raw team report](analysis/v8-repair/out/team.json) flags shared public material.
The binding [team comparison](analysis/v8-repair/out/inheritance.txt) and
[working fork comparison](analysis/v8-repair/out/extras.txt) found zero shared functions
or long prompt paragraphs after public inheritance was removed.
The [lineage report](analysis/v8-repair/out/source.txt) found 44 changed and 27 added
functions with substantive reachable logic relative to XING v2, including earlier
changes. All 762 fork functions are statically reachable. Static reachability alone
cannot establish that every branch ran.

## Changes and evidence

- [Demand](analysis/v8-repair/demand.py) restricts quantity recovery to a current,
  affirmative instruction for the matching variant. It recognizes explicit separation,
  tests discriminating facts across competing goals and blocks an increase on an
  unassigned single line. Permission to split must match the subject and pass the
  denial and condition checks.
- [Receipts](analysis/v8-repair/receipts.py) exclude rejected rows, previous carts,
  recommendations and partial pages from count updates. Mixed write outcomes stay
  unresolved. Only an explicitly complete list can establish that a previous line is
  absent. Repair and pending-write checks use the same interpretation of action names.
- [Prices and approval](analysis/v8-repair/approval.py) read the configured price field
  from confirmed current rows before checking the signature and the limit. Equal numeric
  prices preserve the stored representation. A changed price invalidates the old cart
  signature. The budget guard holds a capped order with an unknown price and no longer
  ignores a price or total over ten times the cap.

[Before](analysis/v8-repair/out/baseline.json) and [after](analysis/v8-repair/out/check.json)
use the same store ledger and scripted briefs. Each case runs in both input orders,
with and without diagnostics. The first ordinary trial records selected function
calls with their source line numbers. All four trials must agree on actions, accepted
quantities and charges. The cases target known boundaries and share causes.

| Controlled group | Original paid build | Repair |
|---|---:|---:|
| Review cases | 8/30 | 30/30 |
| Added controls and boundary cases | 12/26 | 26/26 |
| Original checkout cases | 133/133 | 133/133 |

The 26 additions include a later correction to one unit, conditional and explicit split
language, reversed add/remove declarations, rejected changes, a missing bowl, numeric
and string prices, an older quote and a one-cent overrun. Across the [original
controls](analysis/v8-repair/out/controls.json) there was no change in purchases or
terminal outcomes. All [24 row checks](analysis/v8-repair/out/cart.txt) passed.

## Recorded outcomes

- Both the shared-method build and the repair match the original v8 [playback
  results](analysis/v8-repair/out/replay.json) apart from the source digest. All 8,207
  model requests matched. All 441 prior passes across 634 histories survived, including
  118 from B. No pair was unscored. The one change against the historical versions
  remains the [KL3 sweater](analysis/v8-repair/out/trace.json). It matches 92 store
  actions and declines at step 93, avoiding a $17.43 excess without adding a pass.
  The valid TV purchase still costs 18 cents.
- [Historical checks](analysis/v8-repair/out/historical.json) preserved the v3, v4,
  v6 and B controls, including the known v4 A2 exception. On 18,720 histories all
  40,805 additions with positive evidence were recognized. These included 1,307
  repeated IDs and 12,345 exact maps. All 40 uncertain additions stayed out of the
  confirmed set, with 33 unknown and seven refused.
- [Offline KL playback](analysis/v8-repair/out/kl_replay.json) verified the paid source
  first, then the repair. Both reproduced the archived 249 admitted requests, two local
  refusals, 1,067 raw actions and results, 1,096 canonical actions and observations,
  22 orders and zero declines. All 22 verdicts agree. The previous spend was $0.785624.
  New spend was $0. The [original hold](analysis/v8-build/out/paid/kl.json) stands.
  The original 53 goals already received the 64 requested units. Only 39 met every
  requirement. This playback gives no reason to expect a score increase.

## Independent interface comparison

For D43 an independent operator ran the same two offline adapters on 360 flat and
varied pairs per version. Only [aggregate counts](analysis/v8-repair/out/interfaces.json)
were supplied. The operator verified both engine digests separately because the old
entrypoints pin the original paid source. Each arm produced zero verdict changes
between B and the repair. Both sets of counts match the original v8 comparison.

| Script per engine | Correct | Wrong orders | Wrong declines | Stops | Correct orders |
|---|---:|---:|---:|---:|---:|
| No action | 310/720 | 0 | 381 | 29 | 0 of 0 |
| Scripted search | 451/720 | 62 | 181 | 26 | 141 of 203 |

The search script also recorded 31 process misses. The first script never placed an
order. Full checkout coverage and live behavior remain open.

## Release limits

The 36 refusal comparisons preserve 14 incorrect purchases (eight stock and six price)
and nine missing endings. The remaining 13 outcomes are eight correct purchases and
five correct declines. Cart reconciliation cannot establish what the server did after
a lost checkout reply. An opaque action vocabulary still uses positional fallback.
Quantity and split recognition cover a bounded set of English expressions. Currency
handling still depends on the existing unit inference and observable store fields.

D20 still has three overlapping signals on one failed order in 167 B orders. The
110 correct, 47 failed and 10 unjudged orders provide no separate exposure for the
other vetoes. Keep J5, D37 and CE pending. Review stock and price refusal handling
and missing endings separately before any further phase. Preserve the existing KL
minimum and use one worker per cell for any separately approved paid comparison.
