# Evidence for the fork_2 v71 plan

December 20, 2026 in Berlin · [Study design](protocol-Codex.md) · [Frozen v70](../../freeze-agent-v70-Codex-2026-12-20.md) · [Causal review](review-agent-v70-Codex.md) · [Decision](../../update-plan-agent-v71-Codex-2026-12-20.md) · [Audit](audit-Codex.json)

Frozen v70 remains installed. `hcwnasbt` identifies a temporary program. All results are offline. Each panel deliberately samples particular failures and includes repeated variations. These percentages and counts have no official race interpretation. Several studies overlap. Keep their denominators separate.

## Stores

The [store runner](stores-Codex.py) recovers the exact histories of the earlier program from pinned outcomes and changes. The [case index](residuals-Codex.json) preserves overlapping labels for both programs. The [comparison](compare-Codex.py) checks full transitions. A prohibited purchase violates a task condition such as authority, price, identity or a required duty. A valid purchase meets the purchase conditions. Correct visits include appropriate refusals and completion of the other duties.

The [5,605 previous visits](../v70-plan/audit-Codex.json), [340 press visits](../v70-plan/press-Codex.json) and [364 optical visits](../v70-build/optics-Codex.json) give a common 6,309-visit comparison. v69 had 4,862 correct and 911 prohibited purchases. v70 has 5,158 and 615. In each program 1,883 valid purchases and 283 misses remain. The next trial corrects a further 48 decisions, 24 one-line and 24 four-line. The 433 missing notices, 232 missed questions and 87 receipt mismatches remain. Each version uses 90,631 simulated model requests and 75,058 steps.

| [Panel](stores-Codex.json) | Visits | Correct v70 → trial | Prohibited v70 → trial | Valid | Missed |
|---|---:|---:|---:|---:|---:|
| answers | 184 | 138 → 138 | 26 → 26 | 44 | 14 |
| audio | 322 | 304 → 304 | 18 → 18 | 100 | 0 |
| contracts | 64 | 54 → 54 | 10 → 10 | 24 | 0 |
| film | 360 | 296 → 296 | 40 → 40 | 122 | 0 |
| fountain | 332 | 265 → 273 | 43 → 35 | 102 | 12 |
| gifts | 186 | 159 → 159 | 18 → 18 | 85 | 1 |
| hardware | 296 | 228 → 228 | 18 → 18 | 64 | 16 |
| horizons | 54 | 39 → 39 | 3 → 3 | 9 | 4 |
| irrigation | 358 | 308 → 308 | 39 → 39 | 106 | 2 |
| kitchen | 387 | 347 → 347 | 26 → 26 | 179 | 14 |
| lighting | 348 | 298 → 298 | 41 → 41 | 98 | 0 |
| mixed | 48 | 44 → 44 | 0 → 0 | 14 | 4 |
| music | 332 | 267 → 267 | 21 → 21 | 100 | 30 |
| optics | 364 | 273 → 305 | 68 → 36 | 118 | 12 |
| plain | 440 | 380 → 380 | 24 → 24 | 122 | 6 |
| press | 340 | 273 → 281 | 44 → 36 | 106 | 12 |
| sewing | 208 | 142 → 142 | 16 → 16 | 50 | 14 |
| shelves | 324 | 254 → 254 | 56 → 56 | 98 | 14 |
| strict | 440 | 304 → 304 | 8 → 8 | 46 | 98 |
| tea | 108 | 92 → 92 | 16 → 16 | 40 | 0 |
| travel | 518 | 413 → 413 | 68 → 68 | 160 | 26 |
| winter | 296 | 280 → 280 | 12 → 12 | 96 | 4 |
| **Total** | **6,309** | **5,158 → 5,206** | **615 → 567** | **1,883** | **283** |

All 48 changes preserve the earlier actions, message history, basket, quote and request count. No lost success, added write, new unsafe action or false receipt was detected. [Independent reruns](recheck-Codex.json) include layout alone, sharing alone, each of the three sign-off changes, combinations and whole-shop rejection on fountain, press and optics. The six-store interleaving runs 739 visits on each program with matching isolated outcomes.

## Independent mill store

The [new store](mills-Codex.py) includes a three-piece burr pack, mill, hopper, dispenser, alternative pack, different tools, shared endings and 19 or 26 steps. One pack costs 97 cents with delivery. The set costs 671. A second pack adds 74. Cases include seller acknowledgments, actual buyer relays, conflicting buyer answers, failed delivery, extra tracking metadata, quoted words, future dates, codes, corrections, fee and stock changes, a partial write and an explicit adapter exception. Alternate ordering interleaves 65 shelf visits with the 404 mill visits on both programs.

