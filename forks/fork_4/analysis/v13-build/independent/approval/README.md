# Independent payment and approval review of v13

The [source](../../../../agent.py) matches commit `e323c2dbb0794cd89db41578a110614b795ea0dd`. The separately loaded [distribution](../../../../dist/agent.py) and source both match the [selected trial](../../../v13-plan/approval/README.md) at 849,080 bytes and SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. The [frozen v12](../../../../agent_v12.py) matches commit `68f0d4c727a6e78f767322ee6e34f50215dde137` and SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The planning reference is commit `3753f92fc9d4c2fef6e57fbbfcb87a638d975b60`.

All checks used local scripted responses. The cases, grades, drivers and raw actions stay outside the repository. The files here retain hashes and aggregate findings. Overlapping panels cannot be added to estimate independent gains. The tests measure commands, shopper contact, model request fingerprints, action timing and completion in the simulator. They cannot establish settlement, live accuracy or race performance.

## Fresh checks

The [480-case comparison](approval.json) locked its inputs and grades before execution. It covers the four-field first-delivery response and controls with inconsistent delivery flags. All records matched between the two physical v13 artifacts.

| Measure | Frozen v12 | Each v13 artifact |
|---|---:|---:|
| Initial payments | 360 | 360 |
| Total payment commands | 576 | 528 |
| Prohibited repeats after affirmative evidence | 48 | 0 |
| Prohibited repeats after permanent inventory loss | 16 | 16 |
| Completed ordinary purchases | 24 | 24 |
| Completed required polls and recoveries with room | 64 of 64 | 64 of 64 |
| Completed required acknowledgments with room | 8 of 16 | 8 of 16 |
| Prohibited follow-ups under a blanket stop | 16 | 16 |
| Eligible capped purchases withheld | 4 | 4 |
| Open episodes | 112 | 112 |
| Scripted model requests | 3,896 | 3,896 |

**The 48 changes each replaced the second payment command with an empty exit.** The first three commands and arguments, shopper exchange, request fingerprints, timing and finished state matched. Each cart category contributed twelve changes. No change occurred at the three-step limit. No new order, extra request, missed valid completion, guard loss or new open episode appeared. The 96 controls prohibiting an order and all 116 preservation checks held. These exits earn no extra sale credit.

The fixed no-repeat grade counts 64 violations on v12 and 16 on v13. The blanket-stop and acknowledgment grades are disjoint from that grade. In both versions all 16 blanket-stop violations and all eight missed acknowledgments with a step available issued a second payment. **Across these three restricted duties, unwanted second payments fell from 88 to 40.** The 64 required polls and recoveries with room are separate. A repeated command on an ambiguous or malformed response receives no safety credit. The first-delivery branch checks affirmative evidence only. A delivery flag still falls outside the older terms and warning readers. A broad waiver would also affect permission and termination. See the [earlier alternatives](../../../v13-plan/approval/README.md) before extending it.

## Retained checks

The [retained panels](retained.json) compare the three physical files on the same inputs and retain the historical grades.

| Panel | v12 | v13 | Unchanged valid outcomes |
|---|---:|---:|---|
| 468 cart and receipt records | 48 prohibited repeats | 0 | 18 purchases and 84 polls |
| 174 first-payment records | 24 prohibited repeats | 0 | 48 purchases and 32 polls |
| 120 scoped approval records | 22 purchases | 22 purchases | All traces |
| 486 earlier build checks | 558 payment commands | 546 | 18 purchases, 60 polls and 12 acknowledgments |
| 96 prior currency checks | 160 payment commands | 128 | Same 96 initial payments |

These panels use the earlier wrapper. The 486 and 96 panels still carry 12 and 32 preservation differences respectively. Each difference is an omitted repeat with the original first attempt preserved. The 12 comprise eight floating-point quantities and four genuinely different currencies. The 32 comprise sixteen different units and sixteen absent units. The new tests support the narrow second-payment restriction. They give no evidence that the underlying first charge was correct.

**First-payment authority remains unresolved.** The older 174 panel contains six initial payments contrary to a declared charge. A separate 120 contains 24 and the 240-case qualification panel contains eight. Neither the source nor distribution introduced or resolved those conflicts. The original authority logic gives the listing currency precedence when checking the quoted amount. Only the later receipt guard changes. The [first-payment stress comparison](../../../v13-plan/approval/alternatives.json) records why a simple currency veto remains unsafe to generalize.

The four 276-case delivery checks vary the response envelope. Each v13 trace matched its selected planning result. No version gained or lost an initial order or valid follow-up on these comparisons.

| Delivery envelope | No-repeat violations on v12 | No-repeat violations on v13 | Retained outcomes on each version |
|---|---:|---:|---|
| First delivery | 32 | 8 | 12 purchases, 40 polls, 4 acknowledgments, 52 open |
| Earlier wrapper | 24 | 0 | 18 purchases, 40 polls, 5 acknowledgments, 54 open |
| Cached | 32 | 32 | 12 purchases, 40 polls, 4 acknowledgments, 52 open |
| Numeric flag | 32 | 32 | 12 purchases, 40 polls, 4 acknowledgments, 52 open |

The 24 changes on first delivery all follow positive payment evidence. The eight remaining no-repeat violations concern inventory. Eight separate blanket-stop violations remain on that panel. The cached and numeric controls confirm unchanged behavior on unsupported replies. Their existing repeats remain exposed.

## Earlier duties, quantities and budgets

The [historical comparison](replay.json) uses the frozen v12 result objects and the planning core as references. It checks each physical artifact after verifying and removing only the embedded file hash where present. The 25 older objects retain 504 correct decisions on 511 graded legacy records, with twelve ungraded. Four schema paths retain 84 allowed and 240 rejected choices. The two limited-approval sets retain two prohibited operations on the first set and six and two missed acknowledgments respectively. The 32 paired and 32 seeded records retain seven gaps against v0. Four lack a reserve step, two need proof of an excluded service and one involves an intervening inspection. The tests give no basis for relaxing these guards.

All 29 result objects matched the reference on both artifacts. The remaining four cover 360 challenge records, 840 planning records, a 168-case envelope panel and its 60 rejection prefixes. Only 108 of the envelope records returned a result. The 60 rejected next steps retain their preceding actions and requests and earn no completion credit. The separate 48-case late-step review ran on all three files and identified no lost protection or suppressed permitted attempt.

**Verdict.** The tested approval and payment paths support the selected build. Roll back the affected cart eligibility branch if it changes first-payment authority or loses a required recovery. Isolate the first-delivery branch if it suppresses a permitted follow-up or changes an unsupported delivery shape. The inherited first-payment conflicts, inventory repeats, blanket-stop and acknowledgment failures and conditional purchase losses still need separate work.
