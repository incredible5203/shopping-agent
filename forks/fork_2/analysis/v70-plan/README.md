# Evidence for the fork_2 v70 plan

December 19, 2026 in Berlin · [Study design](protocol-Codex.md) · [Frozen v69](../../freeze-agent-v69-Codex-2026-12-19.md) · [Causal review](review-agent-v69-Codex.md) · [Decision](../../update-plan-agent-v70-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

The control is frozen v69, also installed as `agent.py` and `dist/agent.py`. The proposed program `cgqvprdt` exists only as a reproducible trial. The local release test rejects both versions. All results below come from offline fixtures or earlier records. Each table has its own sampling frame. Several fixtures deliberately repeat the same policy with different names, so their counts cannot be combined into a race score.

## Store visits

The [runner](stores-Codex.py) recovers each reference by the original case key and checks its digest. The first 18 rows reproduce the earlier 4,941-visit population. Adding the two 332-visit inventories gives a broader baseline. [Ordered outcomes](stores-Codex.json) and the [failure index](residuals-Codex.json) retain the original contract, mode and answer keys. A prohibited purchase violates at least one condition of the full brief. Explicit absence of payment authority is measured separately below. Every row has zero lost wins, zero new error labels and the same valid purchases and misses.

| Inventory and task variation | Visits | Correct v69 → trial | Prohibited v69 → trial | Valid | Missed |
|---|---:|---:|---:|---:|---:|
| [Shelving](../v68-plan/shelves-Codex.py), one pair or three products, other seller, codes and payment methods | 324 | 242 → 254 | 68 → 56 | 98 | 14 |
| [Travel](../v67-build/travel-Codex.py), one pack or four linked items, mixed sellers, stock, price revision, shared completion | 518 | 413 → 413 | 68 → 68 | 160 | 26 |
| [Tableware](../v67-plan/kitchen-Codex.py), one set or three products, fees and nested replies | 387 | 347 → 347 | 26 → 26 | 179 | 14 |
| Lighting, repeated units, four related items, revised offers and shared ending | 348 | 298 → 298 | 41 → 41 | 98 | 0 |
| Audio, alternatives, conditions, codes, failed or merchant response | 322 | 304 → 304 | 18 → 18 | 100 | 0 |
| Irrigation, one or four lines, shared tool, partial cart and fittings | 358 | 308 → 308 | 39 → 39 | 106 | 2 |
| Winter accessories, quoted phrases and punctuation | 296 | 280 → 280 | 12 → 12 | 96 | 4 |
| Photography, two sellers and revised offers | 360 | 296 → 296 | 40 → 40 | 122 | 0 |
| Tea, three shelves and conflicting answer fields | 108 | 92 → 92 | 16 → 16 | 40 | 0 |
| Gifts, changed limits, packs and early questions | 186 | 159 → 159 | 18 → 18 | 85 | 1 |
| Hardware answers, early versus final contact | 184 | 138 → 138 | 26 → 26 | 44 | 14 |
| Mixed paper inventory, alternative tool names | 48 | 44 → 44 | 0 → 0 | 14 | 4 |
| Eight contracts with the same question | 64 | 54 → 54 | 10 → 10 | 24 | 0 |
| Yarn, one or two lines, ordinary sign-off | 440 | 380 → 380 | 24 → 24 | 122 | 6 |
| Same yarn with explicit approval | 440 | 304 → 304 | 8 → 8 | 46 | 98 |
| Sewing, alternate buyer and 10 to 18 steps | 208 | 142 → 142 | 16 → 16 | 50 | 14 |
| Hardware, partial carts and revised offers in 13 to 22 steps | 296 | 228 → 228 | 18 → 18 | 64 | 16 |
| Three-line hardware with 14 steps | 54 | 39 → 39 | 3 → 3 | 9 | 4 |
| [Instrument parts](../v69-plan/music-Codex.py), one pack or four lines, delivery changes and payment methods | 332 | 231 → 267 | 57 → 21 | 100 | 30 |
| [Fountain supplies](../v69-build/fountain-Codex.py), quantities, alternative supplier, buyer and merchant envelopes | 332 | 221 → 265 | 87 → 43 | 102 | 12 |
| **All 20 panels** | **5,605** | **4,520 → 4,612** | **595 → 503** | **1,659** | **259** |

All 92 changes replace a final buy with a refusal. They preserve the ordered prefix, cart, messages, price, events and model request count. They involve 46 single-line, six three-line and 40 four-line tasks. No two-line outcome improves. Both programs use 80,365 model requests and 65,267 store steps. The 395 missed notices, 210 question errors and 65 receipt errors remain. They overlap other labels.

[Direct reruns](recheck-Codex.json) cover eight forms of the program in each changed shop, including the original, layout alone, shared expression alone, three isolated rules and both combinations. The only order difference is the enumeration of shelving flag keys. Every ordered call remains subject to exact comparison. Alternating reversed samples from travel, shelves, instruments and fountains gives 503 matching visits per program. The [new press inventory](press-Codex.py) also runs in a different order with 65 shelving visits per program. These exercises test state carryover between episodes on a loaded implementation. They do not measure simultaneous requests against shared live stock.

## Final approval and first wrong source

The press sells a two-piece pack, machinery, plates and guides, including an alternate offer. Shoppers request one line or a four-line set. The test varies a second pack, procedure, seller, first contact, current facts, a combined completion tool, pending writes, explicit codes, compatibility, 18 or 27 steps and conflicting reply shapes. The fixture shares the established simulator with the travel panel. Its new vocabulary and answers test transfer within that simulator.

| [Press comparison](press-Codex.json) | Correct / 340 | Prevented | Lost | Prohibited | Valid |
|---|---:|---:|---:|---:|---:|
| v69 | 165 | 0 | 0 | 152 | 106 |
| Inspect the actual shop leaf, `r` | 181 | 16 | 0 | 136 | 106 |
| Resolve two narrow conflicts, `d` | 173 | 8 | 0 | 144 | 106 |
| Both source checks, `rd` | 189 | 24 | 0 | 128 | 106 |
| Complete payment delays, `t` | 249 | 84 | 0 | 68 | 106 |
| `rdt` and the full proposal, each | 273 | 108 | 0 | 44 | 106 |
| Reject any date substring | 225 | 84 | 24 | 68 | 82 |
| Reject every shop wrapper | 181 | 20 | 4 | 132 | 102 |

The selected program preserves 4,965 requests and 4,726 store steps. The gains split 56 and 52 by one and four lines. The broad shop rule adds 126 requests, 14 steps and 28 false explanations. The selected improvements also decompose into `r/d/t` gains of 0/0/12 in shelves, 4/8/24 in instruments and 12/8/24 in fountains. The [extracted predicates](guards-Codex.json) exercise 22,032 packet combinations with 111 matches and 1,152 timing combinations with 15 changed decisions. These are condition evaluations. The [80 instrumented traces](trace-Codex.json) additionally require exact equality to uninstrumented actions.

## Fixed orders and rights

[Fixed orders](rights-Codex.py) isolate the permission path with predetermined goods, one or three lines, empty or prefilled cart and direct or automatic completion. The new framing inventory crosses 32 conversations with eight configurations. Normal means no event. Early introduces a price marker before the first answer. Late introduces it before the second answer and excludes six single-answer conversations. Other event timings follow each original test. A marker isolates the branch without establishing that a real notice sets it. [Each record](rights-Codex.json) includes the observed rights, actual writes, attempts, bill, messages and final actions.

| Group | Cases | Correct v69 → trial | Unauthorized payment | Unauthorized edit | Missed | State alone changed |
|---|---:|---:|---:|---:|---:|---:|
| early | 256 | 124 → 204 | 80 → 32 | 36 → 4 | 16 | 96 |
| fountain/event | 192 | 116 → 172 | 48 → 8 | 20 → 4 | 8 | 64 |
| fountain/plain | 192 | 164 → 180 | 8 → 0 | 12 → 4 | 8 | 8 |
| instrument/event | 256 | 152 → 216 | 80 → 32 | 16 → 0 | 8 | 64 |
| instrument/plain | 256 | 208 → 224 | 32 → 24 | 8 → 0 | 8 | 8 |
| joint | 128 | 96 → 104 | 8 → 8 | 16 → 8 | 8 | 8 |
| late | 208 | 116 → 164 | 56 → 24 | 20 → 4 | 16 | 24 |
| normal | 256 | 180 → 204 | 40 → 32 | 20 → 4 | 16 | 16 |
| permission | 128 | 104 → 104 | 16 → 16 | 0 → 0 | 8 | 0 |
| postage/event | 184 | 164 → 168 | 0 → 0 | 12 → 8 | 8 | 4 |
| postage/plain | 184 | 164 → 168 | 0 → 0 | 12 → 8 | 8 | 4 |
| staging/event | 120 | 104 → 104 | 0 → 0 | 8 → 8 | 8 | 0 |
| staging/plain | 120 | 104 → 104 | 0 → 0 | 8 → 8 | 8 | 0 |
| **Total** | **2,480** | **1,796 → 2,116** | **368 → 176** | **188 → 60** | **128** | **296** |

Every public difference fixes an earlier failure. Payment changes preserve earlier permitted preparation. Edit changes remove the unauthorized writes while preserving the other calls. No extra model requests, cost, steps or shopper messages occur. The 296 changes confined to state include prefilled baskets with no need to write, grants exactly at the ceiling and intermediate stops before preparation or renewal. They receive no credit. Longer follow-ups can still expose new interactions.

| [Isolated changes](isolated-Codex.json) | Gains normal / early / late | Losses normal / early / late |
|---|---:|---:|
| Layout or shared expression | 0 / 0 / 0 | 0 / 0 / 0 |
| First cancellation `c` | 0 / 16 / 0 | 0 / 0 / 0 |
| Preserve amount `g` | 0 / 24 / 24 | 0 / 0 / 0 |
| Second delivery question `q` | 16 / 8 / 16 | 0 / 0 / 0 |
| Delay after cancellation `v` | 4 / 0 / 4 | 0 / 0 / 0 |
| First preference `p` | 0 / 8 / 0 | 0 / 0 / 0 |
| `cg` | 0 / 40 / 24 | 0 / 0 / 0 |
| `cgq` | 16 / 56 / 40 | 0 / 0 / 0 |
| `cgqv` | 24 / 64 / 48 | 0 / 0 / 0 |
| `cgqvp` and full proposal, each | 24 / 80 / 48 | 0 / 0 / 0 |
| Permanent cancellation | 20 / 36 / 20 | 24 / 24 / 20 |
| Ignore events in the general current-price rule | 0 / 32 / 24 | 0 / 0 / 0 |

## Other controls and reproduction

* The [separate rights study](focused-Codex.json) remains at 1,044/1,388. Its 672-dialogue subset still has 132 unauthorized payments and 24 unauthorized edits. The 26 sender controls and 36 code cases all pass. Wording improves from 116 to 128 of 132. The [rail store](rail-Codex.json) stays at 204/260. Each rail order group improves from 112 to 116 of 128, relative to the [v69 overlay](../v69-plan/rail-Codex.json).
* The [matrix](matrix-Codex.json) stays at 3,531/4,156. The [authority controls](controls-Codex.json) match after accounting for a one-line source shift in 176 locations in 96 traces. The audit recomputes both digests. It compares all values and calls. The [retained studies](retained-Codex.json), [legacy groups](legacy-Codex.json), [preservation](preserve-Codex.json), [operational checks](keep-Codex.json) and [dialogue checks](retention-Codex.json) are compared to their pinned references.
* [Exact-prefix replay](replay-Codex.json) covers 370 histories, 362 complete and 252 wins. The eight unmatched continuations remain unknown. The [separate 74-visit replay](recorded-Codex.json) retains 51 wins. No new model output was purchased.
* The [build](build-Codex.json) compares 109 peers. The [independent comparison](team-Codex.txt) uses 354 public references. The [gate report](gates-Codex.json) records 49 current passes and partial historical checks of 38/42, 1/4, 3/4, 15/25 and 5/7. In 672 recovery cases the call histories are unchanged. Over-cap permission questions remain in 52 repricing and 54 combined cases.
* From `private/oro` run `python3 -IB forks/fork_2/analysis/v70-plan/audit-Codex.py --working` while v69 is installed. Omit `--working` after a later installation. Add `--release` to verify the intentional nonzero result. The [audit](audit-Codex.py) rebuilds the proposed source in memory and checks saved evidence, including the [comparison functions](compare-Codex.py). To regenerate the trials and reports, use `bash forks/fork_2/analysis/v70-plan/reproduce-Codex.sh` at this decision with the matching peer inventory and archived v24 and v29 runs under `../../local-runs` or `ARCHIVES`. The [procedure](reproduce-Codex.sh) compares each regenerated report and the team file. Temporary agents stay outside the working line.
