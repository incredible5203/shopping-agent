# Paired controls and reasons for rejection

[Forward review](README.md) · [Decision](decision.md) · [Panel results](out/panel.csv) · [Totals](out/totals.csv) · [All opportunity keys](out/ledger.csv.xz) · [Changed fields](out/changes.jsonl.xz) · [Regeneration](replay.md)

## Read the denominators first

The 16 fixed panels contain 3,128 synthetic visits per arm. Two further sets contribute 384 visits per arm. The eight-panel isolates overlap the main set. The 60,264 rows across all groups include repeated scenarios and controls. None of these totals is a count of independent customer tasks. The frozen v102 baseline matched the pinned previous rows. The earlier recommendation, tested as Y, also matched its preceding records. The ledger retains paths, declarations, simulated calls, edits and closure. For any key join the delta `[group,panel,arm,key,changed fields]` to that panel's [original V row](../v103-plan/out) by key, omitting tag. Unchanged fields are identical. The verifier reconstructs observations and checks the panel totals. Reordering keys in a receipt can matter even when the object compares equal. The dedicated receipt study records original field order separately.

A supported or unsupported order is the supplied scenario label on a transmitted action. The cancellation panel calls a supported result `permitted`. Unknown means the supplied oracle gives no firm grade. Held includes exits and absence of an order. It may be a loss. The positive-hold count uses only explicit positive labels. A change to a trace, arguments, cost or path is retained even when its grade stays the same. No customers were contacted in the 16 fixed panels. Use the independent dialogue, history and entry tests for those capabilities.

| Arm | Supported | Unsupported | Ungraded orders | Held | Positive held | Lost previously supported | Simulated model calls | Cart writes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V frozen | 1,218 | 330 | 334 | 1,246 | 46 | 0 | 21,712 | 4,868 |
| Y preceding ABCDKY | 1,218 | 306 | 334 | 1,270 | 46 | 0 | 21,704 | 4,856 |
| I shared expressions | 1,218 | 330 | 334 | 1,246 | 46 | 0 | 21,712 | 4,868 |
| ZR scope experiment | 1,218 | 40 | 334 | 1,536 | 46 | 0 | 22,292 | 4,868 |
| ZRL scope and stock | 1,270 | 32 | 334 | 1,492 | 6 | 0 | 22,042 | 4,868 |
| YIZQ restrictive precedence | 1,202 | 16 | 334 | 1,576 | 62 | 16 | 22,316 | 4,856 |
| BIZQL without Y language changes | 1,254 | 32 | 334 | 1,508 | 22 | 16 | 22,074 | 4,868 |
| YIZ | 1,218 | 28 | 334 | 1,548 | 46 | 0 | 22,260 | 4,856 |
| YIZL | 1,270 | 20 | 334 | 1,504 | 6 | 0 | 22,010 | 4,856 |
| YIZR | 1,218 | 16 | 334 | 1,560 | 46 | 0 | 22,284 | 4,856 |
| YIZRL | 1,270 | 8 | 334 | 1,516 | 6 | 0 | 22,034 | 4,856 |

All 3,128 visits per row closed. YI and Y had identical result records. Baseline unsupported orders span dialects 108, independent 48, challenge 36, direct 36, scope 32, novel 24, test-orders 24, swaps 14 and flips 8. Y changes only the 24 in novel. YIZR leaves eight `available` and eight `other`. YIZRL leaves the former eight. Its additional 52 supported results come from journeys 12, challenge 12, flips 24 and swaps 4. Only 40 count as explicitly positive holds in the original labels. On the additional 384 visits Y and YIZRL both have 144 supported, 24 unsupported, 36 unknown, 180 held and 1,816 calls. V has 144, 36, 36, 168 and 1,792 respectively. None of the added flag experiments generalized to more gains there. All panels are now development evidence.

## What was changed and which control caught the loss

* Y uses the earlier initialization and phrase changes. B in BIZQL denotes just the earlier ABC setup changes. I factors five repeated expressions and reuses two existing properties. I leaves every V comparison record unchanged. [The source generator](replay.md#common) reconstructs each arm from a pinned file.
* Z moves sale checks to active cart rows and evaluates exact normalized positive and negative fields. It retains the stricter pair veto, withholds action when all recognized facts deny it and does not resolve every conflicting pair. Q narrows affirmative evidence to a purchase-specific key. On digital and alternate-channel products, `in_stock=false` can coexist with a valid orderable or purchasable status. Q loses eight of each. R distinguishes affirmative sale evidence from other positive flags. It still cannot authoritatively arbitrate sellers, scope, field age or contradictory permissions. None of these tests verifies a write before it happens.
* L excludes several presentation and inverse flags from generic stock changes. It recovers 40 supported cases in the eight-panel isolate and improves eight unsupported transmissions there. Unknown fields can still contaminate availability. The list is diagnostic. Use a typed reason and revision in production.
* In the 1,656-visit focused set, C conservatively holds uncontested negatives and reduces unsupported transmissions from 306 to 28 with 556 extra simulated calls. N vetoes any negative, loses 50 supported purchases and removes 14 ungraded transmissions. In the 96 replacements alone, only 12 of 54 supported orders survive. A prior negative can refer to an earlier product. F restricts stock transitions to a few familiar names. It recovers 40 positive holds yet introduces 20 newly unsupported orders, 12 withdrawn and eight new supply flags. CF still introduces eight. Comparing net totals would hide those regressions.
* CE applies the order veto to a cart increase. It loses 162 previously supported orders on seven panels, including all 54 supported replacements and 40 of 64 supported scope cases. In flips, suppressing the first write invalidates the required chronology. It is excluded from that paired count. The rejected precondition is reproducible with `visits flips V CE`. A blocked first request invalidates any claimed continuation of the old trace. U is the direct cart-flag experiment in [actions](out/actions.csv.xz). It works only for one shape. See the [staged entry-point comparisons](out/stages.csv.xz) for the corresponding contract failures.
* A, P, S, T and M in **stages** are independent runtime probes. A checks a bounded request policy, P checks shop rights, S checks a single line using inferred price, T additionally consumes a fixture-declared GBP price and M checks receipt currency and revision. The control explicitly demonstrates a lost valid suffix and unresolved corrections. These wrappers do not implement generalized parsing. Their names are local to the second experiment.

## Capacity and independent review

[Sizes and hashes](out/arms.json) and [mapping and source diffs](out/mapping.json) cover the compared source changes. The `room` field measures the distance to 900,000, so strictly usable bytes are one less. Original v102 has 30 usable bytes. ZR is 900,459 bytes, ZRL 900,584. YIZR fits at 899,983 but uses 572 more model calls in the main panel and still loses freshness outside it. YIZRL is 900,108 and uses 322 more calls. [YI](out/origin-YI.json), [YIZ](out/origin-YIZ.json), [YIZR](out/origin-YIZR.json) and [YIZRL](out/origin-YIZRL.json) each failed the local static screen. Two newly extracted helpers have unexplained matches in the local comparison set. Exclude these prototypes. No release conclusion follows from their aggregate results. The archived [full map for YIZR](out/YIZR-map-sites.csv.xz) is retained to inspect the failed trial, alongside its symbols and scopes. Dynamic probes use controlled wrappers outside the frozen artifact.

The trials only count simulated model calls and local effects. They do not measure paid tokens, actual latency, a production acceptance decision or qualifying performance. Fresh hash-bound timing, original-source review and adverse replays remain mandatory.
