# Fork 2 v24 freeze and independent review

December 17, 2026 · [Plan](update-plan-agent-v24-followup-Codex-2026-12-17.md) · [Reproduction](analysis/v24-freeze/README.md) · [Version record](agent_v24.json) · [Local gates](dist/gate-v24.json)

**Decision.** Freeze [agent_v24.py](agent_v24.py) as a local candidate. The source at commit `5634a91ef5d28813295d30920386202f8fe92686`, distribution and version file contain the same 899,965 bytes. SHA-256 is `21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51`. The previous working source at `2c76c52818` is the comparison point throughout. v22 and v23 are unchanged. No paid calls, registration or submission took place. Service acceptance remains untested.

## Changes retained

The agent now recognizes a limited set of direct, quantified shopping requests. It keeps the original item positions when a clear listing instruction would otherwise be lost by merging items. It treats a request for one listing, a specified number of different listings and an expressly permitted mix separately. Unrecognized or qualified language continues through the prior logic. No fixed catalogue categories, product IDs, test labels or new prompt instructions were added.

[Listing rules](agent_v24.py#L12485) feed the [cart selector](agent_v24.py#L13526), duplicate-line checks and [purchase decision](agent_v24.py#L14150). An explicitly permitted split must still cover the requested quantity, satisfy the item's evidence and pass availability checks. An unrelated product can qualify for several request entries. Counting all eligible IDs produced false rejections in an intermediate trial. The [allocator](agent_v24.py#L11610) checks positive assignments in the completed flow. It considers smaller supplies first on equal candidate counts and prioritizes distinct requests before unconstrained ones, then same-listing requests. Quantity totals and the existing 4,096-pair limit remain in place.

The shared cart reader preserves one quantity read per occurrence and the prior handling of missing and zero quantities. The first reduction took the development copy from 899,289 to 898,059 bytes. Removing redundant empty-collection annotations inside methods yielded 895,458 bytes with identical nested executable code for that edit. The remaining functional and cleanup changes used a net 4,507 bytes. The final source leaves **34 bytes** beneath the largest allowed file size of 899,999 bytes. The three historical counters were retained.

## Independent results

[Tests and recorded outcomes](analysis/v24-freeze/independent-Codex.json) use a scripted store and known requests. Rows overlap. These counts do not estimate live scores.

| Test | Development | Frozen |
|---|---:|---:|
| Same 240 baskets, aggregate quantities | 112 correct, 40 wrong purchases | 240 correct, zero wrong purchases |
| Same 240 baskets, split entries | 176 correct, 40 wrong purchases | 240 correct, zero wrong purchases |
| Stock, cap or permission veto applied to every valid basket | 768/768 | 768/768 |
| Independent scope and checkout cases | 64/90 | 90/90 |
| Shared eligibility, budget and reference controls | 15/24 | 24/24 |
| Request and store order permutations | 12/32 | 32/32 |
| Item reader through empty-cart finish with full details | 16/64 | 64/64 |
| Optional, revised and overlapping language | 60/68 | 60/68, unchanged ledgers |
| Sparse second product family | 12/32 | 12/32, all declined |
| Quote and approval cases | 54/54 | 54/54 |

The separate cart-reader oracle passed 781 cases. The original integer oracle passed 74,896 combinations, four extreme counts and 31 store controls. [All 54 comparisons](analysis/v24-freeze/parity-Codex.json) matched after source and timing normalization, including two event timestamp fields. The [49 current invocations](analysis/v24-freeze/checks-Codex.json) passed. The five historical diagnostics retained their existing failures. All 21 paging cases matched. The [nine paired timelines](analysis/v24-freeze/resources-Codex.json) retained contacts, store and model calls, prompt bytes, reviews and outcomes. Local elapsed times vary with machine load.

[Archive replay](analysis/v24-freeze/archive-Codex.json) reproduced the development build's 176 summaries and four aggregates byte for byte after the manifest. On the original clock, 129 of 176 comparisons stop at a changed model request and 18 have a native mismatch. No old reply was used to continue a changed request. The archive extensions passed 28 choice, 80 review, 24 spending, 37 correction and 16 price cases. The recorded choice task retained 160 captures over 480 contacts, and all 13 synthetic choice cases passed.

The [local build](analysis/v24-freeze/build-Codex.json) passed all required checks. The [team comparison](analysis/v24-freeze/team-Codex.txt) used 352 public sources and 42 team comparisons. No additional shared functions or long paragraphs were reported after accounting for public material.

## Deferred work and residual risk

- An early interpretation accepted conditions that the shopper later withdrew. The final parser requires the whole supported request to match. The eight language misses include three units from exactly two listings, an extra item from a different listing, and alternatives within a single sentence. These remain outside the supported subset.
- The allocation check verifies the flow it finds. A different feasible assignment may still exist after that flow fails the group test. The tests do not establish completeness for arbitrary overlapping requirements. The supplied item briefs also leave live model interpretation unmeasured.
- The sparse shelf omitted sufficient details for the agent to accept a second product. It declined all 32 cases, including 20 feasible purchases. That loss predates this change.
- Suppressing an apparently unaffordable permission request lost seven of 54 independent cases because a customer could explicitly raise their budget in the reply. Keep the existing approval path, cart refresh, field proof rules and question schedule. Broader field inference, shortened interviews and skipped refreshes remain excluded for the reasons in the [plan](update-plan-agent-v24-followup-Codex-2026-12-17.md).
