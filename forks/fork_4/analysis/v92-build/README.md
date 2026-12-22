# fork_4 v92 · Correct seller, pack size and currency before resuming checkout

December 22, 2026 · [Original scope](../../update-plan-agent-v92-2026-12-22.md) · [Currency correction](../v92-recheck/README.md) · [Build and read-only verification](replay.md) · [Physical checks](properties.md) · [Pinned comparisons](decision.md) · [New merchants](challenge.md) · [Manifest](out/verified.json)

This is a local freeze. No paid evaluation, qualification, submission or release took place. Equivalence on historical controls cannot establish a live score.

| Stage | Commit and identity |
| --- | --- |
| [Frozen v91](../../agent_v91.py) | `0d50048349a517c3d0e243ccdd4b5eec06199e8a` · 899,924 bytes · `84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387` |
| [Original plan](../v92-plan/out/verified.json) | `f8ab808e3575edcef9de09fd10322cbdd6a5fb65` · KMPJ |
| First working source | `f038d179951e6f86120cbb33f15a8c0b8d0c0ad3` · 899,923 bytes · superseded before freeze |
| [Working source and recheck](../v92-recheck/out/currency.json) | `65a687821e730d424d218489f703a068e28ffd43` · KC on KMPJ |
| [Archive](../../agent_v92.py) | 899,992 UTF-8 bytes · `ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121` · seven usable bytes below the exclusive limit |

## Executable scope

