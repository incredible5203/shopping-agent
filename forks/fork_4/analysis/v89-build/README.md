# fork_4 v89 · Explicit settlement currency and order authority

December 22, 2026 (Berlin) · [Confirmed scope](../../update-plan-agent-v89-2026-12-21.md) · [Recipe and verification](replay.md) · [Physical checks](properties.md) · [New merchants](challenge.md) · [Manifest](out/verified.json)

This is a local freeze. Release remains on hold. The results are from deterministic inference doubles, local merchants and historical replay. No paid evaluation, qualification, live competition or submission was run.

| Control | Identity |
| --- | --- |
| [Frozen v88](../../agent_v88.py) | ae24ef61fe10e6a62427cc45df3e5a3b71af6438 · 899,989 bytes · bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd |
| [Selection](../v89-plan/out/verified.json) | 89797b317b1d7c16222168d0f76f41d869a8cd0f · TMQULKE |
| Working source | c9f477e5d79fa2e312aa420381338f42e2d3f662 |
| Source and distribution | 899,998 bytes · 8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4 · one usable byte under the strict limit |

## What changed

[CartGate.charge_conflict](../../agent.py#L9853) retains the legacy structural checks for direct results. On the existing delivered path it can now compare the actual charge in the presence of other tool names, listing attributes, mixed inventory and currency codes outside the legacy set. It normalizes case and retains the required product, stock, positive price, integer quantity, step order, current cart, question, explicit billing text and amount checks. [CartGate.message_evidence](../../agent.py#L9948) applies the contradiction check to the existing single-field reply, answer and response channels. It keeps the original direct-approval test. The changed branch removes permission for this basket when a contradiction is established.

The [line map](out/line-map.csv) and method comparison isolate both edits among 1,242 methods. The [21 binding and read sites](out/charge-alias.csv) cover the cart timestamp, view, basket currency, item name and listing unit. [32 instrumented frames per path](out/charge-alias.json) confirm the observed references and values. All 288 invalid shadow cases per file return false without changing the state fingerprint. The [step list](out/step-alias.csv) and [approval aliases](out/grant-alias.csv) retain their 56 and 27 uses.

[Paired inventories](out/paired.json) agree across the files. There are 16,699 lines, 20,709 scoped bindings, 1,441 functions, 695 fields, 5,318 direct accesses, 5,851 dispatch entries and 6,070 receiver records. Field membership and function dependencies agree with v88 after removing positions. [Observed fields](out/observed.csv) cover 1,869 sites and [observed calls](out/observed_calls.csv) cover 1,323 pairs over 72 matched visits per file. Absence from the sample cannot prove an unused path.

## Outcomes and limits

| Panel | v88 → v89 | Remaining exposure |
| --- | --- | --- |
| [Explicit charges and display conversions](../v89-plan/out/disputes.json) | 80 → 96 correct of 160, 64 supported purchases retained | 32 unsupported and 32 missed purchases |
| [Four-store billing study](../v89-plan/out/settlement.json) | 260 → 500 correct of 680 graded, 120 supported purchases retained | 140 unsupported and 40 missed purchases. 220 additional cases ungraded |
| [New merchants](out/merchant.json) | 168 → 236 correct of 360 graded, 84 supported purchases retained | 124 unsupported purchases. 132 additional cases ungraded |
| [Transport and wording](../v89-plan/out/channels.json) | 16 unsupported purchases prevented, 12 close through a real exit | Four newly unfinished cases with no exit |
| [Earlier boundary tests](out/boundary.json) | Four contradictory charges prevented, all four exit | Eight older no-exit cases stay open and four late receipts still precede repeat requests |
| [Product identity](out/products.json) | Both versions retain all 48 compatible outcomes | All 16 restricted seller or pack changes still lead to an order |

Panel inputs can overlap. The [24 earlier panels](../v89-plan/out/visits.csv) contain 6,374 comparisons. The pricing panel accounts for the 16 improvements. No valid outcome was lost on those panels. Billing cases outside that table raise simulated calls from 6,854 to 7,574 without changing 800 contacts.

The new sample covers a beech spoon, insulated ferrule, linen cord and glass pipette. Every store gains 17 graded decisions. All 492 visits match under reverse ordering and repeated inputs on the two physical files. Of 80 changed actions, 68 were explicitly labelled unsafe. Twelve use the unrecognized three-letter token NOW and carry no success credit. The question, cart and preceding inference requests remain identical. Contacts stay at 456. Calls rise from 3,658 to 3,922. 72 changed actions exit for three extra inference calls each. Eight cannot exit and consume six extra calls each. Total closures fall from 484 to 476.

In the product study the amount and currency agree. The merchant changes either the seller or the pack count. Both a missing constraint in the scripted model summary and an explicit prose constraint lead to an order. The seller change leaves the order key and approval scope equal. The pack change does change both, but it is already present before the question. A stable key cannot prove compliance with the original requested pack. Keep these cases independent from billing.

## Reproducibility

[Physical comparison](out/properties.json) checks 63 jobs per path. 77 deterministic files on each side match the pinned plan. Two reports measure local CPU and the third records the peer inventory. The map, terminal baseline and table jobs keep their control inputs. The repeat job performs 12 fresh deterministic checks in separate processes. The selected arm reads the actual file. The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass 222 comparisons against 207 distinct hashes each. The two independent archive scans each compare 532 peers and produce identical reports. [First scan](out/gate.json). The [supplemental comparison](out/updated-peers.json) also covers the other fork's new archive and changed distribution after the inventories were prepared.

[Source history](out/jobs-source.json) and [distribution history](out/jobs-distribution.json) cover 191 records per file. Of 180 retained checks, 146 counted checks contain 18,328 observations and 34 rebuild earlier comparisons. Eleven additional records complete the suite. [Integrated replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 misses and six unfinished visits across 540 individual inputs. The 163 selected grouped inputs retain 48 orders, 109 misses and six unfinished visits. Comparison ends when model requests diverge. These sets cannot estimate main-race performance.

The stock ending check that failed intermittently in the [previous run](../v88-build/out/endings-repeat.json) completes on both files. This is evidence for the current run. The old mock failure has no confirmed root cause. When developing the extra alias test, the imported setup replaced the harness's local recipe table and a test attempted to set a read-only step property. Both fixture issues were corrected in the harness before measurement. The final checks vary the step history on a copy. No agent logic or expected outcome changed to accommodate a test.

Preserve the archive unchanged. Roll back by restoring matching v88 source and distribution in a new revision and repeating the independent checks. The stronger currency check leaves explicit price changes, extra fees, receipt identity, stale replies, required product attributes and safe completion unresolved.