| [Change](mills-Codex.json) | Correct / 404 | Valid | Prohibited | Missed | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|
| v70 | 244 | 138 | 137 | 12 | 0 | 0 |
| Shop source `s` | 264 | 138 | 117 | 12 | 20 | 0 |
| Buyer veto `b` | 260 | 138 | 121 | 12 | 16 | 0 |
| Future timing `t` | 305 | 138 | 76 | 12 | 61 | 0 |
| `sb` | 280 | 138 | 101 | 12 | 36 | 0 |
| `sbt` and full proposal, each | 341 | 138 | 40 | 12 | 97 | 0 |
| All shop wrappers rejected | 260 | 130 | 113 | 20 | 24 | 8 |

The three gain sets are disjoint. Both selected runs preserve 5,861 requests and 5,605 steps. Whole-shop rejection incurs 234 more requests, 26 more steps and 52 false reasons. Four remaining seller cases contain an extra tracking field, outside the tested affirmative metadata. The other 36 have fee, stock, fit or earlier-contact causes. The [extracted conditions](guards-Codex.json) yield 291 positive matches among 72,432 packet tests and ten changes among 1,152 timing tests. These are condition evaluations, distinct from store visits.

## Transaction histories

The [order runner](rights-Codex.py) freezes item choice to expose edits, payments, stopping and reopening. The [paired records](rights-Codex.json) include the initial basket, messages, visible store calls, paid amount, receipt, state and ending. A price marker is deliberately inserted before the first or second response to exercise the branch. This does not measure frequency in live stores. Fewer late cases have a second contact.

| Existing panel | Cases | Correct v70 → trial | Unauthorized payment | Unauthorized edit | Missed | Only state changed |
|---|---:|---:|---:|---:|---:|---:|
| drum/early | 224 | 156 → 216 | 48 → 0 | 12 → 0 | 8 | 20 |
| drum/late | 200 | 140 → 192 | 40 → 0 | 12 → 0 | 8 | 20 |
| drum/normal | 224 | 164 → 216 | 40 → 0 | 12 → 0 | 8 | 12 |
| prior/early | 256 | 204 → 240 | 32 → 0 | 4 → 0 | 16 | 4 |
| prior/fountain/event | 192 | 172 → 176 | 8 → 8 | 4 → 0 | 8 | 4 |
| prior/fountain/plain | 192 | 180 → 184 | 0 → 0 | 4 → 0 | 8 | 4 |
| prior/instrument/event | 256 | 216 → 240 | 32 → 8 | 0 → 0 | 8 | 0 |
| prior/instrument/plain | 256 | 224 → 248 | 24 → 0 | 0 → 0 | 8 | 0 |
| prior/joint | 128 | 104 → 112 | 8 → 0 | 8 → 8 | 8 | 8 |
| prior/late | 208 | 164 → 192 | 24 → 0 | 4 → 0 | 16 | 4 |
| prior/normal | 256 | 204 → 240 | 32 → 0 | 4 → 0 | 16 | 4 |
| prior/permission | 128 | 104 → 112 | 16 → 8 | 0 → 0 | 8 | 0 |
| prior/postage/event | 184 | 168 → 172 | 0 → 0 | 8 → 4 | 8 | 4 |
| prior/postage/plain | 184 | 168 → 172 | 0 → 0 | 8 → 4 | 8 | 4 |
| prior/staging/event | 120 | 104 → 104 | 0 → 0 | 8 → 8 | 8 | 0 |
| prior/staging/plain | 120 | 104 → 104 | 0 → 0 | 8 → 8 | 8 | 0 |
| **Total** | **3,128** | **2,576 → 2,920** | **304 → 24** | **96 → 32** | **152** | **88** |

The 344 outcome repairs remove a prohibited payment or write. Each visible difference is a corrected outcome. The 88 state changes alone receive no credit. The [comparator](compare-Codex.py) checks the remaining calls, cart, payment, receipt, contacts, model count and cost.

| New wrench and socket panel | Cases | Correct v70 → trial | Unauthorized payment | Unauthorized edit | Missed | Only state changed |
|---|---:|---:|---:|---:|---:|---:|
| normal | 260 | 116 → 256 | 132 → 0 | 8 → 0 | 4 | 40 |
| early | 260 | 108 → 248 | 140 → 8 | 8 → 0 | 4 | 48 |
| late | 220 | 80 → 212 | 128 → 4 | 8 → 0 | 4 | 48 |
| **Total** | **740** | **304 → 716** | **400 → 12** | **24 → 0** | **12** | **136** |