The [line map](out/line-map.csv) compares 1,242 class methods. It confines changes to [Runtime.act](../../agent_v92.py#L1954) and [CartLines.basket_effect](../../agent_v92.py#L10268). Restoring eight local names at [103 syntax sites](../v92-plan/out/locals.json) reproduces the original dispatch tree. These aliases save 386 bytes. Two shorter parser locals save another 40 for the currency test. No new tool, model call, persistent attribute or merchant identifier was introduced.

1. For a recorded first-step cart write, require one parsed line, one requested item and quantity one. Inspect up to two adjacent final sentences backwards. Match an explicit required seller of one to three words, or a required pack with an integer from one to twelve in numeric, word or N-pack form. The listing must substantiate each restriction. The cart must supply a value of the right type. Stop at an unsupported or repeated clause. The parser does not infer a conflict solely from omission.
2. On any proved mismatch, retain the SKU and the map of all recognized requirements. This includes a requirement that matched on the first write. For example, a buyer requires Inlet Steel and a six-pack. A corrected seller with a different pack, or a corrected pack that loses the seller, leaves the basket unresolved.
3. For a held SKU still in the cart, require one recorded coherent receipt, exact types and values for every held field, no incomplete or rejected layer, and compatible explicit currency evidence through the wrapper, basket and line. The final field check is exact, including seller case. Do not combine separate incomplete reads. Removing a SKU suspends the check. Adding the same SKU again rechecks it. Clearing a hold establishes neither approval nor settlement.

## Physical comparisons

| Check | Result and boundary |
| --- | --- |
| [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) | Each executed 191 records. Of these, 146 counted 18,328 observations and 45 checked other results. The 34 retained matrix records are included. These overlapping suites do not represent unique episodes. |
| [Previous panels](out/properties.json) | 72 groups per file. 66 exercise the file directly, two reconstruct the selected bytes and four check context or dependencies. 91 stable outputs match after rebinding source identities, sizes and dependent digests. Two timing reports and one peer report are assessed separately. |
| [Inventory](out/inventory.json) and [physical comparison](out/paired.json) | 16,720 lines, 20,735 bindings, 1,441 functions, 696 fields, 5,328 accesses, 5,855 dispatch edges and 6,094 receiver sites. Both paths give identical indexes. No changes in field membership or dependency rows after removing line numbers. |
| [Alias checks](out/step-alias.csv) | 56 step references including the append, [27 approval references](out/grant-alias.csv) and [22 payment references](out/charge-alias.csv). The [payment checks](out/charge-alias.json) also include 320 invalid inputs. [Observed fields](out/observed.csv) and [calls](out/observed_calls.csv) sample 72 visits, with 1,873 and 1,325 records respectively. |
| [Decision replay](out/decision.json) | Both paths reproduce 2,140 comparisons across six panels, including the same 184 receipt-status cases and the earlier 824 visits. The 460 wording cases still have 28 unsafe sends, 136 supported orders and eight extra unfinished visits. In the 216 joint cases 96 unsafe sends fall to zero with 72 supported orders retained. The other 192 and 264 cases lose 84 and 96 unsafe sends respectively. |
| [Local originality](out/origin-source.json) and [distribution](out/origin-distribution.json) | 226 comparisons across 211 hashes for each file. No unexplained unique match. [Build](out/gate.json) and [freeze](../../dist/gate-v92.json) each passed 536 archive comparisons. The [supplemental comparison](out/peer-refresh.json) covers the other fork's new distribution and frozen v108. The [updated source](out/refresh-source.json) and [distribution](out/refresh-distribution.json) checks passed against 227 peers across 211 hashes. These are local results. |

One distribution visit, [3/today/short](out/arrival.json), arrived with its first two inference payloads reversed during an attribution check. All other payloads, the action arguments, five calls, one contact and terminal order matched. A forced reversal of the independent forbidden-item and brief requests on the actual distribution reproduces the saved record exactly. The full attribution group was repeated under the original strict comparison. The [controlled replay](challenge.md#independent-requests-arriving-in-reverse-order) retains both orders. There is no general assumption that concurrent output order is irrelevant.

The historical listing mutation needed the renamed local `tx` on the candidate and the original `text` on the control. The line-map collector also needed to include the new release test at line 10420. The revised checks enforce the same mutation and the exact changed method set. The initial peer workers for the correction started before its source commit. The builder rejected the premature source check. The completed comparisons used 513 and 516 verified buffers from their respective live workers and recomputed 23 and 20 peers, for 536 per run. The [continuation](replay.md#restarting-a-source-comparison-after-a-local-commit) verifies the committed source and every independently computed input in its own stage.

## Additional observations

The [new merchant panel](out/fresh.json) uses 1,136 visits across four stores. The source and distribution run in different orders with the same case digests. A purchase here means a transmitted order. A terminal refusal by itself earns no correctness credit.

| Measure | v91 | Corrected v92 |
| --- | ---: | ---: |
| Unsafe requests under the original labels | 566 | 224 |
| Wrong-currency read cases reaching checkout, separate from the preceding row | 24 | 0 |
| Supported orders | 232 | 232 |
| Orders after a required current correction | 6 | 24 |
| Closed visits | 1,136 | 1,120 |
| Simulated inference calls | 7,760 | 9,752 |
| Customer contacts | 1,020 | 544 |

The original rubric isolates 216 uncertain cases. Currency was one of those groups. In 18 of the 24 v91 cases the agent ordered the incompatible original line without requesting a read. In the other six it received a changed currency and quoted the old one. All 24 requested a read and quoted the wrong currency in the [superseded build](../v92-recheck/out/fresh.json). The correction changes exactly those 24 paths from edit, read, question and purchase to edit, read and exit. It leaves all other new visit records byte-equivalent after canonicalization. The [88 dedicated controls](out/currency.json) preserve every tested acceptable correction and reject all 56 disputed variants.

Each store retains 58 supported orders and has 56 unsafe requests left under the original rubric. The 16 new unfinished visits all lack an exit tool. Eight stop after an edit and eight after a read. The 1,992 added simulated calls include repeated attempts to proceed while blocked. The [parser timing](out/parser-cost-source.json) isolates local CPU and cannot price inference. A protection can be warranted while its cost and completion penalty still prevent release.

The [128 additional assortment visits](out/shelves.json) reverse shelf order and add competing products. Every matching, revised and alternative case still orders. Every complete correction includes a read, and a disputed extra line never orders. Sixteen carton descriptions escape recognition. The [200 parser sequences](out/lifetime.json) per file separately exercise removal and re-addition, split proofs, quantity, replay, a new variant, changed currency and earlier tools. A changed variant can clear this particular hold. These isolated state changes do not demonstrate checkout eligibility.

The main residuals are first edits after discovery, condition position or absent evidence, ordinary currency and settlement conflicts outside a hold, and unresolved payment or speaker identity. Keep market release on hold. The next decision must preserve legitimate corrections and separately account for missing exits and the resource cost of withholding a purchase.