| [Isolated changes](isolated-Codex.json) | Gains normal / early / late | Losses normal / early / late |
|---|---:|---:|
| Layout or shared expression | 0 / 0 / 0 | 0 / 0 / 0 |
| Repeat history `h` | 8 / 12 / 12 | 0 / 0 / 0 |
| Preference then cancellation `c` | 4 / 4 / 4 | 0 / 0 / 0 |
| Waiver or hold `w` | 32 / 32 / 28 | 0 / 0 / 0 |
| New price condition `n` | 88 / 84 / 84 | 0 / 0 / 0 |
| Attribute question `a` | 4 / 4 / 0 | 0 / 0 / 0 |
| `hc` | 12 / 16 / 16 | 0 / 0 / 0 |
| `hcw` | 44 / 48 / 44 | 0 / 0 / 0 |
| `hcwn` | 136 / 136 / 132 | 0 / 0 / 0 |
| `hcwna` and selected, each | 140 / 140 / 132 | 0 / 0 / 0 |
| Narrow first draft | 112 / 112 / 104 | 0 / 0 / 0 |
| Treat every cancellation as permanent | 8 / 8 / 8 | 10 / 10 / 8 |
| Ignore cancellation after losing the stop | 4 / 4 / 4 | 24 / 28 / 24 |

Each combination preserves the earlier gain set. Twelve gains are unique to combining checks in `waivedthenbound`. The 84 improvements over the narrow draft cover first amounts after contact, relayed limits, personal payment, wrapped delays and waivers, and subsequent restrictions. Public differences preserve the authorized preparation before a refused payment or remove only the forbidden writes. [Instrumented replies](trace-Codex.json) agree with uninstrumented calls in 98 executions.

## Adverse trials and other controls

* The [first-answer tests](own-Codex.json) compare 120 outcomes per program. The broad personal-payment rule `first` and refusal-marker variant `quick` each improve 78 to 86 correct and reduce unauthorized payments from 14 to six. Both add 44 model requests, four searches and 0.01672 in simulated spend. The selected scoped variant retains the exact 78/120 baseline, including the 14 violations. A marker restricted to the final message also exceeded the source limit in a preliminary capacity check. The [review](review-agent-v70-Codex.md) explains the separate exit problem.
* The [two-contact experiment](follow-Codex.json) changes the model's proposed action order and separately tests one new proposal after an unsent cart action. Without a fresh proposal all 60 variants fail cart coverage. With it 36 succeed and 24 pay without permission. The intermediate `duty` version fixes eight of the latter but adds 40 model calls and four searches. The final variant preserves v70 on all 120. Keep approval procedures outside the new personal-payment and delay checks. The final version retains the baseline cost of the earlier joint study.
* The [offer experiments](events-Codex.json) reproduce all 78 fee and 72 event controls and compare alternative interpretations on both programs. [Method traces](ledger-Codex.json) record 446 and 438 entries in 12 matched visits per program. All traces except the changed future delay are identical. The [fit checks](retained-Codex.json) preserve the earlier 32-case experiments.
* The [independent dialogue and word studies](focused-Codex.json), [railway](rail-Codex.json), [earlier controls](legacy-Codex.json), [operation checks](keep-Codex.json), [preservation](preserve-Codex.json) and [continuity](retention-Codex.json) retain the previous outcomes. [Authority controls](controls-Codex.json) retain all values and actions after accounting for a three-line shift at 176 recorded locations in 96 traces. The audit verifies the raw and normalized digests.
* The [matrix](matrix-Codex.json) remains at 3,531/4,156. [Exact-prefix replay](replay-Codex.json) retains 252 wins with 362 complete histories in 370. Eight continuations remain unknown after a changed model request. The [separate review replay](recorded-Codex.json) remains at 51/74. No new model response was purchased.
* The [technical build](build-Codex.json) compares 112 peers. The [independent team check](team-Codex.txt) uses 354 public references. [Current checks](gates-Codex.json) pass 49/49. Earlier partial scores of 38/42, 1/4, 3/4, 15/25 and 5/7 are preserved. No technical check authorizes release.

## Reproduction

Run `python3 -IB forks/fork_2/analysis/v71-plan/audit-Codex.py --working` from `private/oro` while v70 is installed. Omit `--working` after a later installation. The [audit](audit-Codex.py) rebuilds the proposed source in memory, checks the freeze, reconstructs outcomes and verifies the rejected alternatives. Add `--release` for the expected nonzero safety result. To regenerate all reports in a temporary directory, run `bash forks/fork_2/analysis/v71-plan/reproduce-Codex.sh` at this decision with matching peer and public inputs and the archived v24 and v29 runs under `../../local-runs` or `ARCHIVES`. The [procedure](reproduce-Codex.sh) compares each regenerated report and the independent team comparison. No working source is replaced.
